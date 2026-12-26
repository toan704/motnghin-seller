"""Build chỉ phần CSS và số phiên bản, không cần frontend/mockup.

Dùng khi chỉ sửa pipeline/*.css hoặc JS viết tay trong static/js (catalog, admin...).
build.py gọi file này ở bước cuối, nên app.css chỉ có một nơi sinh ra.
base, extra, support vào @layer old; kit.css (bộ lõi), catalog.css, screens.css (theo màn) đứng trên; làm tròn cỡ chữ,
token chiều cao, bỏ chú thích, rồi đổi ?v= trong index.html.
"""

import hashlib
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "static"
src = (HERE / "build.py").read_text(encoding="utf-8")
exec(src[src.index("def _strip_rm") : src.index("css = _strip_rm(css)")])  # noqa: S102  _strip_rm dùng chung với build.py

p = OUT / "css" / "app.css"
rd = lambda n: _strip_rm((HERE / n).read_text(encoding="utf-8"))  # noqa: E731, F821
# CSS cũ: gộp, bỏ khai báo thừa, chặn chữ đậm hơn 500, rồi gói vào lớp thấp nhất (D-145)
p.write_text("@layer main, imp;\n" + "\n".join(rd(n) for n in ("base.css", "extra.css", "support.css")), encoding="utf-8")
subprocess.run([sys.executable, str(HERE / "dedupe.py")], check=True)
subprocess.run([sys.executable, str(HERE / "tokens_pass.py")], check=True)
t = p.read_text(encoding="utf-8")
t = re.sub(r"font-weight:\s*(500|600|700|800|900|bold)\b", "font-weight:var(--fw-m)", re.sub(r"font-weight:\s*(400|normal)\b", "font-weight:var(--fw)", t))
out, depth, cut = [], 0, 0
for ch in t:  # dấu } thừa trong CSS cũ sẽ đóng sớm lớp old, phải bỏ
    if ch == "}" and depth == 0:
        cut += 1
        continue
    depth += (ch == "{") - (ch == "}")
    out.append(ch)
t = "".join(out) + "}" * depth
if cut or depth:
    print(f"css cu: bo {cut} dau ngoac thua, them {depth} dau thieu")
t = "@layer old{\n" + t + "\n}\n" + rd("kit.css") + "\n" + rd("catalog.css") + "\n" + rd("screens.css") + "\n" + rd("polish.css") + "\n" + rd("biz.css") + "\n" + rd("marketing.css") + "\n" + rd("zalo.css") + "\n" + rd("mailbox.css") + "\n" + rd("api.css") + "\n" + rd("room.css")
t = re.sub(r"font-size:\s*(10(?:\.\d+)?|11(?:\.\d+)?)px", "font-size:12px", t)
t = re.sub(r"(?<![-\w])color:\s*var\(--brand\)", "color:var(--brand-hover)", t)  # chữ cam luôn dùng tông chữ, nền cam dùng --brand
t = re.sub(r"font-size:\s*12\.5px", "font-size:13px", t)
p.write_text(t, encoding="utf-8")
# Kiểu chữ ghi thẳng trong app.js và index.html (sinh từ mockup) cũng theo cùng luật
for f in (OUT / "js" / "app.js", OUT / "index.html"):
    f.write_text(re.sub(r"font-weight:\s*(600|700|800)\b", "font-weight:550", f.read_text(encoding="utf-8")), encoding="utf-8")
ix = OUT / "index.html"
ix.write_text(ix.read_text(encoding="utf-8").replace('placeholder="Tìm đơn, khách, sản phẩm"', 'placeholder="Tìm đơn, khách"').replace(">Tất cả<span data-ic=\"chevR\"", ">Xem tất cả<span data-ic=\"chevR\""), encoding="utf-8")
ix.write_text(re.sub(r'\s*<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>', "", ix.read_text(encoding="utf-8")), encoding="utf-8")  # phông tự lưu ở static/fonts
ix.write_text(re.sub(r'\s*<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>', "", ix.read_text(encoding="utf-8")), encoding="utf-8")  # phông tự lưu ở static/fonts
files = [str(p)] + [str(f) for f in sorted((OUT / "js").rglob("*.js")) if f.name != "app.js"]
subprocess.run(["node", str(HERE / "strip_comments.js"), *files], check=True)

idx = OUT / "index.html"
h = idx.read_text(encoding="utf-8")
ver = hashlib.md5(b"".join(f.read_bytes() for f in sorted(list((OUT / "js").rglob("*.js")) + [p]))).hexdigest()[:8]
h = re.sub(r"(/static/(?:js/[a-z0-9_./-]+\.js|css/app\.css))(?:\?v=\w+)?", lambda m: m.group(1) + "?v=" + ver, h)
idx.write_text(h, encoding="utf-8")
print("css ok", len(p.read_text(encoding="utf-8")), "v=" + ver)
