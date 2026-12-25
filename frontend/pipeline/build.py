import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
M = pathlib.Path(os.environ.get("MOCKUP") or ROOT / "mockup" / "index.html").read_text(encoding="utf-8")
OUT = ROOT / "static"
lines = M.split("\n")
css = "\n".join(lines[10:874])
html = "\n".join(lines[877:1277])
js = "\n".join(lines[1278:2166])


def rep(s, a, b, count=1, must=True):
    if a not in s:
        if must:
            raise SystemExit("MISSING: " + a[:90])
        return s
    return s.replace(a, b) if count == 0 else s.replace(a, b, count)




def _strip_rm(t, key="prefers-reduced-motion"):
    out, i = [], 0
    while True:
        j = t.find("@media (" + key, i)
        if j < 0:
            out.append(t[i:])
            break
        out.append(t[i:j])
        k = t.index("{", j)
        d = 1
        k += 1
        while d:
            d += (t[k] == "{") - (t[k] == "}")
            k += 1
        i = k
    return "".join(out)


css = _strip_rm(css)
# Cascade layers thay cho !important: base < extra < support < imp (imp giữ các khai báo từng là !important, cùng thứ tự).
css = "@layer main, imp;\n" + "\n".join(
    _strip_rm(open(HERE / n, encoding="utf-8").read()) for n in ("base.css", "extra.css", "support.css", "catalog.css")
)
(OUT / "css" / "app.css").write_text(css, encoding="utf-8")

h = html
h = rep(
    h,
    '<div class="brand-mark mark" data-ic="bag" data-s="16"></div>',
    '<div class="brand-mark"><img src="/static/logo.png?v=48" alt=""></div>',
)
h = rep(
    h,
    '<span class="brand-name" id="brandName">Reseller</span>',
    '<span class="brand-name" id="brandName">motnghin</span>',
)
h = rep(
    h,
    '<span class="dot live"></span><span class="tnum" id="hdrSupTxt">',
    '<span data-ic="activity"></span><span class="tnum" id="hdrSupTxt">',
)
h = re.sub(r'\s*<div class="c-dd pill tip-bottom" id="langSelect"[^\n]*</div>', "", h)
h = rep(
    h,
    '<button class="ctrl-btn tip-bottom" id="btnHist"',
    '<button class="ctrl-btn btn-signin" id="btnLogin" style="display:none" onclick="openAuth(\'login\')"><span data-ic="login"></span><span class="lbl">Đăng nhập</span></button>\n      <button class="ctrl-btn tip-bottom" id="btnHist"',
)
h = rep(h, '<span class="st-txt st-ok" style="font-size:11.5px"><i></i>Trực tiếp</span>\n              ', "")
h = rep(h, '<h2><span class="pulse-dot"></span>Đơn gần đây</h2>', "<h2>Đơn gần đây</h2>")
h = rep(
    h,
    '<span class="st-txt st-ok" style="font-size:11.5px" id="syncChip"><i></i><span id="syncTxt">Đồng bộ 20:49</span></span>',
    '<span class="st-txt st-ok" style="font-size:11.5px" id="syncChip"><span id="syncTxt"></span></span>',
)
h = rep(
    h,
    '<span class="dot warn"></span><span id="sbTxt">Chưa lưu</span>',
    '<span data-ic="edit" data-s="13"></span><span id="sbTxt">Chưa lưu</span>',
)
h = rep(
    h,
    '<button class="btn btn-ghost btn-sm" onclick="cfgReset()"><span data-ic="undo" data-s="13"></span>Hủy</button>',
    '<button class="btn btn-ghost btn-sm btn-cancel" onclick="cfgReset()">Hủy</button>',
    must=False,
)
h = re.sub(r"<!-- Modal: Pay -->.*?(?=<!-- Modal: Topup -->)", "", h, flags=re.S)
h = rep(
    h,
    '<th class="num">Lãi</th><th>Thanh toán</th><th>Trạng thái</th><th></th>',
    '<th class="num">Lãi</th><th>Kênh</th><th>Trạng thái</th><th></th>',
)
h = rep(
    h,
    '<th class="num">Tổng</th><th>Thanh toán</th><th>Trạng thái</th><th></th>',
    '<th class="num">Tổng</th><th>Kênh</th><th>Trạng thái</th><th></th>',
)
h = rep(
    h,
    '<button class="adm-tab" onclick="histTab(\'topups\',this)"><span data-ic="wallet"></span>Nạp tiền</button>',
    '<button class="adm-tab" onclick="histTab(\'topups\',this)"><span data-ic="wallet"></span>Nạp tiền</button>\n            <button class="adm-tab" onclick="histTab(\'api\',this)"><span data-ic="key"></span>Đại lý</button>',
)
h = rep(
    h,
    '<div class="card" id="histTopups"',
    '<div class="card" id="histApi" style="flex:1;display:none"><div class="card-hdr"><h2>Đại lý</h2><div class="adm-tools" id="apiTools"></div></div><div class="card-body" id="apiBody"></div></div>\n        <div class="card" id="histTopups"',
)
extra_modals = open(HERE / "modals.html", encoding="utf-8").read()
h = rep(h, '<div class="toast" id="toast"></div>', extra_modals + '\n<div class="toast" id="toast"></div>')
h = rep(
    h,
    '<button class="ctrl-btn ctrl-icon tip-bottom" data-tip="Đăng xuất" aria-label="Đăng xuất" onclick="toast(\'Đã đăng xuất\')">',
    '<button class="ctrl-btn ctrl-icon tip-bottom" id="btnLogout" data-tip="Đăng xuất" aria-label="Đăng xuất" onclick="doLogout()">',
)
h = rep(
    h,
    '<button class="btn btn-ghost btn-sm" style="margin-left:auto;height:24px;font-size:11.5px" onclick="tpPaid()"><span data-ic="bolt" data-s="12"></span>Mô phỏng</button>',
    '<button class="btn btn-ghost btn-sm" id="tpSim" style="margin-left:auto;height:24px;font-size:11.5px;display:none" onclick="tpSimulate()"><span data-ic="bolt" data-s="12"></span>Giả lập</button>',
)
h = rep(
    h,
    '<span>Chờ thanh toán</span><button class="btn btn-ghost btn-sm" style="margin-left:auto;height:24px;font-size:11.5px" onclick="simulatePaid()"',
    '<span>Chờ thanh toán</span><button class="btn btn-ghost btn-sm" style="display:none" onclick="void 0"',
    must=False,
)
import re as _re

WAIT = '<div class="tp-wait" id="tpWait"><div class="spinner"></div><span>Đang chờ thanh toán</span></div>'
h = _re.sub(
    r'<div style="display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:8px;background:var\(--brand-soft\)[^\n]*id="tpSim"[^\n]*</div>',
    lambda m: WAIT,
    h,
)
h = h.replace(
    '<div class="card-hdr"><h2>Nạp tiền</h2><span class="tnum muted" style="font-size:12px" id="tCnt"></span></div>',
    '<div class="card-hdr"><h2>Nạp tiền</h2><div class="tf-slot" id="hTFslot"></div></div>',
)
h = h.replace("Tìm sản phẩm, SKU", "Tìm tên, mã sản phẩm")
h = h.replace(" · ", ", ")
head = """<!DOCTYPE html>
<html lang="vi" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="theme-color" content="#E2725B">
<title>motnghin</title>
<link rel="icon" href="/static/favicon.ico?v=48" sizes="any"><link rel="icon" href="/static/favicon-32.png?v=48" sizes="32x32" type="image/png"><link rel="apple-touch-icon" href="/static/apple-touch-icon.png?v=48">
<link rel="manifest" href="/manifest.json">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>try{var t=localStorage.getItem("rs_theme");if(t)document.documentElement.setAttribute("data-theme",t);else if(matchMedia("(prefers-color-scheme:dark)").matches)document.documentElement.setAttribute("data-theme","dark");var g=localStorage.getItem("rs_glass");if(g!==null){var r=document.documentElement;r.classList.add("glass");r.style.setProperty("--gl-a",Math.round(54+g*.4)+"%");r.style.setProperty("--gl-b",Math.round(12+g*.16)+"px")}}catch(e){}</script>
<script>try{var _s=JSON.parse(localStorage.getItem('rs_splash')||'{}'),_h=document.documentElement;_h.dataset.splash=(_s.on===false||_s.boot===false)?'off':(_s.effect||'pop')}catch(e){document.documentElement.dataset.splash='pop'}</script>
<link rel="stylesheet" href="/static/css/app.css">
</head>
<body class="booting">
"""
tail = """
<script src="/static/js/app.js"></script>
<script src="/static/js/core/icons.js"></script>
<script src="/static/js/core/iconmap.js"></script>
<script src="/static/js/core/kit.js"></script>
<script src="/static/js/core/tsort.js"></script>
<script src="/static/js/core/vv.js"></script>
<script src="/static/js/core/glass.js"></script>
<script src="/static/js/core/cells.js"></script>
<script src="/static/js/core/bridge.js"></script>
<script src="/static/js/shop/shop.js"></script>
<script src="/static/js/admin/admin.js"></script>
<script src="/static/js/admin/stock.js"></script>
<script src="/static/js/admin/drill.js"></script>
<script src="/static/js/admin/settings.js"></script>
<script src="/static/js/shell/ui.js"></script>
<script src="/static/js/shell/iconcrop.js"></script>
<script src="/static/js/shell/automore.js"></script>
<script src="/static/js/shell/rail.js"></script>
<script src="/static/js/shell/pages.js"></script>\n<script src="/static/js/core/i18n.js"></script>
<script src="/static/js/shell/ux.js"></script>
<script src="/static/js/shell/splash.js"></script>
<script src="/static/js/shell/slide.js"></script>
<script src="/static/js/core/layers.js"></script>
<script src="/static/js/core/segdd.js"></script>
<script src="/static/js/core/kitx.js"></script>
<script src="/static/js/core/devreload.js"></script>
<script src="/static/js/shop/info.js"></script>
<script src="/static/js/shop/platform.js"></script>
<script src="/static/js/shop/guest.js"></script>
<script src="/static/js/support/templates.js"></script>
<script src="/static/js/support/stickers.js"></script>
<script src="/static/js/admin/stkcfg.js"></script>
<script src="/static/js/support/warranty.js"></script>
<script src="/static/js/shell/notifs.js"></script>
<script src="/static/js/shop/cash.js"></script>
<script src="/static/js/admin/team.js"></script>
<script src="/static/js/admin/fund.js"></script>
<script src="/static/js/admin/srcspec.js"></script>
<script src="/static/js/admin/share.js"></script>
<script src="/static/js/admin/biz.js"></script>
<script src="/static/js/admin/catalog/format.js"></script>\n<script src="/static/js/admin/catalog/store.js"></script>\n<script src="/static/js/admin/catalog/ui.js"></script>\n<script src="/static/js/admin/catalog/history.js"></script>\n<script src="/static/js/admin/catalog/products.js"></script>\n<script src="/static/js/admin/catalog/crop.js"></script>\n<script src="/static/js/admin/catalog/editor.js"></script>\n<script src="/static/js/admin/catalog/editor_pick.js"></script>\n<script src="/static/js/admin/catalog/guard.js"></script>\n<script src="/static/js/admin/catalog/rules.js"></script>\n<script src="/static/js/admin/mailtpl.js"></script>\n<script src="/static/js/admin/audit.js"></script>\n<script src="/static/js/admin/catalog/sources.js"></script>\n<script src="/static/js/admin/catalog/main.js"></script>
<script src="/static/js/admin/live.js"></script>
<script src="/static/js/admin/help.js"></script>
<script src="/static/js/admin/cfglay.js"></script>
<script src="/static/js/shop/wallet.js"></script>\n<script src="/static/js/shell/sfx.js"></script>\n<script src="/static/js/shop/okpop.js"></script>
<script src="/static/js/shell/boot.js"></script>
</body>
</html>
"""

SHOP_HTML = """<section class="view active" id="view-shop">
      <div class="shop2">
        <aside class="cat-rail" id="catRail"></aside>
        <div class="shop-main">
          <div class="shop-bar">
            <label class="shop-search"><span data-ic="search" data-s="16"></span><input id="shopQ" type="text" placeholder="Tìm sản phẩm" oninput="renderShop()" autocomplete="off"></label>
            <div class="c-dd" id="shopSort"></div>
          </div>
          <div class="shop-title"><h1 id="shopTitle">Tất cả</h1><span class="tnum muted" id="shopCnt"></span></div>
          <div class="plist" id="shopGrid"></div>
        </div>
      </div>
    </section>"""
h, n = re.subn(
    r'<section class="view active" id="view-shop">.*?</section>', lambda m: SHOP_HTML, h, count=1, flags=re.S
)
assert n == 1

for a, b in [
    ('<main class="main">', '<main class="main"><nav class="rail" id="rail" aria-label="Điều hướng"></nav>'),
    ('<div class="c-dd" id="oPay"></div>', ""),
    ('<th class="num">Lãi</th><th>Kênh</th>', '<th class="num">Lãi</th>'),
    ('<th class="num">Tổng</th><th>Kênh</th>', '<th class="num">Tổng</th>'),
    ('<button class="adm-tab" onclick="histTab(\'api\',this)"><span data-ic="key"></span>Đại lý</button>', ""),
    ('<div class="c-dd" id="uGrp"></div>', ""),
    ('<th>SĐT</th><th>Nhóm</th><th class="num">Đơn</th><th class="num">Số dư</th><th>Trạng thái</th>', '<th class="num">Số dư</th><th class="num">Đơn</th><th class="num">Đã mua</th><th>Hạng</th><th>Đăng nhập gần nhất</th><th>Trạng thái</th>'),
    ('<div class="fg"><label>Nhóm</label><div class="c-dd full left" id="uGrpDd"></div></div>', ""),
]:
    assert a in h, a[:50]
    h = h.replace(a, b)
h, n = re.subn(r'\s*<div class="card" id="histApi".*?</div></div>\n', "\n", h, count=1, flags=re.S)
assert n == 1
h = re.sub(
    r'\s*<!-- Warranty -->\s*<div class="adm-sub" id="adm-warranty">.*?(?=\s*<!-- [A-Za-z])',
    "\n",
    h,
    count=1,
    flags=re.S,
)
h = h.replace(
    '<span data-ic="server"></span><span id="hdrSupBalVal">', '<span data-ic="wallet"></span><span id="hdrSupBalVal">'
)
h = re.sub(r'\s*<button class="icon-btn tip-bottom" onclick="refreshBank\(\)"[^\n]*</button>', "", h)
h = h.replace('<div class="c-dd" id="xGate"></div>', "").replace("<th>Cổng</th>", "")
import re as _re
import time as _t

_doc = head + h + tail
_v = _t.strftime("%Y%m%d%H%M%S")
_doc = _re.sub(r'(/static/(?:css|js)/[A-Za-z0-9_./-]+\.(?:css|js))"', lambda m: m.group(1) + "?v=" + _v + '"', _doc)
(OUT / "index.html").write_text(_doc, encoding="utf-8")

j = js
j = rep(
    j,
    "const NOW = new Date(2026, 11, 6, 20, 50, 0).getTime(), DAY = 864e5, HOUR = 36e5, MIN = 6e4;\nconst T0 = Date.now(); const nowT = () => NOW + (Date.now() - T0);",
    "let NOW = Date.now(); const DAY = 864e5, HOUR = 36e5, MIN = 6e4;\nconst nowT = () => Date.now();",
)
a = j.index("const CATS = [")
b = j.index("/* Cấu hình */")
j = (
    j[:a]
    + """let CATS = [];
const catHue = c => { let h = 0; for (const ch of String(c || '')) h = (h * 31 + ch.charCodeAt(0)) % 360; return h; };
let PRODUCTS = [];
const GROUPS = [{ value: 'retail', label: 'Khách lẻ' }, { value: 'agent', label: 'Đại lý' }];
const grpName = v => GROUPS.find(g => g.value === v)?.label || v;
let USERS = [];
"""
    + j[b:]
)
a = j.index("const CFG = {")
b = j.index("const SUP = ")
j = (
    j[:a]
    + "let CFG = { shop: {}, pricing: { cats: {} }, sup: {}, bank: {}, wallet: { tiers: [] }, tg: { ev: {} } };\n"
    + j[b:]
)
j = rep(
    j,
    "const SUP = { balance: 12480000, latency: 182, lastSync: NOW - 41000, ok: true };",
    "const SUP = { balance: 0, latency: 0, lastSync: 0, ok: true, list: [] };",
)
a = j.index("const ORD = [];")
b = j.index("function pad3(n)")
j = j[:a] + "let ORD = [];\n" + j[b:]
a = j.index("/* Giao dịch ngân hàng */")
b = j.index("/* ===== QR giả lập")
j = j[:a] + "let TX = [], WARR = [], MYTOP = [];\n\n" + j[b:]
j = rep(j, "me: USERS[0]", "me: null")
j = rep(
    j,
    "let cal = { y: 2026, m: 11, a: null, b: null };",
    "let cal = { y: new Date().getFullYear(), m: new Date().getMonth(), a: null, b: null };",
)
j = rep(
    j,
    "from: new Date(2026, 11, 1).getTime()",
    "from: new Date(new Date(NOW).getFullYear(), new Date(NOW).getMonth(), 1).getTime()",
)
a = j.index("/* Realtime mô phỏng")
j = j[:a]

j = j.replace(", ['warranty', 'Bảo hành', 'life']", "")
j = j.replace("warranty: renderWarranty, ", "")
j = re.sub(r"warranty: WARR\.filter\([^)]*\)\)\.length, ", "", j) if False else j
j = re.sub(r"warranty: WARR\.filter\(w => w\.st === 'new'\)\.length, ", "", j)
j = re.sub(r",\s*wn && \['info', 'life', 'Bảo hành mới', 'Chờ nhận', wn, \"go\('admin','warranty'\)\"\]", "", j)
j = j.replace("{ i: 'life', l: 'Tạo bảo hành', f: () => newWarranty(id) }, ", "")
j = re.sub(
    r"<button class=\"btn btn-ghost btn-sm\" onclick=\"newWarranty\('\$\{o\.id\}'\)\">\$\{ic\('life', 13\)\}Bảo hành</button>",
    "",
    j,
)
j = re.sub(
    r"<button class=\"btn btn-ghost btn-sm\" onclick=\"toast\('Đã gửi yêu cầu bảo hành'\)\">\$\{ic\('life', 13\)\}Báo lỗi</button>",
    "",
    j,
)
j = j.replace("['warranty', 'Bảo hành mới', 'life'], ", "")
j = re.sub(r"\n[^\n]*ddInit\('wSt'[^\n]*", "", j)
j = j.replace(", warranty: '#wQ'", "")
a = j.find("/* ===== Warranty ===== */")
if a >= 0:
    b = j.find("function newWarranty")
    b = j.find("\n", b) + 1
    j = j[:a] + j[b:]
j = j.replace('<span class="pg"><span class="c-dd up"', '<span class="pgr"><span class="c-dd up"')
j = (
    j.replace("k('server', 'Ví NCC'", "k('wallet', 'Ví NCC'")
    .replace("['err', 'server', 'Ví NCC thấp'", "['err', 'wallet', 'Ví NCC thấp'")
    .replace("'server'", "'truck'")
)
j = j.replace("setTimeout(() => $('#drawer .dw-hdr .icon-btn')?.focus(), 50);", "$('#drawer').className = 'drawer';")
j = j.replace("$('#drpWrap').style.display = RANGE_TABS.includes(s) ? '' : 'none';", "placeDrp(s);")
j = re.sub(r"\n[^\n]*ddInit\('xGate'[^\n]*", "", j)
j = j.replace("{ _g: ddVal('xGate'), _m: ddVal('xMatch') }", "{ _m: ddVal('xMatch') }")
j = j.replace(" · ", ", ")
j = j.replace('<span class="muted">· ${o.via', '<span class="muted">${o.via')
j = re.sub(r"(?m)^(const|let) ", "var ", j)
(OUT / "js").mkdir(parents=True, exist_ok=True)

import re as _re2

j = _re2.sub(
    r"""<button class="icon-btn" onclick="(closeModal\('[A-Za-z]+'\)|closeDrawer\(\))" aria-label="Đóng">\$\{ic\('x', 16\)\}</button>""",
    lambda m: '${kit.close("%s")}' % m.group(1),
    j,
)
j = j.replace(
    """<button class="icon-btn" onclick="DR.wallet.tiers.splice(${i},1);renderCfg();cfgChanged()" aria-label="Xóa bậc">${ic('trash', 14)}</button>""",
    """${kit.del(`DR.wallet.tiers.splice(${i},1);renderCfg();cfgChanged()`, 'Xóa bậc')}""",
)
j = j.replace(
    "b.style.background = danger ? 'var(--red)' : '';",
    "b.style.background = ''; b.classList.toggle('is-danger', !!danger);",
)
j = j.replace("/* VietQR */", "/* QR */").replace("VietQR", "Chuyển khoản")
(OUT / "js" / "app.js").write_text(j, encoding="utf-8")
print("ok", len(css), len(h), len(j))

import subprocess

subprocess.run([sys.executable, __file__.replace("build.py", "dedupe.py")], check=True)

import glob as _g
import re as _re3


def _snap(t):
    t = _re3.sub(r"font-size:\s*(10(?:\.\d+)?|11(?:\.\d+)?)px", "font-size:12px", t)
    return _re3.sub(r"font-size:\s*12\.5px", "font-size:13px", t)


for _f in [str(OUT / "css" / "app.css")] + _g.glob(str(OUT / "js" / "**" / "*.js"), recursive=True):
    if _f.endswith("i18n.js"):
        continue
    _t = open(_f, encoding="utf-8").read()
    _n = _snap(_t)
    if _n != _t:
        open(_f, "w", encoding="utf-8").write(_n)

subprocess.run([sys.executable, __file__.replace("build.py", "tokens_pass.py")], check=True)
subprocess.run(["node", __file__.replace("build.py", "deadjs.js")], check=True)
subprocess.run(["node", __file__.replace("build.py", "strip_comments.js")], check=True)

import hashlib as _hl
import re as _rv

_idx = OUT / "index.html"
_h = _idx.read_text(encoding="utf-8")
_ver = _hl.md5(
    b"".join(p.read_bytes() for p in sorted(list((OUT / "js").rglob("*.js")) + [OUT / "css" / "app.css"]))
    .hex()
    .encode()
    if False
    else b"".join(p.read_bytes() for p in sorted(list((OUT / "js").rglob("*.js")) + [OUT / "css" / "app.css"]))
).hexdigest()[:8]
_h = _rv.sub(r"(/static/(?:js/[a-z0-9_./-]+\.js|css/app\.css))(?:\?v=\w+)?", lambda m: m.group(1) + "?v=" + _ver, _h)
# Sản phẩm do catalog/*.js tự dựng: bỏ khối tĩnh của mockup, chỉ giữ chỗ gắn
_k = '<div class="adm-sub" id="adm-products">'
_i = _h.find(_k)
if _i >= 0:
    _d, _j = 1, _i + len(_k)
    while _d:
        _a, _b = _h.find("<div", _j), _h.find("</div>", _j)
        if _a != -1 and _a < _b:
            _d += 1
            _j = _a + 4
        else:
            _d -= 1
            _j = _b + 6
    _h = _h[:_i] + _k + "</div>" + _h[_j:]
_idx.write_text(_h, encoding="utf-8")

# app.css và số phiên bản: một nơi sinh duy nhất
subprocess.run(["python3" if __import__("os").name != "nt" else "python", str(HERE / "build_css.py")], check=True)
