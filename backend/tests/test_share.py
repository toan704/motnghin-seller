"""Tiền chung của nhóm (D-231): góp, chi, chia lại; tổng khớp từng đồng, dữ liệu kiểu cũ tự chuyển sang."""

import json

import pytest
from test_core import _user, client  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

from app.core import database as db
from app.services import book, share


@pytest.fixture
def uid(client):  # noqa: F811
    share._init()
    for t in ("share_members", "share_rounds", "share_costs"):
        db.ex(f"DELETE FROM {t}")
    for t in ("team_book", "fund_moves"):
        db.ex(f"DROP TABLE IF EXISTS {t}")
    _user(client, "t_share") if not db.one("SELECT 1 FROM users WHERE username='t_share@gmail.com'") else None
    u = db.one("SELECT id FROM users WHERE username='t_share@gmail.com'")["id"]
    db.ex("DELETE FROM orders WHERE user_id=?", (u,))
    db.ex("INSERT INTO share_rounds(no, start_at) VALUES(1, ?)", (db.now() - 5000,))
    yield u
    db.ex("DELETE FROM orders WHERE user_id=?", (u,))


def _o(uid, total, cost, ago, st="completed", ch="web"):
    t = db.now() - ago
    return db.ex("INSERT INTO orders(code,user_id,product_id,product_name,qty,delivered,unit_price,total,cost_total,status,channel,created_at,updated_at) VALUES(?,?,1,'x',1,1,?,?,?,?,?,?,?)", (f"SH{uid}{ago}{total}", uid, total, total, cost, st, ch, t, t))


def _ok(r):
    assert sum(m["amount"] for m in r["members"]) == r["total"] == r["put"] + r["profit"] - r["spend"], "chia khớp từng đồng"


def test_round_trip(uid):
    a, U = _adm(), "/api/admin/team/"
    p0 = book.view()["round"]["profit"]
    oid = _o(uid, 1000001, 400000, 300)
    _o(uid, 0, 50000, 200, ch="warranty")
    _o(uid, 900000, 0, 100, st="processing")
    assert a.get(U + "book").json()["round"]["profit"] - p0 == 550001, "trừ cả tiền nhập hàng đổi bảo hành, đơn đang xử lý chưa tính"
    assert a.post(U + "close", json={}).status_code == 400, "chưa có ai"
    for n in ("An", "Bình", "Chi"):
        assert a.post(U + "member", json={"name": n}).status_code == 200
    assert a.post(U + "member", json={"name": "an"}).status_code == 400
    i, j, k = [m["id"] for m in db.q("SELECT id FROM share_members ORDER BY id")]
    for bad in ({"kind": "in", "amount": 5}, {"kind": "in", "who": i, "amount": 0}, {"kind": "out", "amount": 5}, {"kind": "x", "who": i, "amount": 5, "note": "a"}):
        assert a.post(U + "book", json=bad).status_code == 400
    a.post(U + "book", json={"kind": "in", "who": i, "amount": 2000000})
    a.post(U + "book", json={"kind": "out", "amount": 130000, "note": "Máy chủ"})
    r = a.post(U + "book", json={"kind": "out", "who": j, "amount": 70000, "note": "Điện"}).json()["round"]
    _ok(r)
    m = {x["id"]: x for x in r["members"]}
    assert r["put"] == 2070000 and r["spend"] == 200000 and m[j]["put"] == 70000, "trả trước bằng tiền túi thì tính là đã góp"
    assert abs(m[i]["amount"] - m[k]["amount"] - 2000000) <= 2 and abs(m[j]["amount"] - m[k]["amount"] - 70000) <= 2
    a.delete(U + f"member/{k}")
    a.delete(U + f"member/{i}")
    r = a.get(U + "book").json()["round"]
    _ok(r)
    assert [x["amount"] for x in r["members"] if x["id"] == i] == [2000000], "rời nhóm vẫn lấy lại đủ tiền góp"
    assert a.post(U + "close", json={"total": r["total"] + 1}).status_code == 409, "số vừa đổi thì phải xem lại"
    v = a.post(U + "close", json={"total": r["total"]}).json()
    assert v["round"]["end"] and [x["no"] for x in v["rounds"]] == [2, 1] and v["rounds"][1]["total"] == r["total"] and v["rounds"][1]["put"] == r["put"]
    assert a.post(U + "start", json={"at": db.now() - 9000}).status_code == 400, "đợt sau nối liền đợt trước"
    cur = a.get(U + "book").json()["round"]
    assert cur["no"] == 2 and cur["put"] == cur["spend"] == 0 and not cur["rows"]
    assert a.delete(U + f"book/{r['rows'][0]['id']}").status_code == 400, "đã chia thì không xóa được"
    db.ex("UPDATE orders SET refund=total WHERE id=?", (oid,))
    assert a.get(U + "book").json()["round"]["profit"] == cur["profit"] - 1000001, "hoàn đơn của lần trước trừ vào lần này"
    db.ex("UPDATE orders SET refund=0 WHERE id=?", (oid,))
    a.post(U + "book", json={"kind": "in", "who": j, "amount": 9000})
    back = a.post(U + "reopen", json={"no": 1}).json()["round"]
    assert back["no"] == 1 and back["put"] == r["put"] + 9000 and back["spend"] == r["spend"]
    _ok(back)


def test_loss_is_shared(uid):
    for n in ("An", "Bình"):
        share.member_save(0, n, None)
    i, j = [m["id"] for m in db.q("SELECT id FROM share_members ORDER BY id")]
    p = book.view()["round"]["profit"]
    book.add("in", i, 100000, "")
    book.add("out", 0, 100001 + p, "Mua thử, bị lừa")
    r = book.view()["round"]
    _ok(r)
    assert r["total"] == -1 and [m["amount"] for m in r["members"]] in ([50000, -50001], [49999, -50000]), "lỗ thì ai cũng chịu phần mình"


def test_old_data_moves_over(uid):
    """Chi phí kỳ này và quỹ thử nguồn của bản trước vào sổ mới đúng một lần, bảng cũ còn nguyên."""
    for n in ("An", "Bình"):
        share.member_save(0, n, None)
    i, j = [m["id"] for m in db.q("SELECT id FROM share_members ORDER BY id")]
    r, t = share._open()["id"], db.now()
    db.ex("CREATE TABLE fund_moves (id INTEGER PRIMARY KEY, kind TEXT, member_id INTEGER, amount INTEGER, back INTEGER, src TEXT, item TEXT, qty INTEGER, result TEXT, note TEXT, split TEXT, cost_id INTEGER, at INTEGER)")
    db.ex("INSERT INTO share_costs(round_id, kind, name, amount, at) VALUES(?,'server','VPS',300,?)", (r, t))
    cid = db.ex("INSERT INTO share_costs(round_id, kind, name, amount, at) VALUES(?,'test','Lỗ thử nguồn',60,?)", (r, t))
    for x in (("in", i, 1000, 0, "", 0), ("out", i, 200, 0, "", 0), ("test", 0, 100, 40, "Kho A", 0), ("test", j, 50, 50, "Kho B", 0), ("cover", 0, 60, 0, "", cid)):
        db.ex("INSERT INTO fund_moves(kind, member_id, amount, back, src, item, qty, result, note, split, cost_id, at) VALUES(?,?,?,?,?,'',1,'','','{}',?,?)", (*x, t))
    v = book.view()["round"]
    _ok(v)
    assert v["put"] == 850 and v["spend"] == 360 and v["members"][0]["put"] == 800 and v["members"][1]["put"] == 50
    book.view()
    assert db.one("SELECT COUNT(*) n FROM team_book")["n"] == 5 and db.one("SELECT COUNT(*) n FROM fund_moves")["n"] == 5


def test_old_snapshot_opens(uid):
    snap = {"rev": 10, "cost": 4, "refund": 0, "war": 0, "orders": 1, "bonus": 0, "net": 6, "late": 0, "spend": 1, "pot": 5, "costs": [{"id": 1, "kind": "server", "name": "VPS", "amount": 1, "at": 1, "auto": 0}], "members": [{"id": 1, "name": "An", "part": 1, "pct": 100, "amount": 5}]}
    db.ex("UPDATE share_rounds SET end_at=?, snap=? WHERE no=1", (db.now() - 10, json.dumps(snap)))
    db.ex("INSERT INTO share_rounds(no, start_at) VALUES(2, ?)", (db.now() - 10,))
    v = book.view(1)
    assert v["round"]["total"] == 5 and v["round"]["rows"][0]["note"] == "VPS" and v["round"]["members"][0]["put"] == 0


def test_income_adds_up(uid):
    """Lãi = doanh thu - tiền nhập - thưởng nạp, cộng hai khoảng liền nhau bằng cả khoảng."""
    _o(uid, 500000, 200000, 60)
    a, b = db.now() - 4000, db.now() + 5
    s = share.income(a, b)
    assert s["net"] == s["rev"] - s["cost"] - s["bonus"] and share.income(a, a + 100)["net"] + share.income(a + 100, b)["net"] == s["net"]


def test_proof_photos(uid):
    """Ảnh minh chứng: chỉ quản trị xem, xem được cả sau khi chia, xóa khoản thì ảnh cũng đi."""
    a, U = _adm(), "/api/admin/team/"
    share.member_save(0, "An", None)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    b = a.post(U + "book", json={"kind": "out", "amount": 1000, "note": "Máy chủ"}).json()["id"]
    assert a.post(U + f"book/{b}/pic", content=b"<svg onload=x>").status_code == 400
    r = a.post(U + f"book/{b}/pic", content=png).json()["round"]["rows"][0]
    p = r["pics"][0]
    g = a.get(U + f"pic/{p}")
    assert g.content == png and g.headers["content-type"] == "image/png"
    from fastapi.testclient import TestClient

    from app.main import app

    assert TestClient(app).get(U + f"pic/{p}").status_code in (401, 403), "người ngoài không xem được"
    for _ in range(5):
        a.post(U + f"book/{b}/pic", content=png)
    assert a.post(U + f"book/{b}/pic", content=png).status_code == 400, "tối đa 6 ảnh"
    c = a.post(U + "book", json={"kind": "out", "amount": 5, "note": "x"}).json()["id"]
    a.post(U + f"book/{c}/pic", content=png)
    f = db.one("SELECT stored FROM team_pics WHERE book_id=?", (c,))["stored"]
    assert (book.DIR / f).exists()
    a.delete(U + f"book/{c}")
    assert not (book.DIR / f).exists() and not db.q("SELECT 1 FROM team_pics WHERE book_id=?", (c,))
    v = a.post(U + "close", json={}).json()["round"]
    assert len(v["rows"][0]["pics"]) == 6 and a.get(U + f"pic/{p}").status_code == 200, "chia xong vẫn đối chiếu được"
    assert a.delete(U + f"pic/{p}").status_code == 400
