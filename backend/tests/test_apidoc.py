"""Trang Tài liệu API (D-205): lệnh trong Swagger phải khớp đúng đường API thật, không lộ danh sách đường quản trị."""
import re

from test_core import client  # noqa: F401

from app.core import config


def test_spec_matches_routes():
    js = (config.STATIC_DIR / "js/shop/apidoc.js").read_text("utf-8")
    body = js[js.index("      paths: {"):js.index("      components: {")]
    doc, path = set(), ""
    for m in re.finditer(r"'/api/v1(/[a-z/{}]+)': \{|\b(get|post): op\(", body):
        if m.group(1):
            path = m.group(1)
        else:
            doc.add((m.group(2).upper(), path))
    src = (config.STATIC_DIR.parents[1] / "backend/app/api/partner.py").read_text("utf-8")
    real = {(a.upper(), re.sub(r"\{pid\}", "{id}", b)) for a, b in re.findall(r'@router\.(get|post)\("/api/v1([^"]+)"', src)}
    assert doc == real and len(real) == 9


def test_no_public_route_list(client):  # noqa: F811
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/static/vendor/swagger/swagger-ui.css").status_code == 200
