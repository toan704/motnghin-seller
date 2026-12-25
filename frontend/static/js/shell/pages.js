'use strict';

var TP = { pre: 0 };
const TP_ST = { paid: ['st-ok', 'Hoàn tất'], pending: ['st-wait', 'Chờ thanh toán'], expired: ['st-idle', 'Hết hạn'] };

function initPages() {
  const m = $('.main'); if (!m || $('#view-topup')) return;
  const mod = $('#modalTopup'); if (mod) mod.remove();
  m.insertAdjacentHTML('beforeend', `
  <section class="view" id="view-topup"><div class="pg"><div class="pg-hd"><h1>Nạp tiền</h1></div>
    <div class="pg-grid">
      <div class="card pg-card" id="tpMain">
        <div class="tp-step"><b>Chọn số tiền</b></div>
        <div id="tpPresets" class="tp-presets"></div>
        <div class="tp-cap tp-c2"><label for="tpAmt">Hoặc nhập số khác</label><span class="tnum" id="tpLim"></span></div>
        <div class="sfx tp-in"><input id="tpAmt" class="inp no-ico tnum" type="text" inputmode="numeric" placeholder="Nhập số tiền" autocomplete="off" oninput="tpFmt(this);tpPrev();tpChanged()" onkeydown="if(event.key==='Enter'){event.preventDefault();tpGen()}"><span>đ</span></div>
        <div class="tp-ft"><div class="tp-get"><span>Thực nhận</span><div><b class="tnum" id="tpTot">0đ</b><i class="tnum" id="tpPct"></i></div></div><button class="btn btn-primary" id="tpGo" onclick="tpGen()">${ic('landmark', 16)}Chuyển khoản ngân hàng</button></div>
      </div>
      <div class="pg-side"><div class="card pg-card" id="tpGuide"></div></div>
    </div>
    <div class="card pg-card"><div class="pg-sh"><h3>Lịch sử nạp</h3>${kit.tbar('tpF')}</div><div class="tbl-wrap"><table class="tbl"><thead><tr><th>Thời gian</th><th>Mã</th><th class="num">Số tiền</th><th class="num">Thưởng</th><th class="num">Nhận</th><th class="num">Số dư trước</th><th class="num">Số dư sau</th><th>Trạng thái</th></tr></thead><tbody id="tpBody"></tbody></table></div></div>
  </div></section>
  <section class="view" id="view-account"><div class="pg pg-narrow"><div class="pg-hd"><h1>Tài khoản</h1></div><div id="acBody"></div></div></section><section class="view" id="view-api"><div class="ap" id="apBody"></div></section>`);
  document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalQr" onclick="if(event.target===this)closeModal('modalQr')"><div class="modal" style="max-width:640px"><div class="modal-hdr"><span>Chuyển khoản</span>${kit.close("closeModal('modalQr')")}</div><div class="modal-body"><div id="tpQr"><div class="tp-qr">
            <div class="qr-wrap tp-qrimg" id="tpQrImg"></div>
            <div class="tp-info">
              <div class="tp-ihd"><b>Mã <span id="tpId" class="tnum"></span></b><span class="tp-cd tnum" id="tpCd">05:00</span></div>
              <div class="tp-kv">
                <span>Ngân hàng</span><b id="tpBank"></b>
                <span>Số tài khoản</span><b class="cp"><span class="tnum" id="tpStk"></span><button class="icon-btn" onclick="copyTxt(tpStk.textContent)" aria-label="Sao chép">${ic('copy', 14)}</button></b>
                <span>Số tiền</span><b class="tnum" id="tpSend"></b>
                <span>Nội dung</span><b class="cp"><span id="tpTxt" style="color:var(--red)"></span><button class="icon-btn" onclick="copyTxt(tpTxt.textContent)" aria-label="Sao chép">${ic('copy', 14)}</button></b>
                <span>Nhận vào ví</span><b class="tnum" id="tpGet" style="color:var(--green)"></b>
              </div>
              <div class="tp-wait" id="tpWait"><div class="spinner"></div><span>Đang chờ thanh toán</span></div>
            </div></div></div></div></div></div>`);
  hydrate && hydrate(document);
}

function tbarRender() {
  const v = $('#view-shop'); if (!v) return; let top = $('#shopTop');
  if (!top) { v.insertAdjacentHTML('afterbegin', '<div class="shop-top" id="shopTop"><div class="tbar" id="tbar"></div></div>'); top = $('#shopTop'); const c = $('#catRail'); if (c) top.insertBefore(c, top.firstChild); const pb = $('#promoBanner'); if (pb) top.insertAdjacentElement('afterend', pb); }
  const t = $('#tbar'), dark = document.documentElement.getAttribute('data-theme') === 'dark', isA = typeof isAdmin === 'function' && isAdmin();
  t.innerHTML = `<button class="tb-ic" onclick="toggleTheme();tbarRender();renderRail()" aria-label="Sáng, tối" data-tip="Sáng, tối">${ic(dark ? 'sun' : 'moon', 16)}</button>${window.supBell ? supBell('tb-ic') : ''}<div class="lang-w"></div>` +
    (ME && ME.imp ? `<button class="tb-adm" onclick="impExit()" data-tip="Về admin">${ic('undo', 15)}<span>Về admin</span></button>` : '') +
    (isA ? `<button class="tb-adm" onclick="go('admin',S.adm||'dash')" data-tip="Quản trị">${ic('shield', 15)}<span>Quản trị</span></button>` : '') +
    (ME ? `<div class="tb-acc"><button class="tb-ic" onclick="tbMenu(event)" aria-label="Tài khoản" data-tip="Tài khoản">${ic('user', 16)}</button><div class="tb-menu" id="tbMenu"><div class="tb-mh">${esc(ME.username)}</div><button onclick="tbMenu();go('account')">${ic('user', 15)}Tài khoản</button><button class="dg" onclick="tbMenu();doLogout()">${ic('logout', 15)}Đăng xuất</button></div></div>` : `<button class="btn btn-primary btn-sm" onclick="openAuth('login')">${ic('login', 14)}Đăng nhập</button>`);
  if (window.langRender) langRender();
}
async function impExit() { try { await API.post('/api/impersonate/exit'); location.reload(); } catch (e) { toast(e.message, 1); } }
function tbMenu(ev) { const m = $('#tbMenu'); if (!m) return; if (ev) ev.stopPropagation(); m.classList.toggle('open', ev ? !m.classList.contains('open') : false); }
document.addEventListener('click', e => { const m = $('#tbMenu'); if (m && m.classList.contains('open') && !e.target.closest('.tb-acc')) m.classList.remove('open'); });

function tpGuide() {
  const w = PUB.wallet, tiers = [...(w.tiers || [])].sort((x, y) => x.from - y.from).filter(x => x.pct > 0);
  $('#tpGuide').innerHTML = `<h3>Ưu đãi khi nạp</h3>
    ${tiers.length ? `<div class="tp-tiers" id="tpTiers">${tiers.map(x => `<div data-from="${x.from}"><span>Từ ${fmt(x.from)}</span><b>+${x.pct}%</b></div>`).join('')}</div>` : '<p class="muted" style="margin:0;font-size:13px">Chưa có ưu đãi.</p>'}
    <ul class="tp-notes"><li>${ic('zap', 14)}<span>Tiền vào ví tự động sau vài giây.</span></li><li>${ic('clock', 14)}<span>Mã QR có hiệu lực ${Math.round((w.expire_sec || 300) / 60)} phút.</span></li><li>${ic('copy', 14)}<span>Giữ nguyên nội dung chuyển khoản.</span></li></ul>`; $('#tpLim').textContent = `${fmt(w.min_topup)} đến ${fmt(w.max_topup)}`;
  tpMark();
}
function tpMark() { const a = parseN(($('#tpAmt') || {}).value || ''); $$('#tpPresets .tp-pre').forEach(b => b.classList.toggle('on', +b.dataset.v === a)); let on = null; $$('#tpTiers div').forEach(d => { d.classList.remove('on'); if (a >= +d.dataset.from) on = d; }); if (on) on.classList.add('on'); }
const TOP_STS = [['', 'Trạng thái'], ['paid', 'Hoàn tất'], ['pending', 'Chờ thanh toán'], ['expired', 'Hết hạn']];
function topFilter(id) { const f = kit.tstate(id); return MYTOP.filter(t => (!f.st || (t.st || 'paid') === f.st) && kit.inRange(t.ts, f.rg) && (!f.q || (t.id + ' ' + t.amt).toLowerCase().includes(f.q))); }
function topRows(l) { return l.length ? l.map(t => { const s = TP_ST[t.st] || TP_ST.paid, bl = (t.st === 'paid' || !t.st) && window.walTopupBal ? walTopupBal(t.id) : null; const tsx = t.ts > 1e12 ? t.ts : t.ts * 1000; return `<tr${t.st === 'pending' && tsx + ((PUB.wallet && PUB.wallet.expire_sec) || 900) * 1000 > Date.now() ? ` class="clickable" onclick="tpReopen('${esc(t.id)}')" data-tip="Mở lại mã QR"` : ''}><td class="tnum muted nowrap">${dt(t.ts)}</td><td class="tnum">${esc(t.id)}</td><td class="num tnum">${fmt(t.amt)}${(t.st === 'paid' || !t.st) && t.credited != null && t.credited - (t.bonus || 0) !== t.amt ? `<div class="muted">đã chuyển ${fmt(t.credited - (t.bonus || 0))}</div>` : ''}</td><td class="num tnum wk-in">${t.bonus && (t.st === 'paid' || !t.st) ? '+' + fmtN(t.bonus) : ''}</td><td class="num tnum">${t.st === 'paid' || !t.st ? fmt(t.credited != null ? t.credited : t.amt + t.bonus) : ''}</td><td class="num tnum muted wk-bf">${bl ? fmt(bl.before) : ''}</td><td class="num tnum wk-af">${bl ? fmt(bl.after) : ''}</td><td>${stTxt(s[0], s[1])}</td></tr>`; }).join('') : emptyRow(8, 'Không có giao dịch'); }
function tpHist() {
  if (!$('#tpF').dataset.on) { $('#tpF').dataset.on = 1; kit.tbarInit('tpF', 'Tìm mã, số tiền', TOP_STS, tpHist); }
  if (ME && !LOAD.mine) { $('#tpBody').innerHTML = kit.skel(6, 4); return; }
  const l = topFilter('tpF'); kit.tcount('tpF', l.length, 'giao dịch'); $('#tpBody').innerHTML = topRows(l);
}
function tpShow(suggest) {
  const w = window.PUB && PUB.wallet; if (!w) { setTimeout(() => { if (S.tab === 'topup') tpShow(suggest); }, 120); return; }
  clearInterval(tpT); clearTimeout(tpPoll); tpCur = null; tpReset();
    const pre = [20000, 50000, 100000, 200000, 500000, 1000000].filter(v => v >= w.min_topup && v <= w.max_topup);
  $('#tpPresets').innerHTML = pre.map(v => { const bp = bonusOf(v); return `<button class="tp-pre tnum" data-v="${v}" onclick="tpSet(${v})">${fmtN(v)}<i>${bp ? `+${bp}%` : ''}</i></button>`; }).join('');
  $('#tpAmt').value = suggest ? fmtN(Math.max(w.min_topup, Math.ceil(suggest / 10000) * 10000)) : ''; tpPrev(); tpGuide(); tpHist();
}
openTopup = function (suggest) {
  if (!ME) { openAuth('login'); return; }
  ['modalBuy', 'modalPay'].forEach(i => { const e = $('#' + i); if (e && e.classList.contains('open')) _closeModal(i); });
  TP.pre = suggest || 0; go('topup');
};
var tpSeq = 0, tpDeb = null;
function tpReset() { clearInterval(tpT); clearTimeout(tpPoll); clearTimeout(tpDeb); tpSeq++; tpCur = null; const m = $('#modalQr'); if (m) m.classList.remove('open'); }

function tpDrop() { tpCur = null; clearInterval(tpT); clearTimeout(tpPoll); }
const _tpPrev0 = tpPrev; tpPrev = function () { _tpPrev0(); tpMark(); };
tpSet = function (v) { $('#tpAmt').value = fmtN(v); tpPrev(); tpChanged(); const b = document.activeElement; if (b && b.classList && b.classList.contains('tp-pre')) b.blur(); };
function tpChanged() { }
function tpFmt(e) { const n = e.value.length - e.selectionEnd, a = parseN(e.value); e.value = a ? fmtN(a) : ''; const c = Math.max(0, e.value.length - n); e.setSelectionRange(c, c); }
function tpOpen(t) {
  tpDrop(); tpCur = t;
  $('#tpQrImg').innerHTML = t.qr ? `<img src="${esc(t.qr)}" alt="Mã QR" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'qr-fail',textContent:'Không tải được mã QR. Chuyển khoản theo thông tin bên cạnh.'}))">` : '';
  $('#tpId').textContent = t.code; $('#tpBank').textContent = t.bank; $('#tpStk').textContent = t.account; $('#tpSend').textContent = fmt(t.amount); $('#tpGet').textContent = fmt(t.amount + t.bonus); $('#tpTxt').textContent = t.code;
  tpWaitReset(); openModal('modalQr');
  const tk = () => { const left = Math.max(0, t.expires_at - Math.floor(Date.now() / 1000)); $('#tpCd').textContent = pad(Math.floor(left / 60)) + ':' + pad(left % 60); if (window.tpBeat) tpBeat(left); if (left <= 0) { tpReset(); window.sfx && sfx('end'); toast('Mã đã hết hạn', 1); loadMine().then(() => { if (S.tab === 'topup') tpHist(); }); } }; tk(); tpT = setInterval(tk, 1000);
  const poll = async () => { if (S.tab !== 'topup' || !tpCur || tpCur.code !== t.code) return; try { const r = await API.get('/api/topups/' + t.code); if (r.topup.status === 'paid') { tpDone(r); return; } if (r.topup.status === 'expired' || r.topup.status === 'cancelled') return; } catch (e) { } tpPoll = setTimeout(poll, 6000); }; tpPoll = setTimeout(poll, 4000);
}
async function tpReopen(code) {
  try { const r = await API.get('/api/topups/' + encodeURIComponent(code)); const t = r.topup; if (t.status !== 'pending' || t.expires_at <= Math.floor(Date.now() / 1000)) { toast('Mã này đã hết hạn, hãy tạo mã mới', 1); await loadMine(); tpHist(); return; } ++tpSeq; tpOpen(t); } catch (e) { toast(e.message, 1); }
}
async function tpGen() {
  clearTimeout(tpDeb); const a = parseN($('#tpAmt').value), w = PUB.wallet;
  if (!a) { toast('Nhập số tiền', 1); return; } if (a < w.min_topup) { toast('Tối thiểu ' + fmt(w.min_topup), 1); return; } if (a > w.max_topup) { toast('Tối đa ' + fmt(w.max_topup), 1); return; }
  const my = ++tpSeq; tpDrop();
  try {
    const d = await API.post('/api/topups', { amount: a }); if (my !== tpSeq) return;
    tpOpen(d.topup);
  } catch (e) { if (my === tpSeq) toast(e.message, 1); }
}
tpDone = function (r) {
  if (!tpCur && !$('#modalQr.open')) return;
  clearInterval(tpT); clearTimeout(tpPoll); tpCur = null; S.me.bal = r.balance; if (ME) ME.balance = r.balance; applyMe();
  const t = r.topup, got = t.credited || (t.amount + t.bonus); _closeModal('modalQr'); tpReset(); tpSuccess(got, t.bonus || 0, r.balance, t);
  loadMine().then(() => { if (S.tab === 'topup') tpShow(); }).catch(() => { });
};
var tpSuccess;
tpBack = tpReset;
closeModal = function (id) { if (id === 'modalDone') clearTimeout(doneT); _closeModal(id); if (id === 'modalQr') { tpDrop(); tpReset(); } };

async function acRender() {
  if (!ME) return; const u = ME; let pf = {}; try { pf = (await API.get('/api/me/profile')).profile; } catch (e) { }
  const T = v => v ? dt(ms(v)) : '—', bal = S.me ? S.me.bal : (pf.balance ?? u.balance);
  const kv = (k, v) => `<span>${k}</span><span class="v tnum">${v}</span>`;
  const sec = (h, b) => `<section class="ac-s"><h3>${h}</h3>${b}</section>`;
  $('#acBody').innerHTML = sec('Thông tin', `<div class="kv">${kv('Tên đăng nhập', esc(u.username))}${u.phone ? kv('Điện thoại', esc(u.phone)) : ''}${kv('Ngày tạo', T(pf.created_at || u.created_at))}${kv('Đăng nhập gần nhất', T(pf.last_login || pf.last_seen))}</div>`)
    + sec('Ví', `<div class="ac-w">${[['Đã nạp', pf.topup_total, pf.topup_count ? fmtN(pf.topup_count) + ' lần' : 'Chưa nạp', 'blue', 'Tổng tiền đã chuyển vào ví, chưa tính tiền thưởng'], ['Đã dùng', pf.spent, pf.orders ? fmtN(pf.orders) + ' đơn' : 'Chưa mua', 'amber', 'Tổng tiền các đơn đã mua, đã trừ phần được hoàn'], ['Còn lại', bal, pf.bonus_total ? 'Đã được thưởng ' + fmt(pf.bonus_total) : 'Số dư ví', 'green', 'Tiền trong ví, dùng mua hàng ngay được']].map(x => `<div data-tip="${x[4]}"><small>${x[0]}</small><b class="tnum" data-c="${x[3]}">${fmt(x[1] || 0)}</b><span class="tnum">${x[2]}</span></div>`).join('')}</div><div class="pg-act"><button class="btn btn-ghost btn-sm" onclick="go('topup')">${ic('wallet', 13)}Nạp tiền</button></div>`)
    + sec('Đơn hàng gần đây', (pf.recent || []).length ? `<div class="ac-o">${pf.recent.map(o => `<button type="button" onclick="openOrder('${esc(o.code)}',false)">${pfLogo(pfOf({ name: o.product_name }), 24)}<span class="n"><b class="ellip">${esc(o.product_name)}${o.qty > 1 ? ' x' + o.qty : ''}</b><small class="tnum">${esc(o.code)}, ${T(o.created_at)}</small></span><span class="m"><b class="tnum">${fmt(o.total)}</b><small>${o.status === 'failed' ? stTxt('st-err', 'Không giao được') : o.status === 'processing' ? stTxt('st-wait', 'Đang xử lý') : stTxt('st-ok', 'Đã giao')}</small></span></button>`).join('')}</div><div class="pg-act"><button class="btn btn-ghost btn-sm" onclick="go('history')">${ic('file', 13)}Xem tất cả đơn</button></div>` : `<p class="ac-n">Chưa có đơn nào.</p>`)
    + sec('Đổi mật khẩu', `<p class="ac-n">${pf.pass_changed ? 'Đổi lần cuối ' + T(pf.pass_changed) : 'Chưa đổi lần nào'}</p><div class="inline-err" id="pwErr"></div><div class="ac-pw"><div class="fg"><label>Mật khẩu hiện tại</label><input id="pwOld" class="inp no-ico" type="password" autocomplete="current-password"></div><div class="fg"><label>Mật khẩu mới</label><input id="pwNew" class="inp no-ico" type="password" autocomplete="new-password"></div><button class="btn btn-primary btn-sm" onclick="savePw()">${ic('lock', 13)}Đổi mật khẩu</button></div>`)
    + `<div class="pg-act"><button class="btn btn-ghost btn-sm ac-out" onclick="doLogout()">${ic('logout', 13)}Đăng xuất</button></div>`;
}
openProfile = function () { go('account'); };
savePw = async function () {
  const er = $('#pwErr'); er.classList.remove('show');
  try { await API.post('/api/me/password', { old: $('#pwOld').value, new: $('#pwNew').value }); $('#pwOld').value = $('#pwNew').value = ''; toast('Đã đổi mật khẩu'); } catch (e) { er.textContent = e.message; er.classList.add('show'); }
};

const _pg_go = go;
go = function (tab, adm) {
  if ((tab === 'topup' || tab === 'account') && !ME) { openAuth('login'); return; }
  if (S.tab === 'topup' && tab !== 'topup') { tpDrop(); tpReset(); }
  if (tab !== 'topup' && tab !== 'account' && tab !== 'api') { _pg_go(tab, adm); return; }
  initPages(); S.tab = tab; $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + tab));
  try { history.replaceState(null, '', '#' + tab); } catch (e) { }
  document.body.classList.remove('m-admin'); document.body.classList.add('m-shop'); window.scrollTo(0, 0);
  if (tab === 'topup') { tpShow(TP.pre); TP.pre = 0; loadMine().then(() => { tpHist(); }).catch(() => { }); }
  else if (tab === 'api') apiDraw(); else acRender();
  applyMe(); renderRail();
};
const _pg_me = applyMe; applyMe = function () { _pg_me(); tbarRender(); if (S.tab === 'account') acRender(); };
initPages(); tbarRender();

(function () {
  const _oa = openAuth, gsi = { on: false };
  openAuth = function (m) {
    _oa(m); const box = $('.auth-box'); if (!box) return;
    if (!$('#auBrand')) { const w = $('.auth-logo-wrap'); w.insertAdjacentHTML('beforeend', '<b id="auBrand"></b><span id="auSlogan"></span>'); box.insertAdjacentHTML('beforeend', '<div class="au-or" id="auOr" style="display:none"><span>hoặc</span></div><div id="auGoogle" style="display:none"></div>'); }
    $('#auBrand').textContent = ($('#brandName') || {}).textContent || 'motnghin'; $('#auSlogan').textContent = ((PUB || {}).shop && (PUB || {}).shop.slogan) || 'Tài khoản số giá tốt, giao tự động';
    const g = PUB.google; $('#auOr').style.display = $('#auGoogle').style.display = g ? '' : 'none'; if (!g) return;
    const box2 = $('#auGoogle');
    if (!box2.dataset.b) { box2.dataset.b = 1; box2.innerHTML = `<button type="button" class="btn btn-ghost au-g" id="auGBtn"><svg width="16" height="16" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.1C12.4 13.6 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.6 5.9c4.4-4.1 7-10.1 7-17.6z"/><path fill="#FBBC05" d="M10.5 28.7c-.5-1.4-.8-3-.8-4.7s.3-3.2.8-4.7l-7.9-6.1C.9 16.4 0 20.1 0 24s.9 7.6 2.6 10.8l7.9-6.1z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.6-5.9c-2.1 1.4-4.9 2.3-8.3 2.3-6.3 0-11.6-4.1-13.5-9.8l-7.9 6.1C6.5 42.6 14.6 48 24 48z"/></svg>Tiếp tục với Google</button><div class="au-gx" id="auGx"></div>`; $('#auGBtn').onclick = () => { if (!(window.google && google.accounts)) { toast('Không kết nối được Google', 1); load(); } }; }
    const init = () => {
      try {
        if (!gsi.on) { gsi.on = true; google.accounts.id.initialize({ client_id: g, callback: async r => { try { await API.post('/api/auth/google', { credential: r.credential }); closeModal('modalAuth'); await afterAuth(); } catch (e) { const er = $('#auErr'); er.textContent = e.message; er.classList.add('show'); } } }); }
        const gx = $('#auGx'); gx.innerHTML = ''; google.accounts.id.renderButton(gx, { theme: 'outline', size: 'large', text: 'continue_with', width: Math.max(200, Math.min(400, box2.offsetWidth || 304)), locale: 'vi' }); gx.classList.add('on');
      } catch (e) { }
    };
    const load = () => { if ($('#gsiJs')) $('#gsiJs').remove(); const s = document.createElement('script'); s.id = 'gsiJs'; s.src = 'https://accounts.google.com/gsi/client'; s.async = true; s.onload = init; s.onerror = () => { const x = $('#gsiJs'); if (x) x.remove(); }; document.head.appendChild(s); };
    if (window.google && google.accounts) init(); else if (!$('#gsiJs')) load();
  };
})();

var promoT = null;
function promoLeft(e) { const s = Math.max(0, e - Math.floor(Date.now() / 1000)), d = Math.floor(s / 86400); return (d ? d + ' ngày ' : '') + pad(Math.floor(s % 86400 / 3600)) + ':' + pad(Math.floor(s % 3600 / 60)) + ':' + pad(s % 60); }
function renderPromo() {
  const v = $('#view-shop'); if (!v) return; let b = $('#promoBanner');
  const p = PUB && PUB.promo; const key = JSON.stringify(p || {}); if (b && b.dataset.k === key) return; clearInterval(promoT);
  if (!p || !p.on || (!p.title && !p.text && !p.badge)) { if (b) b.remove(); return; }
  if (!b) { const t = $('#shopTop'); if (t) t.insertAdjacentHTML('afterend', '<div class="promo" id="promoBanner"></div>'); else v.insertAdjacentHTML('afterbegin', '<div class="promo" id="promoBanner"></div>'); b = $('#promoBanner'); }
  b.dataset.k = key; b.className = 'promo tone-' + (p.tone || 'green');
  b.innerHTML = `${p.badge ? `<span class="promo-badge">${esc(p.badge)}</span>` : ''}<div class="promo-tx"><b>${esc(p.title)}</b>${p.text ? `<span>${esc(p.text)}</span>` : ''}</div>${p.ends_at ? `<span class="promo-cd tnum">${ic('clock', 14)}<span id="promoCd">${promoLeft(p.ends_at)}</span></span>` : ''}<button class="btn btn-ghost btn-sm promo-go" onclick="S.cat='${esc(p.cat || '').replace(/'/g, '')}';renderShop();document.getElementById('shopGrid')&&document.getElementById('shopGrid').scrollIntoView({behavior:'smooth',block:'start'})">Xem ngay</button>`;
  if (p.ends_at) promoT = setInterval(() => { const e = $('#promoCd'); if (!e) { clearInterval(promoT); return; } if (p.ends_at <= Math.floor(Date.now() / 1000)) { PUB.promo = { on: false }; renderPromo(); loadShop().then(renderShop); return; } e.textContent = promoLeft(p.ends_at); }, 1000);
}
const _pm_rs = renderShop; renderShop = function () { _pm_rs.apply(this, arguments); renderPromo(); };
