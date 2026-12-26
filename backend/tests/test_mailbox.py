"""Hộp thư: chỉ lấy thư của khách, gom đúng luồng, không trùng, phản hồi đúng Gmail và đúng luồng, lỗi gửi giữ lại được."""

import base64
import re

import pytest
from test_core import client  # noqa: F401
from test_marketing import _add, _gmail, _start, _work, mk  # noqa: F401

from app.core import database as db
from app.services.marketing import mailbox, schema, senders

M = "/api/admin/mailbox"


class Imap:
    """Gmail giả: INBOX và Đã gửi, trả lời đúng khuôn của imaplib."""

    def __init__(self, box):
        self.b, self.cur, self.full = box, "", 0

    def select(self, name, readonly=False):
        assert readonly
        self.cur = "sent" if "Sent" in name else "inbox"
        return "OK", [b"1"]

    def response(self, _):
        return "UIDVALIDITY", [b"7"]

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\HasNoChildren \\Sent) "/" "[Gmail]/Sent Mail"']

    def uid(self, cmd, *a):
        L = self.b[self.cur]
        if cmd == "SEARCH":
            m = re.match(r"UID (\d+):", a[1])
            return "OK", [" ".join(str(i) for i in sorted(L) if not m or i >= int(m[1]) or i == max(L)).encode()]
        ids = [int(x) for x in a[0].split(",")]
        if "HEADER" not in a[1]:
            self.b["read"] += 1
        return "OK", [x for i in ids for x in ((f"1 (UID {i} BODY[] {{1}}".encode(), L[i]), b")")]

    def logout(self):
        pass


@pytest.fixture
def mb(mk, monkeypatch):  # noqa: F811
    mailbox.ensure()
    for t in ("box_threads", "box_msgs", "box_sync"):
        db.ex(f"DELETE FROM {t}")
    c, sent, fail = mk
    out, box = [], {"inbox": {}, "sent": {}, "read": 0}

    def fake(row, to, *_):
        sent.append(to)
        return f"<mk-{to}>"

    monkeypatch.setattr(senders, "smtp_send", fake)
    monkeypatch.setattr(mailbox, "_imap", lambda row: Imap(box))

    def smtp(acc, e):
        if "smtp" in fail:
            raise fail["smtp"]
        out.append((acc["label"], e))

    monkeypatch.setattr(mailbox, "_smtp", smtp)
    _gmail("s1")
    _add(c, 3)
    _start(c, 3)
    _work(10)
    assert sync() == []
    return c, box, out, fail


def eml(frm, subj, text, mid, ref="", to="s1@gmail.com", extra=""):
    r = f"In-Reply-To: {ref}\r\nReferences: {ref}\r\n" if ref else ""
    return f"From: {frm}\r\nTo: {to}\r\nSubject: {subj}\r\nMessage-ID: {mid}\r\n{r}{extra}Date: Fri, 24 Dec 2027 10:00:00 +0700\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{text}".encode()


def sync():
    return mailbox.sync(db.one("SELECT * FROM sender_accounts LIMIT 1"))


def test_msgid_kept(mb):
    assert {r["msgid"] for r in db.q("SELECT msgid FROM campaign_logs")} == {f"<mk-a{i}@x.vn>" for i in range(3)}


def test_only_customers(mb):
    c, box, _, _ = mb
    box["inbox"] = {
        1: eml("Ngân hàng <no@bank.vn>", "Số dư", "riêng tư", "<b1>"),
        2: eml("An <a0@x.vn>", "Re: Báo giá", "Cho mình hỏi giá\n\nOn Thu, Dec 24, 2026 at 9:00 AM S <s1@gmail.com> wrote:\n> cũ", "<r1>", "<mk-a0@x.vn>"),
        3: eml("Mail Delivery <mailer-daemon@googlemail.com>", "Failure", "x", "<d1>", "<mk-a1@x.vn>"),
        4: eml("a2@x.vn", senders.STOP + " abc", "", "<h1>"),
        5: eml("Chị khác <other@y.vn>", "Re: Báo giá", "Mình trả lời từ địa chỉ khác", "<r2>", "<mk-a1@x.vn>"),
    }
    assert len(sync()) == 2
    assert box["read"] == 2, "thư riêng không được tải nội dung"
    d = c.get(M + "/threads?f=inbox").json()
    assert {r["peer"] for r in d["rows"]} == {"a0@x.vn", "other@y.vn"}
    t = next(r for r in d["rows"] if r["peer"] == "a0@x.vn")
    assert t["last_text"] == "Cho mình hỏi giá" and t["unread"] == 1
    assert sync() == [] and c.get(M + "/state").json()["counts"]["unread"] == 2, "đọc lại không nhân đôi"


def test_reply_threads_and_phone(mb):
    c, box, out, _ = mb
    box["inbox"][2] = eml("Hoàng An <a0@x.vn>", "Re: Báo giá", "Giá sao?", "<r1>", "<mk-a0@x.vn>")
    t = sync()[0]
    d = c.get(f"{M}/threads/{t}").json()
    assert [m["self"] for m in d["msgs"]].count(0) == 1 and c.get(M + "/state").json()["counts"]["unread"] == 0
    mk0 = next(m["text"] for m in d["msgs"] if m["self"])  # thư của đợt gửi mở đầu cuộc thư
    f = [{"name": "bang-gia.txt", "data": base64.b64encode(b"xin chao").decode()}]
    r = c.post(f"{M}/threads/{t}/send", json={"text": "Dạ 50k <b>nhé</b>", "files": f}).json()
    assert r["msg"]["status"] == "sent"
    who, e = out[0]
    assert who == "s1" and e["To"] == "a0@x.vn" and e["Subject"].startswith("Re: ") and e["In-Reply-To"] == "<r1>" and "<mk-a0@x.vn>" in e["References"]
    h = e.get_body(("html",)).get_content()
    assert "Hoàng An &lt;a0@x.vn&gt;" in h, "tên có dấu trong phần trích phải đọc được"
    assert "&lt;b&gt;" in h and "gmail_quote" in h and "Giá sao?" in h
    assert [a.get_filename() for a in e.iter_attachments()] == ["bang-gia.txt"]
    # Gmail tự cất bản vừa gửi vào Đã gửi, và chủ trả lời thêm một thư bằng điện thoại
    box["sent"] = {1: e.as_bytes(), 2: eml("s1@gmail.com", "Re: Báo giá", "Từ điện thoại", "<p1>", "<r1>", "a0@x.vn"), 3: eml("s1@gmail.com", "Riêng", "bí mật", "<p2>", "", "ban@z.vn")}
    box["inbox"][3] = eml("a0@x.vn", "Re: Báo giá", "Ok lấy 1", "<r3>", e["Message-ID"])
    sync()
    ms = c.get(f"{M}/threads/{t}").json()["msgs"]
    assert sorted(m["text"] for m in ms) == sorted([mk0, "Giá sao?", "Dạ 50k <b>nhé</b>", "Từ điện thoại", "Ok lấy 1"])
    assert db.one("SELECT COUNT(*) n FROM box_threads WHERE got>0")["n"] == 1


def test_failed_send_kept(mb):
    c, box, out, fail = mb
    box["inbox"][2] = eml("a0@x.vn", "Re: Báo giá", "Alo", "<r1>", "<mk-a0@x.vn>")
    t = sync()[0]
    fail["smtp"] = senders.SendError("conn", "Mất kết nối")
    m = c.post(f"{M}/threads/{t}/send", json={"text": "Chào"}).json()["msg"]
    assert m["status"] == "failed" and m["error"] == "Mất kết nối" and not out
    assert c.get(M + "/threads?f=wait").json()["total"] == 1, "gửi lỗi thì khách vẫn đang chờ"
    del fail["smtp"]
    assert c.post(f"{M}/msgs/{m['id']}/retry").json()["msg"]["status"] == "sent"
    assert c.post(f"{M}/msgs/{m['id']}/retry").status_code == 400 and len(out) == 1
    assert c.post(f"{M}/threads/{t}/send", json={"text": " "}).status_code == 400


def test_folders_and_compose(mb):
    c, box, out, _ = mb
    box["inbox"][2] = eml("a0@x.vn", "Re: Báo giá", "Alo", "<r1>", "<mk-a0@x.vn>")
    t = sync()[0]

    def do(a):
        return c.post(M + "/act", json={"ids": [t], "act": a}).json()

    n = lambda f: c.get(f"{M}/threads?f={f}").json()["total"]  # noqa: E731
    assert c.post(M + "/act", json={"ids": [t], "act": "star"}).status_code == 404, "đã bỏ gắn sao, lưu trữ, thùng rác (D-258)"
    do("read")
    assert (n("inbox"), n("unread")) == (1, 0)
    box["inbox"][3] = eml("a0@x.vn", "Re: Báo giá", "Còn không", "<r2>", "<r1>")
    sync()
    assert n("inbox") == 1 and n("unread") == 1, "khách viết thêm thì thư lại thành chưa đọc"
    assert do("delete")["n"] == 1 and n("inbox") == 0
    assert db.one("SELECT COUNT(*) n FROM box_msgs WHERE thread_id=?", (t,))["n"] == 0
    was = n("sent")
    a = db.one("SELECT id FROM sender_accounts")["id"]
    assert c.post(M + "/compose", json={"acc": a, "to": "sai", "subject": "x", "text": "y"}).status_code == 400
    r = c.post(M + "/compose", json={"acc": a, "to": "Moi@x.vn", "subject": "Chào", "text": "Nội dung https://a.vn/b"}).json()
    assert r["msg"]["status"] == "sent" and out[0][1]["Subject"] == "Chào" and out[0][1]["In-Reply-To"] is None and n("sent") == was + 1 == 3 and n("inbox") == 0


def test_html_is_safe(mb):
    a, q, t = mailbox._split('<html><body><p onclick="x()">Chào<script>alert(1)</script></p><a href="javascript:x">a</a><div class="gmail_quote">cũ</div></body></html>', "")
    assert "script" not in a and "onclick" not in a and "cũ" in q and t.startswith("Chào")


def test_first_read_is_quiet(mb):
    _, box, _, _ = mb
    db.ex("DELETE FROM box_sync")
    box["inbox"][2] = eml("a0@x.vn", "Re: Báo giá", "Thư cũ", "<r1>", "<mk-a0@x.vn>")
    assert all(t < 0 for t in sync()) and mailbox.badge() == 1


def test_date():
    assert mailbox._when("Thu, 24 Dec 2026 03:00:00 -0000") == mailbox._when("Thu, 24 Dec 2026 10:00:00 +0700")


def test_locked(client, mb):  # noqa: F811
    client.cookies.clear()
    assert client.get(M + "/state").status_code in (401, 403)


def test_old_db(mb):
    schema.ensure()
    assert "msgid" in {r["name"] for r in db.q("PRAGMA table_info(campaign_logs)")}


def test_linked_everywhere(mb):
    """Một khách phản hồi thì đợt gửi, kho email và hộp thư cùng chỉ về đúng một cuộc thư."""
    c, box, _, _ = mb
    box["inbox"][2] = eml("a0@x.vn", "Re: Báo giá", "Cho hỏi hóa đơn", "<r1>", "<mk-a0@x.vn>")
    box["inbox"][3] = eml("a1@x.vn", "Re: Báo giá", "Ok", "<r2>", "<mk-a1@x.vn>")
    sync()
    t = db.one("SELECT * FROM box_threads WHERE peer='a0@x.vn'")
    r = db.one("SELECT id FROM campaigns")["id"]
    k = "/api/admin/marketing"
    assert t["campaign_id"] == r and c.get(k + "/overview").json()["runs"][0]["replied"] == 2
    d = c.get(f"{k}/runs/{r}?status=replied").json()
    assert d["total"] == 2 and {x["mail"] for x in d["rows"]} == {x["id"] for x in db.q("SELECT id FROM box_threads WHERE got>0")} and d["rows"][0]["said"]["last_text"]
    d = c.get(k + "/contacts?tab=reply").json()
    assert d["total"] == d["counts"]["reply"] == 2 and all(x["mail"] for x in d["rows"])
    assert c.get(f"{k}/contacts/{t['contact_id']}/history").json()["mails"][0]["id"] == t["id"]
    d = c.get(f"{M}/threads/{t['id']}").json()
    assert d["run"]["id"] == r and d["contact"]["email"] == "a0@x.vn"
    q = lambda x: c.get(f"{M}/threads?{x}").json()["total"]  # noqa: E731
    assert (q(f"run={r}"), q("run=999"), q("f=wait"), q("q=hoa don"), q("q=HÓA"), q("q=a1@x"), q('q="*')) == (2, 0, 2, 1, 1, 1, 0)
    c.post(f"{M}/threads/{t['id']}/send", json={"text": "Dạ vâng nhéé"})
    assert q("f=wait") == 1 and q("q=vâng nhéé") == 1


def test_act_on_whole_filter(mb):
    c, box, _, _ = mb
    for i in range(3):
        box["inbox"][2 + i] = eml(f"a{i}@x.vn", "Re: Báo giá", "chuyen khoan" if i else "khac", f"<r{i}>", f"<mk-a{i}@x.vn>")
    sync()
    assert c.post(M + "/act", json={"all": True, "f": "inbox", "q": "chuyển khoản", "act": "delete"}).json()["n"] == 2
    assert c.get(M + "/threads").json()["total"] == 1
    assert c.post(M + "/act", json={"act": "read"}).status_code == 400
    assert c.post(M + "/act", json={"all": True, "f": "inbox", "act": "delete"}).json()["n"] == 1
    assert db.one("SELECT COUNT(*) n FROM box_fts")["n"] == db.one("SELECT COUNT(*) n FROM box_msgs")["n"]


def test_quota_shared_with_runs(mb):
    c, box, _, _ = mb
    box["inbox"][2] = eml("a0@x.vn", "Re: Báo giá", "Alo", "<r1>", "<mk-a0@x.vn>")
    t = sync()[0]
    n = db.one("SELECT sent_today n FROM sender_accounts")["n"]
    c.post(f"{M}/threads/{t}/send", json={"text": "Chào"})
    assert db.one("SELECT sent_today n FROM sender_accounts")["n"] == n + 1


def test_lookup_uses_index(mb):
    """Tìm cuộc thư của một khách phải qua chỉ mục, nếu không kho 200.000 email sẽ treo."""
    from app.api import admin_marketing as am

    for q in (f"{am.SEE} WHERE {am.TABS['reply']} ORDER BY {am.ORDER['reply']} LIMIT 80",):
        plan = [r["detail"] for r in db.q("EXPLAIN QUERY PLAN " + q, (0,))]
        assert not any(x == "SCAN b" or x.startswith("SCAN b ") for x in plan), plan
