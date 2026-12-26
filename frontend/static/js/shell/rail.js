'use strict';
var RAIL_OPEN = false;
var BURGER = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>';
function railSync() {
  const r = $('#rail'); if (r) r.classList.toggle('open', RAIL_OPEN); document.body.classList.toggle('rail-open', RAIL_OPEN);
  const b = $('.rl-burger'); if (b) { b.innerHTML = RAIL_OPEN ? ic('x', 20) : BURGER; b.setAttribute('aria-expanded', RAIL_OPEN ? 'true' : 'false'); }
}
var railGoT = 0;
function railPick(b, tab, adm) {
  const nav = b.closest('.rl-nav'), mob = innerWidth <= 900; if (nav) { nav.querySelectorAll('.rl.on').forEach(x => x.classList.remove('on')); b.classList.add('on'); if (!mob && window.kitSide) kitSide(nav, b); }
  clearTimeout(railGoT); railGoT = setTimeout(() => { if (mob) railToggle(false); go(tab, adm); }, mob ? 190 : 34);
}
var RAIL_ADM = null;
function railToggle(on) { const was = RAIL_OPEN; RAIL_OPEN = on == null ? !RAIL_OPEN : on; if (RAIL_ADM !== null && !(was && RAIL_OPEN)) { RAIL_ADM = null; renderRail(); } railSync(); }
function railList(v) { RAIL_ADM = v; renderRail(); const p = $('.rl-panel'); if (p) p.scrollTop = 0; }
function railHome() { if (RAIL_OPEN && innerWidth <= 900) { if (ME && isAdmin() && (RAIL_ADM === null ? S.tab === 'admin' : RAIL_ADM)) { railList(false); return; } } railToggle(false); go('shop'); }
document.addEventListener('click', e => { const r = $('#rail'); if (RAIL_OPEN && r && !e.composedPath().includes(r)) railToggle(false); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && RAIL_OPEN) railToggle(false); });
addEventListener('resize', () => { if (RAIL_OPEN && innerWidth > 900) railToggle(false); });
function railHist(k) { const b = [...document.querySelectorAll('#histSeg button')].find(x => (x.getAttribute('onclick') || '').includes("'" + k + "'")); histTab(k, b); renderRail(); }
function renderRail() {
  const r = $('#rail'); if (!r) return;
  const adm = S.tab === 'admin';
  document.body.classList.toggle('m-admin', adm); document.body.classList.toggle('m-shop', !adm);
  const t = (typeof OV !== 'undefined' && OV) ? OV.todo || {} : {};
  const badge = { orders: (t.failed || 0) + (t.processing || 0), products: t.sup_err || 0, tx: t.bank || 0, sup: window.supNav ? supNav() : 0, zalo: window.zaloNav ? zaloNav() : 0, marketing: window.mailNav ? mailNav() : 0, team: window.chatNav ? chatNav() : 0 };
  const go_ = a => a.replace(/^go\(/, 'railPick(this,');
  const it = (on, ico, lbl, act, n, cls) => `<button class="rl ${on ? 'on' : ''} ${cls || ''}" onclick="${go_(act)}" aria-label="${lbl}">${ic(ico, 16)}<span class="rl-t">${lbl}</span>${act.includes("'team'") && window.roomLive && roomLive() ? kit.wave : ''}${n ? `<i class="rl-n tnum">${n}</i>` : ''}</button>`;
  const nm = ($('#brandName') || {}).textContent || 'motnghin';
  const isA = typeof isAdmin === 'function' && isAdmin();
  const bal = ME ? (S.me ? S.me.bal : ME.balance) || 0 : 0;
  const dock = window.roomDock ? roomDock() : '', mob = innerWidth <= 900, lst = mob && RAIL_ADM !== null ? RAIL_ADM : adm; document.body.classList.toggle('on-air', !!dock);
  let h = `<div class="rl-top"><div class="rl-brand" onclick="railHome()" role="link" tabindex="0"><img src="/static/logo.png?v=48" alt=""><span>${esc(nm)}</span></div>`;
  if (ME) h += `<button class="rl-topbal" onclick="railToggle(false);go('topup')" aria-label="Nạp tiền">${ic('wallet', 15)}<b class="tnum">${fmt(bal)}</b><i>${ic('plus', 12)}</i></button>`;
  const tt = ME ? '' : `<div class="rl-tools rl-tools-top"><button class="rl-tool" onclick="toggleTheme();tbarRender();renderRail()" aria-label="Sáng, tối">${ic(document.documentElement.getAttribute('data-theme') === 'dark' ? 'sun' : 'moon', 16)}</button><div class="lang-w"></div></div>`;
  h += `${tt}${ME && window.nfBell ? nfBell('rl-mbell') : ''}<button class="rl-burger" onclick="railToggle()" aria-label="Menu" aria-expanded="${RAIL_OPEN}">${RAIL_OPEN ? ic('x', 20) : BURGER}</button></div>${mob ? dock : ''}<div class="rl-panel">`;
  h += '<nav class="rl-nav">';
  if (lst) {
    const G = [['', ['team', 'dash', 'biz']], ['Bán hàng', ['orders', 'tx', 'users', 'marketing', 'sup', 'zalo']], ['Kho hàng', ['products']], ['Hệ thống', ['cfg']]], one = k => { const x = ADM.find(a => a[0] === k); return x ? it(S.adm === k, x[2], x[1], `go('admin','${k}')`, badge[k]) : ''; }, in_ = G.flatMap(g => g[1]);
    h += G.map(([t, l], i) => (t ? `<div class="rl-g">${t}</div>` : '') + l.map(one).join('') + (i === 2 ? ADM.filter(a => !in_.includes(a[0])).map(a => one(a[0])).join('') : '')).join('');
  } else {
    h += it(S.tab === 'shop', 'bag', 'Cửa hàng', "go('shop')");
    if (ME) h += it(S.tab === 'history', 'file', 'Lịch sử', "go('history')");
    if (ME && !isA) h += it(S.tab === 'support', 'headset', 'Hỗ trợ', "go('support')", window.supNav ? supNav() : 0);
    if (ME && !isA && ME.zalo) h += it(S.tab === 'zalo', 'message-circle', 'Zalo', "go('zalo')", window.zaloNav ? zaloNav() : 0);
    if (ME) h += it(S.tab === 'topup', 'credit-card', 'Nạp tiền', "go('topup')");
    if (ME && PUB && PUB.api) h += it(S.tab === 'api', 'code', 'Tài liệu API', "go('api')");
    if (isA) h += mob ? `<button class="rl rl-mob rl-adm" onclick="event.stopPropagation();railList(true)" aria-label="Quản trị">${ic('shield', 16)}<span class="rl-t">Quản trị</span>${ic('chevron-right', 16)}</button>` : it(false, 'shield', 'Quản trị', "go('admin',S.adm||'dash')", 0, 'rl-mob rl-adm');
  }
  h += '</nav><div class="rl-foot">';
  if (!lst) {
    if (ME) h += `<div class="rl-bal" onclick="go('topup')" role="button" tabindex="0"><span class="rl-bl">Số dư ví</span><b class="tnum">${fmt(bal)}</b></div>`;
    else h += `<button class="btn btn-primary btn-sm rl-login" onclick="railToggle(false);openAuth('login')">${ic('login', 14)}Đăng nhập</button>`;
  }
  if (!mob) h += dock;
  if (ME && adm) h += `<div class="rl-atools"><button class="tb-ic" onclick="toggleTheme();tbarRender();renderRail()" aria-label="Sáng, tối" data-tip="Sáng, tối">${ic(document.documentElement.getAttribute('data-theme') === 'dark' ? 'sun' : 'moon', 16)}</button>${window.supBell ? supBell('tb-ic') : ''}<div class="lang-w"></div></div>`;
  if (ME) h += `<div class="rl-user ${S.tab === 'account' ? 'on' : ''}"><button class="rl-uin" onclick="railToggle(false);go('account')" data-tip="Tài khoản">${ic('user', 15)}<span>Tài khoản</span></button><button class="rl-out" onclick="doLogout()" aria-label="Đăng xuất" data-tip="Đăng xuất">${ic('logout', 15)}</button></div>`;
  h += `<div class="rl-tools"><button class="rl-tool" onclick="toggleTheme();tbarRender();renderRail()" aria-label="Sáng, tối">${ic(document.documentElement.getAttribute('data-theme') === 'dark' ? 'sun' : 'moon', 16)}</button>${window.supBell ? supBell('rl-tool') : ''}<div class="lang-w"></div></div>`;
  h += '</div></div>';
  document.body.classList.toggle('guest', !ME);
  const st = $('#shopTop'); if (st && !$('#gBrand')) st.insertAdjacentHTML('afterbegin', `<button class="g-brand" id="gBrand" onclick="go('shop')" aria-label="${esc(nm)}"><img src="/static/logo.png?v=48" alt=""><span>${esc(nm)}</span></button>`);
  const gb = $('#gBrand span'); if (gb) gb.textContent = nm;
  const sig = h.replace(/class="rl on /g, 'class="rl  '), nav = r.querySelector('.rl-nav');
  if (r._sig === sig && nav) { const on = [...h.matchAll(/class="rl (on)? /g)].map(m => !!m[1]); nav.querySelectorAll('.rl').forEach((b, i) => { b.classList.toggle('on', !!on[i]); }); railSync(); }
  else { r.innerHTML = h; r._sig = sig; railSync(); if (window.langRender) langRender(); if (window.roomFill) roomFill(); }
  if (window.kitInd) kitInd();
}
const _rail_go = go; go = function () { RAIL_OPEN = false; RAIL_ADM = null; _rail_go.apply(this, arguments); renderRail(); };
const _rail_tabs = renderAdmTabs; renderAdmTabs = function () { _rail_tabs(); renderRail(); };
const _rail_me = applyMe; applyMe = function () { _rail_me(); renderRail(); };
