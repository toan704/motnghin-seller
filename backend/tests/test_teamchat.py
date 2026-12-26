"""Trao đổi trong nhóm: tin, tệp, khoản tiền ghi từ khung chat, thẻ việc và họp theo sổ gốc, thu hồi, chưa đọc."""

import base64

from fastapi.testclient import TestClient
from test_core import client  # noqa: F401

import server
from app.core import database as db
from app.services import share, teamchat

C = "/api/admin/team/chat"
PNG = base64.b64encode(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")).decode()


def test_team_chat(client):  # noqa: F811
    assert client.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    me = db.one("SELECT id FROM users WHERE username='admin'")["id"]
    share._init()
    if not db.one("SELECT 1 FROM share_members WHERE user_id=? AND active=1", (me,)):
        share.member_add(me)
    mid = db.one("SELECT id FROM share_members WHERE user_id=? AND active=1", (me,))["id"]
    teamchat._init()
    for t in ("team_chat", "team_reads"):
        db.ex(f"DELETE FROM {t}")
    u = client.post("/api/admin/users", json={"username": "ban2", "password": "matkhau-dai-2", "role": "admin"}).json()["id"]
    b = TestClient(server.app)
    b.post("/api/auth/login", json={"username": "ban2", "password": "matkhau-dai-2"})
    r = client.post(C, json={"text": "Chào\nnhóm", "files": [{"name": "a.png", "data": PNG}]}).json()["rows"][-1]
    assert r["me"] and r["text"] == "Chào\nnhóm" and r["files"][0]["type"] == "image/png"
    f = client.get(f"{C}/{r['id']}/{r['files'][0]['k']}")
    assert f.status_code == 200 and f.headers["content-type"] == "image/png" and client.get(f"{C}/{r['id']}/khongco").status_code == 404
    assert b.get(C + "/unread").json()["n"] == 1
    d = b.post(C, json={"text": "Ok", "reply": r["id"]}).json()["rows"][-1]
    assert d["quote"]["text"].startswith("Chào") and b.get(C + "/unread").json()["n"] == 0 and client.get(C + "/unread").json()["n"] == 1
    assert client.post(C, json={"text": " "}).status_code == 400
    # khoản chi ghi từ khung chat vào đúng sổ, kèm ảnh minh chứng
    had = client.get("/api/admin/team/book").json()["round"]["spend"]
    assert client.post(C + "/money", json={"kind": "out", "amount": 5000, "note": ""}).status_code == 400
    assert client.post(C + "/money", json={"kind": "out", "amount": 5000, "note": "x", "files": [{"name": "a.txt", "data": "YQ=="}]}).status_code == 400
    m = client.post(C + "/money", json={"kind": "out", "amount": 5000, "note": "Mua mực", "files": [{"name": "a.png", "data": PNG}]}).json()["rows"][-1]
    assert m["kind"] == "book" and m["ref"]["amount"] == 5000 and len(m["ref"]["pics"]) == 1
    assert client.get("/api/admin/team/book").json()["round"]["spend"] == had + 5000
    # ghi ở trang sổ hay giao việc cũng hiện trong khung chat; việc dài giữ xuống dòng
    client.post("/api/admin/team/book", json={"kind": "in", "who": mid, "amount": 7000, "note": ""})
    client.post("/api/admin/team/tasks", json={"title": "Việc A\n- ý 1\n- ý 2", "who": [mid], "due": ""})
    L = client.get(C).json()["rows"]
    assert [x["kind"] for x in L[-2:]] == ["book", "task"] and L[-1]["ref"]["title"].count("\n") == 2
    # thu hồi: chỉ tin của mình, khoản tiền thì mất luôn trong sổ
    assert b.delete(f"{C}/{m['id']}").status_code == 400 and client.delete(f"{C}/{m['id']}").status_code == 200
    assert client.get("/api/admin/team/book").json()["round"]["spend"] == had
    assert client.get(C + "/brief").json()["me"] == mid
    for t in ("team_chat", "team_reads", "team_tasks", "team_book"):
        db.ex(f"DELETE FROM {t}")
    db.ex("DELETE FROM sessions WHERE user_id=?", (u,))
    db.ex("DELETE FROM users WHERE id=?", (u,))
