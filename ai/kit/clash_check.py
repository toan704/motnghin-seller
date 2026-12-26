"""Lớp CSS trùng tên giữa các phần (D-295). Mỗi tệp CSS của một phần (họp, hộp thư, marketing...) đặt luật trần cho lớp nào thì lớp đó không được dùng ở phần khác.
Từng gây lỗi: `.rc` của hàng đang họp đè lên phiếu gửi yêu cầu hỗ trợ, popup còn 48px. Chạy: python3 ai/kit/clash_check.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, J = ROOT / "frontend/pipeline", ROOT / "frontend/static/js"
OWN = {  # tệp css: các tệp js được phép dùng lớp của nó
    "room.css": "admin/room admin/roomrtc admin/roomvc admin/roomau admin/team admin/teamchat admin/tasks admin/bugs admin/book shell/rail core/cells core/dictate",
    "mailbox.css": "admin/mailbox admin/marketing admin/marketing_contacts admin/marketing_senders admin/marketing_templates",
    "marketing.css": "admin/mailbox admin/marketing admin/marketing_contacts admin/marketing_senders admin/marketing_templates admin/letter admin/mailtpl admin/zalo admin/kho admin/admin index",  # .mk-st, .mk-h, .mk-mb, .mk-ol, .mk-cf, .ps-w dùng chung có chủ ý
    "zalo.css": "support/warranty admin/zalo admin/teamchat admin/mailbox admin/marketing",
}
used = {}
for f in [*J.rglob("*.js"), ROOT / "frontend/static/index.html"]:
    n = str(f.relative_to(J))[:-3].replace("\\", "/") if f.suffix == ".js" else "index"
    if n.startswith("lang/"):
        continue
    t = f.read_text(encoding="utf-8")
    for m in re.finditer(r"class(?:Name)?\s*=\s*\\?[\"'`]([^\"'`]*(?:\$\{[^}]*\}[^\"'`]*)*)", t):
        for c in re.findall(r"(?<![\w$.-])[a-z][\w-]*(?![\w-]*[(.])", re.sub(r"\$\{.*?\}", " ", m.group(1))):
            used.setdefault(c, set()).add(n)
bad = []
for css, own in OWN.items():
    if not (P / css).exists():
        continue
    own = set(own.split())
    t = re.sub(r"/\*.*?\*/", "", (P / css).read_text(encoding="utf-8"), flags=re.S)
    bare = set()
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", t):
        if not re.search(r"(^|;)\s*(display|height|width|position|padding|margin|grid|flex|background|border|opacity|transform|overflow|font|color)", body):
            continue
        for s in re.split(r",(?![^(]*\))", sel):
            m = re.match(r"\s*\.([a-z][\w-]*)(?::[\w-]+(?:\([^)]*\))?)*\s*$", s)
            if m:
                bare.add(m.group(1))
    for c in sorted(bare):
        o = used.get(c, set()) - own
        if o:
            bad.append((css, c, sorted(o)))
for b in bad:
    print("LOI", *b)
print(f"clash_check: {len(bad)} lớp trùng")
sys.exit(bool(bad))
