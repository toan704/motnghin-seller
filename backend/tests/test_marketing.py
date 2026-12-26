"""Marketing: nhập kho không trùng, mỗi email chỉ gửi một lần, lượt gửi, lỗi tạm và lỗi hẳn, tài khoản Gmail, hủy nhận thư."""

import asyncio
import base64
import time

import pytest
from fastapi.testclient import TestClient
from test_core import client  # noqa: F401

import server
from app.core import database as db
from app.core import security
from app.core.errors import BizError
from app.services.marketing import design, inbox, letter, letters, mailbox, oauth, pool, queue, render, schema, senders

B = "/api/admin/marketing"
PW = "abcd efgh ijkl mnop"


@pytest.fixture
def mk(client, monkeypatch):  # noqa: F811
    security.limiter.hits.clear()
    schema.ensure()
    for t in ("campaign_logs", "campaigns", "contacts", "sender_accounts", "import_logs", "email_lots", "contact_gone", "box_threads", "box_msgs"):
        db.ex(f"DELETE FROM {t}")
    queue._next.clear()
    senders.set_warmup(True)
    db.ex("UPDATE marketing_settings SET hour_from=0, hour_to=24, rate=40, daily_max=500, max_gmails=0 WHERE id=1")
    senders._hist["t"] = 0
    monkeypatch.setattr(inbox, "fetch", lambda row, since: ([], []))
    sent, fail = [], {}

    def fake(row, to, subject, html, text, unsub):
        if to in fail:
            raise fail[to]
        if row["label"] in fail:
            raise fail[row["label"]]
        sent.append({"by": row["label"], "to": to, "subject": subject, "html": html, "unsub": unsub})

    monkeypatch.setattr(senders, "smtp_send", fake)
    monkeypatch.setattr(mailbox, "probe", lambda row: "")
    monkeypatch.setattr(senders, "probe", lambda row: fail.get("probe:" + row["label"]))
    c = TestClient(server.app)
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    return c, sent, fail


def _add(c, n, pre="a"):
    return c.post(B + "/contacts/import", json={"text": "\n".join(f"{pre}{i}@x.vn" for i in range(n))}).json()


def _gmail(label="s1", quota=400):
    return senders.save({"label": label, "email": f"{label}@gmail.com", "password": PW, "daily_quota": quota})["id"]


def _start(c, n, code=200, **o):
    r = c.post(B + "/runs", json={"count": n, "template_id": render.templates()[0]["id"], **o})
    assert r.status_code == code, r.text
    return r.json().get("run") or r.json()


def _work(n=40):
    for _ in range(n):
        queue._next.clear()
        db.ex("UPDATE campaign_logs SET not_before=0 WHERE status='pending'")
        asyncio.run(queue.tick())


def _st(cid):
    return queue.detail(cid)


# ---------- kho email ----------


def test_import(mk):
    c, _, _ = mk
    r = c.post(B + "/contacts/import", json={"text": "An <AN@x.vn>, binh@x.vn; sai@@x\nbinh@x.vn cuong [at] x [dot] vn"}).json()
    assert (r["new"], r["duplicates"], r["invalid"]) == (3, 1, 1)
    csv = "ten,email\nA,an@x.vn\nB,moi@x.vn\nC,hong@\n".encode()
    r = c.post(B + "/contacts/import", json={"filename": "k.csv", "data_b64": base64.b64encode(csv).decode()}).json()
    assert (r["new"], r["duplicates"], r["invalid"]) == (1, 1, 1)
    assert c.post(B + "/contacts/import", json={"text": "không có gì"}).status_code == 400


def test_import_excel(mk):
    openpyxl = pytest.importorskip("openpyxl")
    import io

    wb = openpyxl.Workbook()
    wb.active.append(["Email", "Tên"])
    wb.active.append(["x1@x.vn", "Một"])
    b = io.BytesIO()
    wb.save(b)
    r = mk[0].post(B + "/contacts/import", json={"filename": "k.xlsx", "data_b64": base64.b64encode(b.getvalue()).decode()}).json()
    assert r["new"] == 1


def test_contacts_edit_delete(mk):
    c, _, _ = mk
    _add(c, 5)
    rows = c.get(B + "/contacts?tab=never").json()["rows"]
    i, j = rows[0]["id"], rows[1]["id"]
    assert c.put(f"{B}/contacts/{i}", json={"email": "Doi@x.vn"}).status_code == 200
    assert c.put(f"{B}/contacts/{j}", json={"email": "doi@x.vn"}).status_code == 409
    assert c.put(f"{B}/contacts/{j}", json={"email": "sai"}).status_code == 400
    assert c.get(B + "/contacts?tab=never&q=DOI").json()["total"] == 1
    assert c.get(B + "/contacts?tab=never&q=%25").json()["total"] == 0  # dấu % là chữ thường, không khớp tất cả
    assert c.post(B + "/contacts/delete", json={"ids": [i]}).json()["deleted"] == 1
    db.ex("UPDATE contacts SET status='unsubscribed' WHERE id=?", (j,))
    r = c.post(B + "/contacts/delete", json={"ids": [j]}).json()
    assert (r["deleted"], r["kept"]) == (0, 1)  # người đã hủy nhận không xóa được
    assert c.post(B + "/contacts/delete", json={"all": True, "tab": "never"}).json()["deleted"] == 3
    assert _add(c, 1, "zz")["new"] == 1


# ---------- lượt gửi ----------


def test_lots(mk):
    """Mỗi lần nhập ghi tên lô; email trùng chỉ thêm dấu; lọc, đếm, xuất và gửi theo lô."""
    c, sent, _ = mk
    imp = lambda text, lot: c.post(B + "/contacts/import", json={"text": text, "lot": lot}).json()  # noqa: E731
    r1 = imp("a1@x.vn\na2@x.vn\na3@x.vn", "Khoá  K22 DTU ")
    r2 = imp("a3@x.vn\nb1@x.vn", "Khách mua tháng 12")
    _add(c, 2, "z")
    assert r1["new"] == 3 and r2["new"] == 1 and r2["existed"] == 1 and r1["lot"] != r2["lot"]
    assert imp("a1@x.vn", "khoá k22 dtu")["lot"] == r1["lot"], "tên không phân biệt hoa thường, dấu cách thừa"
    get = lambda q: c.get(B + "/contacts?" + q).json()  # noqa: E731
    d = get(f"lot={r1['lot']}")
    assert d["total"] == 3 and d["counts"]["never"] == 3 and {x["name"]: x["total"] for x in d["lots"]} == {"Khoá K22 DTU": 3, "Khách mua tháng 12": 2}
    assert get("lot=none")["total"] == 2 and get("")["counts"]["total"] == 6
    assert {x["email"]: x["lots"] for x in get("")["rows"]}["a3@x.vn"].count(",") == 1
    assert "Khoá K22 DTU" in c.get(B + f"/contacts/export?lot={r1['lot']}").content.decode("utf-8-sig")
    # gửi riêng một lô, và nhiều lô không gửi đôi email thuộc cả hai
    _gmail()
    ck = lambda lots: c.post(B + "/runs/check", json={"count": 99, "times": [0], "lots": lots}).json()["ready"]  # noqa: E731
    assert ck([r1["lot"]]) == 3 and ck([r1["lot"], r2["lot"]]) == 4 and ck([]) == 6
    run = _start(c, 99, lots=[r1["lot"]])
    assert run["target"] == 3 and run["lots"] == ["Khoá K22 DTU"]
    _work()
    assert sorted(x["to"] for x in sent) == ["a1@x.vn", "a2@x.vn", "a3@x.vn"]
    assert get(f"lot={r1['lot']}")["counts"]["sent"] == 3 and get(f"lot={r2['lot']}")["counts"]["never"] == 1
    # đánh dấu email có sẵn, gỡ, đổi tên, xóa lô thì email vẫn còn và kết quả lượt cũ vẫn ghi tên
    z = c.post(B + "/contacts/lot", json={"all": True, "lot": "none", "name": "Lô cũ"}).json()
    assert z["n"] == 2 and get("lot=none")["total"] == 0
    assert c.post(B + "/contacts/lot", json={"all": True, "lot": z["lot"], "off": z["lot"]}).json()["n"] == 2
    assert c.put(B + f"/lots/{z['lot']}", json={"name": "KHOÁ K22 DTU"}).status_code == 409
    assert c.put(B + f"/lots/{z['lot']}", json={"name": " "}).status_code == 400 and c.put(B + f"/lots/{z['lot']}", json={"name": "Lô 1"}).status_code == 200
    assert c.delete(B + f"/lots/{r1['lot']}").status_code == 200 and get("")["total"] == 6
    assert c.get(B + "/overview").json()["runs"][0]["lots"] == ["Khoá K22 DTU"]
    _start(c, 5, 400, lots=[r1["lot"]])
    c.post(B + "/contacts/delete", json={"all": True})
    assert not db.one("SELECT 1 FROM lot_contacts")
    assert TestClient(server.app).get(B + "/lots").status_code in (401, 403)


def test_run_sends_each_email_once(mk):
    c, sent, _ = mk
    _add(c, 25)
    _gmail("s1")
    _gmail("s2")
    r = _start(c, 10)
    assert (r["target"], r["status"]) == (10, "running")
    assert c.post(B + "/runs/check", json={"count": 99, "times": [0]}).json()["ready"] == 15  # email đã vào đợt đang chạy thì đợt khác không lấy được
    _work()
    assert (_st(r["id"])["status"], _st(r["id"])["sent"]) == ("completed", 10)
    assert {x["by"] for x in sent} == {"s1", "s2"}
    r2 = _start(c, 1000)
    assert r2["target"] == 15  # kho còn bao nhiêu lấy bấy nhiêu
    _work()
    assert len({x["to"] for x in sent}) == len(sent) == 25
    assert _start(c, 1, 409)["code"] == "again"


def test_run_needs_gmail_and_count(mk):
    c, _, _ = mk
    _add(c, 2)
    assert "Gmail" in _start(c, 1, 400)["error"]
    i = _gmail()
    _start(c, 0, 400)
    senders.set_status(i, "paused")
    assert "tạm dừng" in _start(c, 1, 400)["error"]


def test_pause_resume_cancel(mk):
    c, sent, _ = mk
    _add(c, 6)
    _gmail()
    r = _start(c, 6)
    _work(2)
    n = len(sent)
    assert c.post(f"{B}/runs/{r['id']}/pause").json()["run"]["status"] == "paused"
    _work(5)
    assert len(sent) == n and pool.counts()["never"] == 6 - n
    assert c.post(f"{B}/runs/{r['id']}/resume").json()["run"]["status"] == "running"
    _work(1)
    x = c.post(f"{B}/runs/{r['id']}/cancel").json()["run"]
    assert x["status"] == "cancelled" and x["sent"] == len(sent) and x["sent"] + x["skipped"] == 6
    assert pool.counts()["never"] == 6 - len(sent)  # phần chưa gửi về lại kho


def _own():
    return {r["label"]: r["run_id"] for r in senders.all_rows()}


def test_runs_share_gmail(mk):
    """Một Gmail tại một lúc chỉ chạy một đợt; thêm đợt thì tự chia lại; không ai nhận hai thư."""
    c, sent, _ = mk
    _add(c, 60)
    for i in range(6):
        _gmail(f"s{i}")
    T = render.templates()
    a = _start(c, 20, name="Đợt A")
    assert set(_own().values()) == {a["id"]} and a["gmails"] == 6, "một đợt thì dùng hết Gmail rảnh"
    b = _start(c, 20, name="Đợt B", template_id=T[1]["id"])
    n = list(_own().values())
    assert (n.count(a["id"]), n.count(b["id"])) == (3, 3), "đợt mới vào thì tự chia đôi"
    asyncio.run(queue.tick())
    asyncio.run(queue.tick())
    assert len(sent) == 6, "mỗi Gmail một thư mỗi nhịp"
    was = _own()
    asyncio.run(queue.tick())
    assert _own() == was, "không có gì đổi thì Gmail giữ nguyên chỗ"
    c.post(f"{B}/runs/{a['id']}/pause")
    asyncio.run(queue.tick())
    assert set(_own().values()) == {b["id"]}, "đợt A nghỉ thì Gmail của nó sang đợt B"
    c.post(f"{B}/runs/{a['id']}/resume")
    _work(12)
    assert [_st(x["id"])["status"] for x in (a, b)] == ["completed"] * 2 and len({x["to"] for x in sent}) == 40 == len(sent)
    assert not any(_own().values())
    o = c.get(B + "/overview").json()
    assert o["sent_today"] == 40 and o["gm"]["n"]["idle"] == 6 and {r["name"] for r in o["runs"]} == {"Đợt A", "Đợt B"}
    by = c.get(f"{B}/runs/{a['id']}").json()["by"]
    assert sum(x["sent"] for x in by) == 20


def test_more_runs_than_gmail(mk):
    """Đợt chọn riêng Gmail được ưu tiên đúng Gmail đó; đợt chưa có Gmail thì chờ rồi tự chạy; Gmail lỗi thì tự thay."""
    c, sent, fail = mk
    _add(c, 40)
    _gmail("s1")
    g2 = _gmail("s2")
    a, d = _start(c, 6, name="A"), _start(c, 6, name="D", senders=[g2])
    assert _own() == {"s1": a["id"], "s2": d["id"]}
    b = _start(c, 6, name="B")
    asyncio.run(queue.tick())
    x = _st(b["id"])
    assert x["gmails"] == 0 and x["phase"] == "waiting" and "rảnh" in x["note"]
    k = c.post(B + "/runs/check", json={"count": 5, "times": [0]}).json()
    assert k["gmails"] == 2 and k["idle"] == 0
    _work(20)
    assert [_st(i["id"])["status"] for i in (a, b, d)] == ["completed"] * 3 and len({m["to"] for m in sent}) == 18
    assert {m["by"] for m in sent if m["to"] in {r["email"] for r in queue.logs(d["id"], "sent", 0, 50)["rows"]}} == {"s2"}
    fail["s1"] = senders.SendError("auth", "Sai mật khẩu")
    e = _start(c, 4, name="E")
    _work(8)
    assert _st(e["id"])["status"] == "completed" and _own()["s1"] == 0


def test_forecast(monkeypatch):
    now = senders.today()
    s = [{"id": i, "status": "active", "quota_day": now, "sent_today": 0, "daily_quota": 400} for i in (1, 2)]
    monkeypatch.setattr(queue.time, "time", lambda: 1_800_000_000 - 1_800_000_000 % 86400 + 3600.0)
    t, r = queue.time.time(), lambda i, n, **k: {"id": i, "n": n, "rate": 60, "h0": 0, "h1": 24, "at": 0, "sids": [], **k}  # noqa: E731
    f = queue.forecast([r(1, 60), r(2, 120)], s)  # 120 thư mỗi giờ chia đôi: đợt 1 xong sau 1 giờ, đợt 2 sau 1,5 giờ
    assert abs(f[1] - t - 3600) < 60 and abs(f[2] - t - 5400) < 60
    f = queue.forecast([r(1, 60, sids=[1]), r(2, 60, sids=[2])], s)  # mỗi đợt một Gmail riêng thì không chờ nhau
    assert abs(f[1] - t - 3600) < 60 and abs(f[2] - t - 3600) < 60
    assert queue.forecast([r(1, 5), r(2, 5, at=int(t) + 7200)], s)[2] > t + 7200


def test_run_settings(mk):
    c, sent, _ = mk
    _add(c, 6)
    g = _gmail()
    T = render.templates()
    r = _start(c, 4)
    u = lambda code=200, **d: [x := c.put(f"{B}/runs/{r['id']}", json=d), x.status_code == code or pytest.fail(x.text)][0].json()  # noqa: E731
    x = u(name="K22 vòng 1", template_id=T[1]["id"], rate=20, hour_from=0, hour_to=24, senders=[g])["run"]
    assert (x["name"], x["template"], x["rate"], x["set"]["senders"]) == ("K22 vòng 1", T[1]["name"], 20, [g])
    u(400, name=" "), u(400, senders=[999]), u(400, hour_from=9, hour_to=8)
    _work(1)
    assert sent and "mẫu thư" in u(400, template_id=T[0]["id"])["error"]
    _work(5)
    assert u(name="Đổi tên sau")["run"]["name"] == "Đổi tên sau"
    u(400, rate=60)
    x = c.get(B + "/contacts?tab=sent").json()["rows"][0]
    assert x["template"] == T[1]["name"], "kho ghi tên mẫu, không phải tên đợt"


def test_paste_and_send(mk):
    """Ba admin mỗi người một danh sách: dán vào là gửi, không cần cấu hình gì thêm."""
    c, sent, _ = mk
    _add(c, 3)
    _gmail()
    T = render.templates()
    q = {"template_id": T[0]["id"], "text": "a0@x.vn, moi1@y.vn\nMOI1@y.vn\nsai@\nmoi2@y.vn"}
    k = c.post(B + "/runs/check", json=q).json()
    assert (k["ready"], k["take"], k["dup"], k["invalid"]) == (3, 3, 1, 1)
    assert db.one("SELECT COUNT(*) n FROM contacts")["n"] == 3, "xem trước không được ghi vào kho"
    r = c.post(B + "/runs", json={**q, "lot": "Danh sách của A"}).json()["run"]
    assert r["target"] == 3 and r["lots"] == ["Danh sách của A"] and r["name"] == "Danh sách của A" and r["by"] == "admin"
    L = c.get(B + "/lots").json()["lots"][0]
    assert L["owner"] == "admin" and L["total"] == 3
    assert c.get(B + "/contacts?lot=u:admin").json()["total"] == 3 and c.get(B + "/contacts?lot=u:khac").json()["total"] == 0
    _work()
    assert sorted(x["to"] for x in sent) == ["a0@x.vn", "moi1@y.vn", "moi2@y.vn"]
    # dán lại đúng danh sách đó: không tự gửi trùng, không tạo lô rác, muốn gửi lại thì phải nói rõ
    n = len(c.get(B + "/lots").json()["lots"])
    k = c.post(B + "/runs/check", json=q).json()
    assert (k["ready"], k["fresh"], k["again"]) == (0, 0, 3) and c.post(B + "/runs/check", json={**q, "resend": True}).json()["ready"] == 3
    x = c.post(B + "/runs", json=q)
    assert x.status_code == 409 and x.json()["code"] == "again" and len(c.get(B + "/lots").json()["lots"]) == n
    # thêm vào lô đã có chỉ gửi đúng người vừa dán
    r = c.post(B + "/runs", json={"template_id": T[0]["id"], "text": "moi3@y.vn", "lot": "danh sách của a"}).json()["run"]
    assert r["target"] == 1


def test_send_ticked_rows_and_old_run(mk):
    c, sent, _ = mk
    _add(c, 5)
    _gmail()
    T = render.templates()
    ids = [x["id"] for x in db.q("SELECT id FROM contacts ORDER BY id LIMIT 2")]
    r = c.post(B + "/runs", json={"template_id": T[0]["id"], "pick": {"ids": ids}}).json()["run"]
    assert r["target"] == 2
    _work()
    q = {"template_id": T[1]["id"], "resend": True, "pick": {"run": r["id"]}}
    assert c.post(B + "/runs/check", json=q).json()["ready"] == 2
    assert c.post(B + "/runs", json=q).json()["run"]["target"] == 2
    assert c.post(B + "/runs/check", json={"template_id": T[0]["id"], "pick": {"all": True, "tab": "never", "q": "a"}}).json()["ready"] == 3
    assert c.post(B + "/runs/check", json={"template_id": T[0]["id"], "pick": {}}).status_code == 400, "không chọn ai thì không được hiểu là gửi cả kho"


def test_shared_settings(mk):
    c, _, _ = mk
    _add(c, 4)
    _gmail()
    r = _start(c, 2)
    s = c.put(B + "/settings", json={"hour_from": 8, "hour_to": 17, "rate": 20, "daily_max": 60, "max_gmails": 3, "warmup": False}).json()["set"]
    assert (s["hour_from"], s["hour_to"], s["rate"], s["daily_max"], s["max_gmails"], s["warmup"]) == (8, 17, 20, 60, 3, 0)
    assert queue.detail(r["id"])["hours"] == [8, 17] and queue.detail(r["id"])["rate"] == 20, "đợt đang chạy theo ngay cài đặt mới"
    n = _start(c, 1)
    assert n["hours"] == [8, 17] and n["rate"] == 20
    assert c.put(B + "/settings", json={"hour_from": 9, "hour_to": 8}).status_code == 400
    k = c.post(B + "/runs/check", json={"template_id": 1}).json()
    h = time.localtime().tm_hour
    assert bool(k["opens"]) == (not 8 <= h < 17)


def test_errors(mk):
    c, sent, fail = mk
    _add(c, 4)
    _gmail()
    fail["a0@x.vn"] = senders.SendError("temp", "Lỗi tạm thời")
    fail["a1@x.vn"] = senders.SendError("recipient", "Hộp thư không tồn tại")
    r = _start(c, 4)
    _work()
    v = _st(r["id"])
    assert (v["status"], v["sent"], v["failed"]) == ("completed", 2, 2)
    logs = {x["email"]: x["error_message"] for x in c.get(f"{B}/runs/{r['id']}?status=failed").json()["rows"]}
    assert "đã thử 3 lần" in logs["a0@x.vn"] and "không tồn tại" in logs["a1@x.vn"]
    o = c.get(B + "/overview").json()
    assert (o["never"], o["sent"], o["bad"]) == (1, 2, 1)  # lỗi tạm về kho để gửi lại, hộp thư chết thì loại
    row = c.get(B + "/contacts?tab=never").json()["rows"][0]
    assert row["email"] == "a0@x.vn" and "đã thử" in row["error"]


def test_bad_gmail_hands_over(mk):
    c, sent, fail = mk
    _add(c, 6)
    x, _ = _gmail("s1"), _gmail("s2")
    fail["s1"] = senders.SendError("auth", "Sai mật khẩu")
    r = _start(c, 6)
    _work()
    assert _st(r["id"])["sent"] == 6 and {m["by"] for m in sent} == {"s2"}
    s = senders.view(senders.get(x))
    assert s["status"] == "error" and senders.get(x)["next_probe_at"] == senders.NEVER_AGAIN  # sai mật khẩu không tự thử lại


def test_quota_waits_then_continues(mk):
    c, sent, _ = mk
    _add(c, 5)
    i = _gmail(quota=2)
    r = _start(c, 5)
    assert r["eta_ts"] > queue._midnight(time.time()) + 2 * 86400 and r["phase"] == "running"
    _work(6)
    assert len(sent) == 2 and _st(r["id"])["status"] == "running" and "hết hạn mức" in _st(r["id"])["note"]
    _gmail("them")  # thêm Gmail giữa chừng là được dùng ngay
    _work()
    assert _st(r["id"])["status"] == "completed" and senders.get(i)["sent_today"] == 2


def test_eta(monkeypatch):
    now = senders.today()
    s = [{"id": 1, "status": "active", "quota_day": now, "sent_today": 0, "daily_quota": 400}, {"id": 2, "status": "active", "quota_day": now, "sent_today": 0, "daily_quota": 30}]
    monkeypatch.setattr(queue.time, "time", lambda: 1_800_000_000 - 1_800_000_000 % 86400 + 3600.0)  # một giờ cố định trong ngày
    e = queue.eta(120, s, 60)  # 30 thư ở tài khoản nhỏ, 90 thư ở tài khoản lớn: 1,5 giờ
    assert abs(e["ts"] - queue.time.time() - 5400) < 5 and e["days"] == 0
    assert queue.eta(500, s, 60)["days"] == 1
    assert queue.eta(1, s, 60, 0, 24, int(queue.time.time()) + 2 * 86400)["days"] == 2


# ---------- cấu hình lượt gửi ----------


def test_groups_and_times(mk):
    c, sent, _ = mk
    _add(c, 6)
    _gmail()
    _start(c, 4)
    _work()
    k = c.get(B + "/overview").json()
    assert (k["never"], k["sent"], k["times"]) == (2, 4, {"0": 2, "1": 4, "2": 0, "3": 0})
    T = render.templates()
    p = c.post(B + "/runs/check", json={"count": 9, "template_id": T[0]["id"]}).json()
    assert (p["fresh"], p["again"], p["ready"], p["take"]) == (2, 4, 2, 2)  # mặc định chỉ người mới
    q = {"times": [1], "template_id": T[1]["id"]}
    r = _start(c, 3, **q)
    assert r["target"] == 3 and c.get(B + "/contacts?tab=wait").json()["total"] == 3
    _work()
    k = c.get(B + "/overview").json()
    assert k["times"] == {"0": 2, "1": 1, "2": 3, "3": 0} and k["total"] == k["never"] + k["wait"] + k["sent"] + k["bad"]
    x = c.get(B + "/contacts?tab=sent&times=2").json()["rows"]
    assert len(x) == 3 and x[0]["send_count"] == 2 and x[0]["template"] == T[1]["name"]
    h = c.get(f"{B}/contacts/{x[0]['id']}/history").json()["rows"]
    assert [y["name"] for y in h] == [T[1]["name"], T[0]["name"]] and h[0]["sender"] == "s1@gmail.com"
    assert "đã nhận thư" in _start(c, 1, 409, times=[3])["error"] and _start(c, 1, 400, times=[])["error"]
    csv = c.get(B + "/contacts/export?tab=sent&times=2").content.decode("utf-8-sig").splitlines()
    assert len(csv) == 4 and csv[0].startswith("Email,Tên,Lô,Tình trạng,Số lần gửi")


def test_schedule_and_hours(mk):
    c, sent, _ = mk
    _add(c, 2)
    _gmail()
    r = _start(c, 2, start_at=db.now() + 3600)
    assert r["phase"] == "scheduled" and r["opens_at"] > db.now()
    _work(2)
    assert not sent
    db.ex("UPDATE campaigns SET start_at=0, hour_from=?, hour_to=? WHERE id=?", (25, 26, r["id"]))  # ngoài giờ gửi
    _work(2)
    assert not sent and _st(r["id"])["phase"] == "waiting"
    db.ex("UPDATE campaigns SET hour_from=0, hour_to=24 WHERE id=?", (r["id"],))
    _work(3)
    assert len(sent) == 2
    assert "Giờ ngừng" in _start(c, 1, 400, hour_from=20, hour_to=8)["error"]


def test_warmup_and_google_limit(mk):
    i = _gmail(quota=500)
    cap = lambda: senders.live()[0]["cap"]  # noqa: E731
    assert cap() == 50
    for d in (1, 2):
        db.ex("INSERT INTO campaign_logs(campaign_id, contact_id, sender_account_id, status, sent_at) VALUES(0,0,?,'sent',?)", (i, db.now() - d * 86400 - 60))
    senders._hist["t"] = 0
    assert cap() == 120
    senders.set_warmup(False)
    assert cap() == 500
    with pytest.raises(BizError):
        senders.save({"daily_quota": 501}, i)
    queue._on_fail(senders.get(i), {"id": 0, "contact_id": 0, "attempts": 0}, 0, senders.SendError("quota", "Hết hạn mức"))
    assert not senders.usable(senders.live()[0]) and senders.listing()[0]["rest_until"] > db.now()


def test_daily_max_and_bench(mk):
    """Trần chung mỗi ngày và số Gmail gửi cùng lúc; Gmail dự phòng tự vào thay khi Gmail phía trước hỏng."""
    a, b, _ = _gmail("s1"), _gmail("s2"), _gmail("s3")
    senders.set_warmup(False)
    db.ex("UPDATE marketing_settings SET daily_max=100, max_gmails=2 WHERE id=1")
    assert [(x["cap"], bool(x.get("bench"))) for x in senders.live()] == [(100, False), (100, False), (0, True)]
    assert [senders.per_day(x) for x in senders.live()] == [100, 100, 0]
    senders.mark_error(a, senders.SendError("auth", "sai"))
    assert [x["cap"] for x in senders.live()][1:] == [100, 100]
    senders.mark_error(b, senders.SendError("busy", "tạm giữ"))
    x = senders.get(b)
    assert x["status"] == "active" and x["rest_until"] > db.now() + 600, "Google giữ tạm thì nghỉ, không coi là hỏng"


def test_deleted_contact_not_sent_twice(mk):
    c, sent, _ = mk
    _add(c, 2)
    _gmail()
    _start(c, 2)
    _work()
    c.post(B + "/contacts/delete", json={"all": True, "tab": "all"})
    _add(c, 3)
    assert c.post(B + "/runs/check", json={"template_id": 1}).json()["fresh"] == 1, "xóa rồi nhập lại vẫn nhớ đã gửi"


def test_guard_stops_bad_list(mk):
    c, sent, fail = mk
    _add(c, 60)
    _gmail()
    for i in range(0, 60, 3):
        fail[f"a{i}@x.vn"] = senders.SendError("recipient", "Hộp thư không tồn tại")
    r = _start(c, 60)
    _work(60)
    v = _st(r["id"])
    assert v["status"] == "paused" and "Tự tạm dừng" in v["note"] and v["sent"] + v["failed"] == 30
    c.post(f"{B}/runs/{r['id']}/resume")
    _work(60)
    assert _st(r["id"])["status"] == "completed"


def test_inbox_bounce_and_stop(mk, monkeypatch):
    c, sent, _ = mk
    _add(c, 3)
    _gmail()
    r = _start(c, 3)
    _work()
    raw = lambda st: f"From: Mail Delivery Subsystem <mailer-daemon@googlemail.com>\r\nX-Failed-Recipients: a0@x.vn\r\n\r\nFinal-Recipient: rfc822; a0@x.vn\r\nAction: failed\r\nStatus: {st}\r\n".encode()  # noqa: E731
    assert (inbox._bounced(raw("5.1.1")), inbox._bounced(raw("4.2.2")), inbox._bounced(raw("5.7.1"))) == (["a0@x.vn"], [], [])
    tok = db.one("SELECT unsub_token t FROM contacts WHERE email='a1@x.vn'")["t"]
    monkeypatch.setattr(inbox, "fetch", lambda row, since: (["a0@x.vn", "la@x.vn"], [tok, "khong-co"]))
    db.ex("UPDATE sender_accounts SET inbox_at=0")
    inbox.due()
    assert {x["email"]: x["status"] for x in db.q("SELECT email, status FROM contacts")} == {"a0@x.vn": "bounced", "a1@x.vn": "unsubscribed", "a2@x.vn": "sent"}
    assert (_st(r["id"])["sent"], _st(r["id"])["failed"]) == (2, 1)


# ---------- mẫu thư ----------


def test_blocks_edit_and_images(mk):
    c, _, _ = mk
    P = B + "/templates"
    D = {"color": "#1D4ED8", "blocks": [{"t": "head", "name": "Shop tôi", "sub": "Báo giá 01/01/2020", "avatar": "/uploads/kh.png"}, {"t": "text", "text": "Xin chào\n\nĐoạn hai", "align": "center"}, {"t": "image", "src": "/uploads/kh.png", "url": ""}, {"t": "items", "rows": [{"name": "A", "price": "1đ", "icon": "zap"}, {"name": "B", "price": "x", "icon": "la"}]}, {"t": "line"}, {"t": "button", "text": "Mua", "align": "center"}, {"t": "la"}]}
    r = c.post(P + "/preview", json={"subject": "s", "data": D, "edit": True}).json()
    assert [b["t"] for b in r["data"]["blocks"]] == ["head", "text", "image", "items", "line", "button"] and r["data"]["blocks"][0]["sub"] == ""
    assert 'data-b="5"' in r["html"] and "contenteditable" in r["html"] and "#1d4ed8" in r["html"] and "i-zap.png" in r["html"]
    r = c.post(P + "/preview", json={"subject": "s", "data": D}).json()
    assert "data-b" not in r["html"] and "contenteditable" not in r["html"] and r["html"].count("</p>") == 3
    assert c.post(P + "/preview", json={"subject": "s", "data": {"blocks": [{"t": "image", "src": "javascript:x"}]}}).status_code == 400
    from app.core import config

    (config.UPLOAD_DIR / "kh.png").write_bytes(b"\x89PNG")
    h, files = design.attach(r["html"])
    assert set(files) == {"kh", "i-zap"} and 'src="cid:kh"' in h and "/uploads/" not in h


def test_social_toggle(monkeypatch):
    ch = [{"kind": "zalo", "label": "Zalo", "href": "https://zalo.me/0912345678"}, {"kind": "telegram", "label": "Telegram", "href": "https://t.me/shop"}]
    monkeypatch.setattr(design, "public_contacts", lambda: ch)
    h = lambda off: render.compile_("s", {"blocks": [{"t": "title", "text": "x"}, {"t": "social", "off": off}]})["body_html"]  # noqa: E731
    assert "zalo.me/0912345678" in h([]) and "s-telegram.png" in h([])
    assert "t.me/shop" not in h(["https://t.me/shop"]) and "zalo.me" in h(["https://t.me/shop"])


def test_letter_invites(monkeypatch):
    """Thư mời xem trang web bằng một dòng chữ, có logo sản phẩm, kênh liên hệ có tên; mẫu cũ ghi Mua ngay tự đổi."""
    monkeypatch.setattr(design, "public_contacts", lambda: [{"kind": "zalo", "label": "Zalo", "href": "https://zalo.me/09"}])
    monkeypatch.setattr(design.site, "base", lambda: "https://motnghin.vn")
    old = {"blocks": [{"t": "title", "text": "Canva"}, {"t": "button", "text": "Mua ngay", "url": ""}, {"t": "social", "off": []}]}
    h = render.compile_("s", old)["body_html"]
    assert "Mua ngay" not in h and design.CTA in h and ">motnghin.vn</span>" in h and design.HELP in h and ">Zalo</span>" in h
    b = [{"t": "title", "text": "Canva", "logo": "/static/img/mail/p-canva.png"}, {"t": "button", "text": "Mua ngay", "kind": "btn"}, {"t": "social", "text": "Nhắn shop"}]
    h = render.compile_("s", {"blocks": b})["body_html"]
    assert "p-canva.png" in h and ">Mua ngay</a>" in h and "Nhắn shop" in h  # người soạn tự chọn dạng nút thì giữ
    assert "p-canva" in design.attach(h)[1]


def test_review():
    d = design.clean({"title": "KHẨN CẤP", "body": "Bấm https://bit.ly/a", "btn": "Mua"})
    w = " ".join(design.review("MUA NGAY HÔM NAY!!", d))
    assert all(x in w for x in ("viết hoa", "chấm than", "rút gọn", "kiểu thư rác")) and not design.review("Bảng giá tháng 12", design.clean({"title": "Bảng giá", "body": "Vài gói bạn hay hỏi.", "btn": "Xem"}))


# ---------- mẫu thư ----------


def test_template_bill(mk):
    c, sent, fail = mk
    d = {"title": "Ưu <b", "body": "Dòng 1 <3\nDòng 2\n\nXem https://x.vn/a. nhé", "items": [{"name": "Canva & Pro", "price": "5.000đ", "old": "9.000đ"}, {"name": ""}], "btn": "Xem thêm tại", "note": "Hết 31/12"}
    t = c.post(B + "/templates", json={"name": "A", "subject": " Chào  bạn ", "data": d}).json()["item"]
    h = t["html"]
    assert t["subject"] == "Chào bạn" and len(next(b for b in t["data"]["blocks"] if b["t"] == "items")["rows"]) == 1
    assert "Ưu &lt;b" in h and "&lt;3<br>Dòng 2</p>" in h and 'href="https://x.vn/a"' in h and "Canva &amp; Pro" in h and "line-through" in h
    assert "/#shop\"" in h and "Xem thêm tại</span> <span" in h and "Mua ngay" not in h and h.count("Hủy nhận thư") == 1 and "{{" not in h
    m = render.render(render.template(t["id"]), render.values(None, "", {}))
    assert "Canva & Pro: 5.000đ" in m["text"] and "Xem thêm tại: http" in m["text"] and "{{" not in m["text"]
    P = "/templates"
    assert "{{la}}" in c.post(B + P, json={"subject": "s", "data": {"body": "Chào {{la}}"}}).json()["error"]
    assert c.post(B + P, json={"subject": "s", "data": {}}).status_code == 400
    assert c.post(B + P, json={"subject": "s", "data": {"title": "x", "btn": "a", "url": "javascript:alert(1)"}}).status_code == 400
    x = {"subject": "Thử", "data": d, "to": "toi@x.vn"}
    assert c.post(B + P + "/test", json=x).status_code == 400  # chưa có Gmail
    i = _gmail()
    assert c.post(B + P + "/test", json=x).status_code == 200 and sent[-1]["to"] == "toi@x.vn" and "<!doctype html>" in sent[-1]["html"]
    fail["toi@x.vn"] = senders.SendError("auth", "Sai mật khẩu")
    assert c.post(B + P + "/test", json=x).json()["error"] == "Sai mật khẩu" and senders.get(i)["status"] == "error"
    assert c.delete(f"{B}{P}/{t['id']}").status_code == 200


def test_template_live_price(mk, monkeypatch):
    live = [{"id": 7, "name": "Canva Pro", "price": "6.000đ", "old": ""}]
    monkeypatch.setattr(design, "products", lambda: live)
    d = {"title": "x", "items": [{"pid": 7, "name": "tên cũ", "price": "5.000đ"}, {"pid": 8, "name": "đã ẩn", "price": "1đ"}], "btn": "Mua"}
    h = render.compile_("s", d)["body_html"]
    assert "6.000đ" in h and "5.000đ" not in h and "đã ẩn" not in h and 'href="{{web}}/#shop/7"' in h


def test_template_own_html():
    raw = "<html><body><h1>Thư riêng</h1></body></html>"
    m = render.render(render.compile_("s", {"body": raw}), render.values(None, "", {}))
    assert m["html"].startswith("<html><body><h1>Thư riêng</h1>") and m["html"].index("Hủy nhận thư") < m["html"].index("</body>")
    assert "Thư riêng" in m["text"]


# ---------- kho Gmail ----------


def test_parse_gmail_lines():
    p = senders.parse(
        "a@gmail.com|Mk@123|abcd efgh ijkl mnop|kp@x.vn|0912345678|Kho 1\n"
        "b@gmail.com\tmatkhau9\tkp2@x.vn\t+84 912 345 678\n"
        "c@gmail.com abcd efgh ijkl mnop Shop hai\nd@gmail.com 0988777666"
    )
    assert p[0] == {"email": "a@gmail.com", "pw": "Mk@123", "password": "abcd efgh ijkl mnop", "remail": "kp@x.vn", "totp": "", "rphone": "0912345678", "label": "Kho 1"}
    assert (p[1]["pw"], p[1]["remail"], p[1]["rphone"], p[1]["password"]) == ("matkhau9", "kp2@x.vn", "+84 912 345 678", "")
    assert (p[2]["password"], p[2]["pw"], p[2]["label"]) == ("abcd efgh ijkl mnop", "", "Shop hai")
    assert p[3]["pw"] == "0988777666"  # ô đầu sau Gmail là mật khẩu, kể cả khi giống số điện thoại
    x = senders.parse("SĐT khôi phục\tGmail\tMật khẩu\tEmail khôi phục\tMật khẩu ứng dụng\n0912345678\te@gmail.com\tp w\tk@x.vn\t")
    assert len(x) == 1 and (x[0]["email"], x[0]["pw"], x[0]["rphone"], x[0]["remail"]) == ("e@gmail.com", "p w", "0912345678", "k@x.vn")


def test_gmail_vault(mk):
    c, _, fail = mk
    fail["probe:Kho 2"] = senders.SendError("auth", "Sai mật khẩu ứng dụng")
    S = B + "/senders"
    rows = [
        {"email": "A@gmail.com", "pw": "BiMat#1", "remail": "kp@x.vn", "rphone": "0912 345 678", "label": "Kho 1"},
        {"email": "b@gmail.com", "password": PW, "label": "Kho 2"},
        {"email": "c@yahoo.com", "pw": "x"},
        {"email": "d@gmail.com", "password": "ngan"},
        {"email": "e@gmail.com", "rphone": "12"},
        {},
    ]
    r = c.post(S, json={"rows": rows, "daily_quota": 300, "from_name": "Shop"}).json()
    assert (r["created"], [e["row"]["email"] for e in r["errors"]]) == (2, ["c@yahoo.com", "d@gmail.com", "e@gmail.com"])
    assert [x["ok"] for x in r["checks"]] == [False]
    assert "BiMat#1" not in str(db.q("SELECT * FROM sender_accounts"))  # nằm trong kho ở dạng mã hóa
    it = {x["email"]: x for x in c.get(S).json()["items"]}
    a, b = it["a@gmail.com"], it["b@gmail.com"]
    assert (a["status"], a["pw"], a["password"], a["remail"], a["rphone"]) == ("stored", "BiMat#1", "", "kp@x.vn", "0912345678")
    assert b["status"] == "error"
    assert b["password"] == PW
    # tải ra rồi nhập ngược lại phải khớp từng ô
    for kind in ("csv", "xlsx"):
        if kind == "xlsx":
            pytest.importorskip("openpyxl")
        f = c.get(f"{S}/export?kind={kind}").content
        back = c.post(S + "/parse", json={"filename": "k." + kind, "data_b64": base64.b64encode(f).decode()}).json()["rows"]
        assert back[0] == {"email": "a@gmail.com", "pw": "BiMat#1", "password": "", "totp": "", "remail": "kp@x.vn", "rphone": "0912345678", "label": "Kho 1"} and back[1]["password"] == PW
    assert db.one("SELECT 1 FROM audit WHERE action='marketing.sender_export'") and "BiMat" not in str(db.q("SELECT * FROM audit"))
    assert c.put(f"{S}/{a['id']}", json={"status": "active"}).status_code == 400
    # nhập lại cùng Gmail: chỉ điền thêm ô mới, ô trống giữ nguyên
    r = c.post(S, json={"rows": [{"email": "a@gmail.com", "password": PW}], "daily_quota": "", "from_name": ""}).json()
    a = next(x for x in c.get(S).json()["items"] if x["email"] == "a@gmail.com")
    assert r["updated"] == 1 and (a["status"], a["pw"] == "BiMat#1", a["label"], a["from_name"], a["daily_quota"]) == ("active", True, "Kho 1", "Shop", 300)
    assert c.put(f"{S}/{a['id']}", json={"email": "b@gmail.com"}).status_code == 409
    assert c.put(f"{S}/{a['id']}", json={"rphone": "", "label": "Máy số 3"}).json()["item"]["rphone"] == ""
    ids = [a["id"], b["id"]]
    assert c.post(S + "/bulk", json={"ids": ids, "action": "set", "daily_quota": 150}).json()["changed"] == 2
    assert {x["daily_quota"] for x in c.get(S).json()["items"]} == {150}
    c.post(S + "/bulk", json={"ids": ids, "action": "paused"})
    assert {x["status"] for x in c.get(S).json()["items"]} == {"paused"}
    assert c.post(S + "/bulk", json={"ids": ids, "action": "delete"}).json()["changed"] == 2 and not c.get(S).json()["items"]


def test_totp():
    assert senders.totp_key("abcd 2345 abcd 2345") == "ABCD2345ABCD2345" and senders.totp_key("otpauth://totp/a?secret=ABCD2345ABCD2345&issuer=G") == "ABCD2345ABCD2345" and senders.totp_key("") == ""
    with pytest.raises(BizError):
        senders.totp_key("123")
    K = "abcd 2345 efgh 2345 ijkl 2345 mnop 2345"
    row = {"vault_enc": security.seal('{"pw": "matkhau + 2fa: %s"}' % K)}
    v = senders._vault(row)
    assert v["pw"].startswith("matkhau") and v["totp"] == K.replace(" ", "").upper(), "mã 2FA nằm chung ô mật khẩu tự tách ra"
    p = senders.parse(f"a@gmail.com|Mk@1|abcd efgh ijkl mnop|{K.upper()}|kp@x.vn")
    assert (p[0]["pw"], p[0]["password"], p[0]["totp"], p[0]["remail"]) == ("Mk@1", "abcd efgh ijkl mnop", K.upper(), "kp@x.vn")


def test_check_covers_reading(mk, monkeypatch):
    """Nút Kiểm tra thử cả gửi lẫn đọc: gửi được mà đọc hỏng vẫn báo hỏng, tốt thì xóa luôn cảnh báo cũ."""
    monkeypatch.undo()
    i = _gmail()
    mailbox.ensure()
    db.ex("INSERT OR REPLACE INTO box_sync(acc_id, error, fails) VALUES(?,'lỗi cũ',9)", (i,))
    assert senders.listing()[0]["read_error"] == "lỗi cũ"
    monkeypatch.setattr(senders, "probe", lambda row: None)

    class Ok:
        def select(self, *a, **k):
            return "OK", [b"1"]

        def logout(self):
            pass

    def bad(row):
        raise OSError("timed out")

    monkeypatch.setattr(mailbox, "_imap", bad)
    assert not senders.test(i)["ok"] and senders.listing()[0]["read_error"] == mailbox.RETRY
    monkeypatch.setattr(mailbox, "_imap", lambda row: Ok())
    assert senders.test(i) == {"ok": True, "error": ""} and senders.listing()[0]["read_error"] == ""
    for n in range(3):  # mạng chập chờn: lần thứ ba mới báo
        mailbox.note(i, OSError("timed out"))
        assert bool(senders.listing()[0]["read_error"]) == (n == 2)
    db.ex("DELETE FROM box_sync")


def test_letters(mk, monkeypatch):
    c, sent, _ = mk
    monkeypatch.setattr(letter, "prices", lambda: [{"sku": "CAPCUT7D", "name": "CapCut Pro 7 ngày", "price": "12.000đ"}])
    T = [t for t in render.templates() if t["data"].get("style") == "letter"]
    assert len(T) >= len(letters.LETTERS) and len({t["group"] for t in T}) >= 5
    for t in T:
        assert "{{" not in t["html"] and "Báo giá" not in t["html"] and ("<img" in t["html"]) == (t["group"] == "Có hình") and t["html"].count("Hủy nhận thư") == 1, t["name"]
        assert not design.review(t["subject"], t["data"]), t["name"]
        assert "cùng trường" not in t["html"], "không nhận vơ là người quen"
    i = c.post(B + "/templates", json={"name": "A", "subject": "{{ten}} ơi, gói 7 ngày {{gia:CAPCUT-7D}}", "data": {"style": "letter", "html": '<p onclick="x()" style="color:red;position:fixed">Chào {{ten}}, giá {{gia:CAPCUT-7D}}<script>alert(1)</script></p><img src="x" onerror="y"><a href="javascript:a">b</a><p>{{nguoi_gui}}</p>'}}).json()["item"]
    h = i["data"]["html"]
    assert not any(x in h for x in ("onclick", "script", "position", "onerror", "javascript", "<img")) and "color:red" in h
    f = c.post(B + "/templates/files", json={"name": "bang gia.pdf", "data": base64.b64encode(b"%PDF").decode()}).json()["file"]
    assert c.post(B + "/templates/files", json={"name": "a.exe", "data": "YQ=="}).status_code == 400
    c.put(f"{B}/templates/{i['id']}", json={"name": "A", "subject": i["subject"], "data": {**i["data"], "files": [f]}})
    c.post(B + "/contacts/import", json={"text": "Nguyễn Văn An, an@x.vn\nb@x.vn"})
    db.ex("UPDATE contacts SET name='Nguyễn Văn An' WHERE email='an@x.vn'")
    g = _gmail()
    senders.save({"from_name": "Minh"}, g)
    got = []
    monkeypatch.setattr(senders, "smtp_send", lambda row, to, subject, html, text, unsub, extra=(): got.append((to, subject, html, text, [x["name"] for x in extra])) or f"<l-{to}>")
    _start(c, 2, template_id=i["id"])
    _work()
    x = {g[0]: g for g in got}
    assert x["an@x.vn"][1] == "An ơi, gói 7 ngày 12.000đ" and "Chào bạn, giá 12.000đ" in x["b@x.vn"][2] and "Minh" in x["an@x.vn"][2] and x["an@x.vn"][4] == ["bang gia.pdf"]
    assert "unsub/" in x["an@x.vn"][3]
    r = c.get("/api/admin/mailbox/threads?f=sent").json()["rows"]
    assert {t["peer"] for t in r} == {"an@x.vn", "b@x.vn"}, "thư đợt gửi có ngay trong mục Đã gửi"
    m = c.get(f"/api/admin/mailbox/threads/{r[0]['id']}").json()["msgs"][0]
    assert m["self"] and "unsub/" not in m["html"] + m["text"] and m["files"][0]["name"] == "bang gia.pdf"


def test_stored_gmail_does_not_send(mk):
    c, _, _ = mk
    _add(c, 1)
    c.post(B + "/senders", json={"rows": [{"email": "a@gmail.com", "pw": "x"}], "daily_quota": 100})
    assert "Gmail" in _start(c, 1, 400)["error"] and c.get(B + "/overview").json()["accounts"] == 0


def test_upgrade_old_templates():
    old = "<p>Chào bạn,</p><p>Tự sửa <b>rồi</b></p><p><a href=\"{{unsubscribe_url}}\">Hủy</a></p>"
    schema.ensure()
    i = db.ex("INSERT INTO email_templates(name, subject, body_html, body_text, data, updated_at) VALUES('Cũ','Tiêu đề',?,'','',1)", (old,))
    schema._done["path"] = ""
    t = next(x for x in render.templates() if x["id"] == i)
    assert t["name"] == "Cũ" and [b.get("text") for b in t["data"]["blocks"][1:3]] == ["Tiêu đề", "Chào bạn,\n\nTự sửa rồi"]  # chưa mất chữ nào
    db.ex("DELETE FROM email_templates WHERE id=?", (i,))


def test_classify():
    import smtplib

    k = lambda e: senders.classify(e).kind  # noqa: E731
    assert k(smtplib.SMTPAuthenticationError(535, b"5.7.8")) == "auth"
    assert k(smtplib.SMTPAuthenticationError(454, b"4.7.0 Too many login attempts")) == "busy", "Google giữ tạm không phải sai mật khẩu"
    assert k(smtplib.SMTPRecipientsRefused({"a": (550, b"5.1.1 user unknown")})) == "recipient"
    assert k(smtplib.SMTPDataError(550, b"5.4.5 Daily user sending limit exceeded")) == "quota"
    assert k(smtplib.SMTPServerDisconnected("x")) == "conn"


def test_google_login(mk, monkeypatch):
    c, _, _ = mk
    assert c.post(B + "/senders/oauth/start", json={}).status_code == 400 or oauth.config()["ready"]
    assert c.put(B + "/oauth/config", json={"client_id": "sai"}).status_code == 400
    r = c.put(B + "/oauth/config", json={"client_id": "9.apps.googleusercontent.com", "client_secret": "bimat"}).json()
    assert r["ready"] and "bimat" not in str(r)
    st = c.post(B + "/senders/oauth/start", json={"daily_quota": 120}).json()["url"].split("state=")[1].split("&")[0]

    def http(url, data=None, bearer=""):
        if url == oauth.TOKEN_URL:
            if data["grant_type"] == "refresh_token" and data["refresh_token"] != "RT":
                return {"error": "invalid_grant"}
            return {"access_token": "AT", "refresh_token": "RT", "expires_in": 3600}
        return {"email": "Me@Gmail.com"}

    monkeypatch.setattr(oauth, "_http", http)
    assert "Đã kết nối me@gmail.com" in c.get(f"/api/marketing/oauth/callback?state={st}&code=x").text
    assert "hết hạn" in c.get(f"/api/marketing/oauth/callback?state={st}&code=x").text
    s = c.get(B + "/senders").json()["items"][0]
    assert (s["provider"], s["daily_quota"]) == ("gmail_oauth", 120)
    assert c.put(f"{B}/senders/{s['id']}", json={"label": "Đổi", "daily_quota": 55}).json()["item"]["daily_quota"] == 55
    with pytest.raises(senders.SendError) as e:
        oauth.access_token({"refresh_token": "KHAC"})
    assert e.value.kind == "auth"


# ---------- hủy nhận ----------


def test_unsubscribe(mk):
    c, sent, _ = mk
    _add(c, 1)
    _gmail()
    r = _start(c, 1)
    _work(3)
    u = sent[0]["unsub"]
    path = "/api/" + u.split("/api/")[1]
    assert u in sent[0]["html"] and _st(r["id"])["status"] == "completed"
    pub = TestClient(server.app)
    assert "Xác nhận" in pub.get(path).text
    assert db.one("SELECT status FROM contacts")["status"] == "sent"  # chỉ mở trang thì chưa hủy
    assert pub.post(path).status_code == 200
    assert db.one("SELECT status FROM contacts")["status"] == "unsubscribed"
    assert _add(c, 1)["new"] == 0  # nhập lại cũng không gửi nữa
    _start(c, 1, 400)


def test_admin_only(mk):
    pub = TestClient(server.app)
    for p in ("/overview", "/contacts", "/templates", "/senders", "/oauth/config", "/senders/export", "/contacts/export"):
        assert pub.get(B + p).status_code in (401, 403)
    with pytest.raises(BizError):
        queue.get(999999)


def test_three_admins_overlap(mk):
    """Ba admin gửi cùng lúc, danh sách chồng nhau: mỗi người nhận đúng một thư, mọi Gmail đều được dùng."""
    c, sent, _ = mk
    for i in range(3):
        _gmail(f"g{i}")
    t = render.templates()[0]["id"]
    for k in range(3):
        d = {"template_id": t, "text": "\n".join(f"p{i}@x.vn" for i in range(k * 5, k * 5 + 10))}
        queue.start({**d, "lot": f"Danh sách {k}"}, f"admin{k}")
    assert [r["target"] for r in c.get(B + "/overview").json()["runs"]] == [5, 5, 10]
    _work(60)
    to = [x["to"] for x in sent]
    assert sorted(to) == sorted(f"p{i}@x.vn" for i in range(20)) and {x["by"] for x in sent} == {"g0", "g1", "g2"}
    assert {x["owner"] for x in c.get(B + "/lots").json()["lots"]} == {"admin0", "admin1", "admin2"}
