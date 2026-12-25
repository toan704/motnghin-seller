"""Video hướng dẫn quản trị (D-203): chỉ quản trị xem được, tua được, mục lục khớp tệp."""
import json
import pathlib

from fastapi.testclient import TestClient
from test_core import _user, client  # noqa: F401
from test_partner import _adm, server

HELP = pathlib.Path(__file__).resolve().parents[1] / "app" / "help"
TABS = {"zalo", "marketing", "dash", "biz", "orders", "tx", "users", "sup", "products", "src", "cfg"}


def test_index_matches_files():
    ix = json.loads((HELP / "index.json").read_text("utf-8"))
    assert set(ix) == TABS
    for t, d in ix.items():
        assert (HELP / f"{t}.mp4").stat().st_size > 100_000
        at = [p["s"] for p in d["parts"]]
        assert at[0] == 0 and at == sorted(at)


def test_admin_only_and_seek(client):  # noqa: F811
    v = "/api/admin/help/dash.mp4"
    assert TestClient(server.app).get(v).status_code == 401
    u = _user(client, "t_help")
    assert u.get(v).status_code == 403 and u.get("/api/admin/help").status_code == 403
    a = _adm()
    assert set(a.get("/api/admin/help").json()["tabs"]) == TABS
    r = a.get(v, headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and len(r.content) == 100 and r.headers["content-type"] == "video/mp4"
    assert a.get("/api/admin/help/khong.mp4").status_code == 404
    assert a.get("/api/admin/help/..%2Findex.mp4").status_code == 404
