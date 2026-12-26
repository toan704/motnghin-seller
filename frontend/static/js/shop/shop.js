'use strict';

DLV = { DONE: ['st-ok', 'Hoàn tất'], RUN: ['st-run', 'Đang xử lý'], FAIL: ['st-err', 'Lỗi'], REF: ['st-idle', 'Đã hoàn'], PART: ['st-wait', 'Một phần'] };
profitOf = o => (o.st === 'RUN' ? 0 : o.total - o.refund - o.costTotal);
countsRev = o => o.st === 'DONE' || o.st === 'PART';
dlvHtml = o => o.st === 'RUN' && o.raw && o.raw.hold && 'need' in o.raw.hold ? stTxt('st-wait', 'Chờ nạp ví') : stTxt(DLV[o.st][0], DLV[o.st][1]);
pOf = id => PRODUCTS.find(p => p.id === id);
const shopOf = id => SHOP.find(p => p.id === id);
visible = p => p.show && !p.gone && !p.isNew;
stockCls = n => n <= 0 ? 'out' : n < 10 ? 'low' : '';
pmark = function (p, s = 30) { const h = catHue(p.cat); return `<span class="pmark" style="width:${s}px;height:${s}px;background:hsl(${h} 62% 50%)">${esc(String(p.name).split(' ').slice(0, 2).map(w => w[0]).join('').toUpperCase())}</span>`; };
const isAdmin = () => !!(ME && ME.role === 'admin');
const dlTxt = (name, lines) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
const spin = (c) => `<div class="spinner" style="width:12px;height:12px;border-width:2px;${c === '#fff' ? 'border-color:#fff;border-right-color:transparent' : ''}"></div>`;

function applyMe() {
  const A = !!ME, adm = isAdmin(), inAdm = S.tab === 'admin';
  $('#hdrBal').style.display = A && !inAdm ? '' : 'none'; $('#btnHist').style.display = A && !inAdm ? '' : 'none';
  $('#btnAdmin').style.display = adm ? '' : 'none'; $('#btnLogout').style.display = A ? '' : 'none'; $('#btnLogin').style.display = A ? 'none' : '';
  $('#hdrBalVal').textContent = fmt(S.me ? S.me.bal : 0);
  $('#hdrSup').style.display = inAdm && adm ? '' : 'none'; $('#hdrSupBal').style.display = inAdm && adm ? '' : 'none';
}
applyShop = function () {
  const s = CFG.shop || {}; $('#brandName').textContent = s.name || 'motnghin'; $('#brandSlogan').textContent = s.slogan || ''; document.title = s.name || 'motnghin';
  $('#maintBanner').classList.toggle('show', !!s.maint);
};
updateSupChips = function () {
  if (!isAdmin()) return;
  const _st = $('#syncTxt'); if (_st) _st.textContent = SUP.lastSync ? 'Đồng bộ ' + hms(SUP.lastSync) : 'Chưa đồng bộ';
  const bad = (SUP.err || 0) > 0; const act = (SUP.list || []).filter(s => s.enabled);
  $('#hdrSupTxt').textContent = act.length ? (bad ? 'Nguồn lỗi' : 'Nguồn ' + SUP.latency + 'ms') : 'Chưa có nguồn';
  $('#hdrSup').classList.toggle('pill-ok', !bad && act.length > 0); $('#hdrSup').classList.toggle('pill-warn', bad);
  $('#hdrSupBalVal').textContent = fmt(SUP.balance);
  const low = act.some(s => s.balance < s.warn_balance); $('#hdrSupBal').classList.toggle('pill-warn', low);
};
supDays = () => { const w = OV ? OV.days_left : 99; return w == null ? 99 : w; };

var _go = go;
go = function (tab, adm) {
  if (tab === 'admin' && !isAdmin()) { if (!ME) openAuth('login'); return; }
  if (tab === 'history' && !ME) { openAuth('login'); return; }
  _go(tab, adm); applyMe();
  if (tab === 'history') { loadMine().then(() => { renderHist(); applyMe(); renderBuy(); }).catch(e => toast(e.message, 1)); }
  if (tab === 'shop') { loadShop().then(() => { renderShop(); renderBuy(); }).catch(() => { }); }
};

shopList = function () {
  let l = filterRows(SHOP, $('#shopQ')?.value, ['name', 'cat'], { cat: ddVal('shopCat') }); const s = ddVal('shopSort');
  if (s === 'pa') l.sort((a, b) => a.price - b.price); else if (s === 'pd') l.sort((a, b) => b.price - a.price); else l.sort((a, b) => b.sold - a.sold);
  return l.filter(p => p.stock > 0).concat(l.filter(p => p.stock <= 0));
};
stockLbl = n => n <= 0 ? stTxt('st-err', 'Hết hàng') : n < 10 ? stTxt('st-wait', 'Sắp hết') : stTxt('st-ok', 'Còn hàng');
renderShop = function () {
  const l = shopList(); $('#shopCnt').textContent = l.length;
  $('#shopGrid').innerHTML = l.length ? l.map(p => { const out = p.stock <= 0; return `<button class="ptile ${S.sel === p.id ? 'sel' : ''} ${out ? 'out' : ''}" ${out ? 'disabled aria-disabled="true"' : ''} onclick="pickProd(${p.id})"><span class="pt-tick">${ic('check', 11)}</span><span class="pt-top">${pmark(p, 34)}<span style="min-width:0"><span class="pname ellip" style="display:block">${esc(p.name)}</span><span class="psub">${esc(p.cat)}</span></span></span><span class="pt-foot"><span class="pt-price tnum">${fmt(p.price)}</span>${stockLbl(p.stock)}</span></button>`; }).join('')
    : kit.empty('search', 'Không tìm thấy', '', 'grid-column:1/-1');
};
pickProd = function (id) { S.sel = id; S.qty = 1; S.ref = null; renderShop(); renderBuy(); if (innerWidth < 900) $('#buyBody').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); };
const maxQtyOf = p => Math.max(0, Math.min(p.stock, p.maxq || 20));
renderBuy = function () {
  const p = S.sel && shopOf(S.sel), b = $('#buyBody');
  $('#hdrBalVal').textContent = fmt(S.me ? S.me.bal : 0);
  if (!p) { b.innerHTML = kit.empty('bag', 'Chọn sản phẩm', '', 'height:100%'); return; }
  const max = maxQtyOf(p); if (S.qty > max) S.qty = Math.max(1, max);
  const tot = p.price * S.qty, bal = S.me ? S.me.bal : 0, maint = !!CFG.shop.maint, out = max <= 0;
  const btn = maint ? ['Đang bảo trì', 'ban', 'disabled'] : out ? ['Hết hàng', 'ban', 'disabled'] : !S.me ? ['Đăng nhập để mua', 'login', `onclick="openAuth('login')"`] : ['Mua ngay', 'cart', `id="buyGo" onclick="buy()"`];
  b.innerHTML = `<div class="box" style="display:flex;gap:10px;align-items:center;margin-bottom:12px">${pmark(p, 36)}<div style="min-width:0;flex:1"><div class="pname">${esc(p.name)}</div><div class="psub">${esc(p.cat)}</div></div>${stockLbl(p.stock)}</div>
  <div class="fg"><label>Số lượng</label><div style="display:flex;align-items:center;gap:10px"><div class="qty"><button onclick="setQty(-1)" ${S.qty <= 1 ? 'disabled' : ''} aria-label="Giảm">${ic('minus', 13)}</button><input value="${S.qty}" inputmode="numeric" aria-label="Số lượng" onchange="setQty(0,this.value)"><button onclick="setQty(1)" ${S.qty >= max ? 'disabled' : ''} aria-label="Tăng">${ic('plus', 13)}</button></div><span class="muted tnum" style="font-size:12px">Tối đa ${max}</span></div></div>
  <div style="margin:4px 0 12px"><div class="sum-row"><span class="muted">Đơn giá</span><span class="tnum">${fmt(p.price)}</span></div><div class="sum-row"><span class="muted">Số lượng</span><span class="tnum">×${S.qty}</span></div>${S.me ? `<div class="sum-row"><span class="muted">Số dư</span><span class="tnum" ">${fmt(bal)}</span></div>` : ''}<div class="sum-row tot"><span>Tổng</span><span class="tnum">${fmt(tot)}</span></div></div>
  <button class="btn btn-primary" ${btn[2] === 'disabled' ? 'disabled style="opacity:.5;pointer-events:none"' : btn[2]}>${ic(btn[1], 15)}${btn[0]}</button>`;
};
setQty = function (d, v) { const p = shopOf(S.sel), max = Math.max(1, maxQtyOf(p)); S.qty = Math.max(1, Math.min(max, d ? S.qty + d : (parseInt(v) || 1))); S.ref = null; renderBuy(); };
var buying = false;
async function buy() {
  const p = shopOf(S.sel); if (!p || buying || !S.me) return; buying = true; const bt = $('#buyGo'); if (bt) { bt.disabled = true; bt.innerHTML = spin('#fff') + 'Đang xử lý'; }
  const key = p.id + ':' + S.qty; if (!S.ref || S.refKey !== key) { S.ref = 'W' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8); S.refKey = key; }
  try {
    const d = await API.post('/api/orders', { product_id: p.id, qty: S.qty, client_ref: S.ref });
    S.ref = null; S.me.bal = d.balance; if (ME) ME.balance = d.balance; const o = aOrd(d.order); showDone(o); afterBuy();
  } catch (e) {
    if (e.net) toast('Mất kết nối. Bấm mua lại để tiếp tục, đơn không bị trùng', 1);
    else { S.ref = null; toast(e.message, 1); if (e.status === 401) { ME = null; S.me = null; applyMe(); openAuth('login'); } loadShop().then(() => { renderShop(); }); }
  } finally { buying = false; renderBuy(); }
}
afterBuy = function () { S.qty = 1; loadShop().then(() => { renderShop(); renderBuy(); }); applyMe(); };
const accLines = o => accTbl(o.acc);
const accActions = o => `<div style="display:flex;gap:8px"><button class="btn btn-ghost" style="flex:1" onclick="copyTxt(${JSON.stringify((o.acc || []).join('\n')).replace(/"/g, '&quot;')})">${ic('copy', 14)}Sao chép hết</button><button class="btn btn-ghost" style="flex:1" onclick="dlTxt('${o.id}.txt',${JSON.stringify(o.acc || []).replace(/"/g, '&quot;')})">${ic('download', 14)}Tải .txt</button></div>`;
var doneT = null;
showDone = function (o) {
  clearTimeout(doneT);
  const hd = $('#modalDone .modal-hdr span'); const run = o.st === 'RUN', part = o.st === 'PART', fail = o.st === 'FAIL';
  hd.textContent = run ? 'Đang xử lý' : part ? 'Một phần' : fail ? 'Đơn lỗi' : 'Đơn hoàn tất';
  $('#doneBody').innerHTML = `<div style="text-align:center;margin-bottom:12px"><div class="done-ico sm" style="margin:0 auto 8px;${run ? 'background:var(--brand-soft);color:var(--brand)' : fail ? 'background:var(--red-soft);color:var(--red)' : part ? 'background:var(--amber-bg);color:var(--amber)' : ''}">${run ? spin() : ic(fail ? 'x' : part ? 'alert' : 'check', 20)}</div><div style="font-weight:500;font-size:14px">${esc(o.pname)}${o.qty > 1 ? ' ×' + o.qty : ''}</div><div class="muted tnum" style="font-size:12px;display:flex;gap:10px;justify-content:center"><span>${o.id}</span><span>${fmt(o.total - o.refund)}</span></div></div>
  ${part ? `<div class="inline-err show" style="display:flex;align-items:center;gap:6px;background:var(--amber-bg);color:var(--amber);border-color:transparent">${ic('alert', 13)}Giao ${o.delivered}/${o.qty}, hoàn ${fmt(o.refund)} về ví</div>` : ''}
  ${fail ? `<div class="inline-err show" style="display:flex;align-items:center;gap:6px">${ic('alert', 13)}${esc(o.err || 'Không xử lý được')}, đã hoàn ${fmt(o.refund)}</div>` : ''}
  ${run ? `<div class="muted" style="text-align:center;font-size:13px;margin-bottom:12px">Tài khoản sẽ hiện ở Lịch sử khi xong</div>` : ''}
  ${(o.acc || []).length ? `<div style="margin-bottom:12px">${accLines(o)}</div>${accActions(o)}<button class="btn btn-primary" style="margin-top:8px" onclick="closeModal('modalDone');go('history')">${ic('file', 14)}Xem đơn</button>` : `<button class="btn btn-primary" onclick="closeModal('modalDone');go('history')">${ic('file', 14)}Xem đơn</button>`}`;
  openModal('modalDone');
  if (run) { let n = 0; const poll = async () => { if (!$('#modalDone').classList.contains('open') || ++n > 30) return; try { const d = await API.get('/api/orders?limit_=20'); const x = d.orders.find(z => z.code === o.id); if (x && x.status !== 'processing') { await loadMe(); applyMe(); showDone({ ...aOrd(x), user: ME.username }); return; } } catch (e) { } doneT = setTimeout(poll, 2500); }; doneT = setTimeout(poll, 2500); }
};

var tpT = null, tpPoll = null, tpCur = null;
const WAL = () => PUB.wallet;
bonusOf = function (a) { const w = WAL(), t = [...(w.tiers || [])].sort((x, y) => y.from - x.from).find(x => a >= x.from); return t ? t.pct : (w.bonus_default || 0); };
openTopup = function (suggest) {
  if (!ME) { openAuth('login'); return; }
  const w = WAL(); $('#tpBal').textContent = fmt(S.me.bal); $('#tpPick').style.display = ''; $('#tpQr').style.display = 'none'; clearInterval(tpT); clearTimeout(tpPoll); tpCur = null;
  const pre = [20000, 50000, 100000, 200000, 500000, 1000000].filter(v => v >= w.min_topup && v <= w.max_topup);
  $('#tpPresets').innerHTML = pre.map(v => { const bp = bonusOf(v); return `<button class="btn btn-ghost btn-sm tnum" style="height:38px;flex-direction:column;gap:0;line-height:1.15" onclick="tpSet(${v})"><span style="font-weight:500">${short(v)}</span>${bp ? `<span style="font-size:12px;color:var(--green)">+${bp}%</span>` : ''}</button>`; }).join('');
  $('#tpAmt').value = fmtN(Math.max(w.min_topup, suggest ? Math.ceil(suggest / 10000) * 10000 : 100000)); tpPrev(); openModal('modalTopup');
};
tpCreate = async function () {
  const a = parseN($('#tpAmt').value), w = WAL(); if (a < w.min_topup) { toast('Tối thiểu ' + fmt(w.min_topup), 1); return; } if (a > w.max_topup) { toast('Tối đa ' + fmt(w.max_topup), 1); return; }
  const bt = $('#modalTopup .btn-primary'); bt.disabled = true;
  try {
    const d = await API.post('/api/topups', { amount: a }); const t = d.topup; tpCur = t;
    $('#tpQrImg').innerHTML = t.qr ? `<img src="${esc(t.qr)}" alt="Mã QR" style="width:100%;height:100%;object-fit:contain;background:#fff;border-radius:8px" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'qr-fail',textContent:'Không tải được mã QR. Chuyển khoản theo thông tin bên cạnh.'}))">` : '';
    $('#tpId').textContent = t.code; $('#tpBank').textContent = t.bank; $('#tpStk').textContent = t.account; $('#tpSend').textContent = fmt(t.amount); $('#tpGet').textContent = fmt(t.amount + t.bonus); $('#tpTxt').textContent = t.code;
    tpWaitReset(); $('#tpPick').style.display = 'none'; $('#tpQr').style.display = '';
    clearInterval(tpT); const tk = () => { const left = Math.max(0, t.expires_at - Math.floor(Date.now() / 1000)); $('#tpCd').textContent = pad(Math.floor(left / 60)) + ':' + pad(left % 60); if (left <= 0) { clearInterval(tpT); clearTimeout(tpPoll); tpBack(); toast('Mã đã hết hạn', 1); } }; tk(); tpT = setInterval(tk, 1000);
    const poll = async () => { if (!$('#modalTopup').classList.contains('open') || !tpCur) return; try { const r = await API.get('/api/topups/' + t.code); if (r.topup.status === 'paid') { tpDone(r); return; } if (r.topup.status === 'expired' || r.topup.status === 'cancelled') return; } catch (e) { } tpPoll = setTimeout(poll, 3000); }; tpPoll = setTimeout(poll, 3000);
  } catch (e) { toast(e.message, 1); } finally { bt.disabled = false; }
};
function tpDone(r) { clearInterval(tpT); clearTimeout(tpPoll); tpCur = null; S.me.bal = r.balance; if (ME) ME.balance = r.balance; const got = fmt(r.topup.credited || (r.topup.amount + r.topup.bonus)); tpOkFx('Cộng ' + got + ' vào ví'); applyMe(); renderBuy(); setTimeout(() => { _closeModal('modalTopup'); toast('Đã nạp ' + got); }, 1300); if (S.tab === 'history') loadMine().then(renderHist); }
tpBack = function () { clearInterval(tpT); clearTimeout(tpPoll); tpCur = null; $('#tpPick').style.display = ''; $('#tpQr').style.display = 'none'; };

function tpWaitReset() { const w = $('#tpWait'); if (!w) return; w.classList.remove('ok'); w.innerHTML = '<div class="spinner"></div><span>Đang chờ thanh toán</span>'; }
function tpOkFx(txt) { const w = $('#tpWait'); if (!w) return; w.classList.add('ok'); w.innerHTML = `<svg class="tp-chk" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg><span>${esc(txt || 'Đã nhận tiền')}</span>`; }
tpPrev = function () { const a = parseN($('#tpAmt').value), bp = bonusOf(a), b = Math.round(a * bp / 100); $('#tpPct').textContent = bp ? '+' + bp + '%' : ''; $('#tpTot').textContent = fmt(a + b); };
var _closeModal = closeModal;
closeModal = function (id) { if (id === 'modalTopup') { clearInterval(tpT); clearTimeout(tpPoll); tpCur = null; } if (id === 'modalDone') clearTimeout(doneT); _closeModal(id); };

var histK = 'orders';
histTab = function (k, btn) {
  histK = k; $$('#histSeg button').forEach(b => b.classList.toggle('active', b === btn)); $('#histOrders').style.display = k === 'orders' ? '' : 'none'; $('#histTopups').style.display = k === 'topups' ? '' : 'none'; renderHist();
};
renderHist = function () {
  if (ME && !LOAD.mine) { $('#hCnt').textContent = ''; $('#hBody').innerHTML = kit.skel(5, 4); $('#tBody').innerHTML = kit.skel(6, 4); if (!$('#hTF').dataset.on) { $('#hTF').dataset.on = 1; kit.tbarInit('hTF', 'Tìm mã, số tiền', TOP_STS, renderHist); } return; }
  const l = filterRows(ORD, $('#hQ').value, ['id', 'pname'], { st: ddVal('hSt') }).filter(o => kit.inRange(o.ts, kit.drpVal('hRg')));
  $('#hCnt').textContent = l.length + ' đơn';
  $('#hBody').innerHTML = l.length ? l.map(o => `<tr class="clickable" onclick="openOrder('${o.id}',false)"><td class="tnum muted nowrap">${dt(o.ts)}</td><td class="nowrap"><span class="cell-link">${kit.code(o.id)}</span> <button class="icon-btn" onclick="event.stopPropagation();copyTxt('${o.id}')" data-tip="Sao chép" aria-label="Sao chép">${ic('copy', 13)}</button></td><td>${kit.prod(o.pid, o.pname, o.qty)}</td><td class="num tnum">${fmt(o.total - o.refund)}</td><td>${dlvHtml(o)}</td><td class="w38"><button class="icon-btn" aria-label="Xem">${ic('eye')}</button></td></tr>`).join('') : emptyRow(7, 'Chưa có đơn', `<button class="btn btn-primary btn-sm" style="width:auto" onclick="go('shop')">${ic('bag', 13)}Mua ngay</button>`);
  { const th = $('#hBody').closest('table').querySelector('thead th.num'); if (th && viText(th) !== 'Thanh toán') th.textContent = 'Thanh toán'; }
  if (!$('#hTF').dataset.on) { $('#hTF').dataset.on = 1; kit.tbarInit('hTF', 'Tìm mã, số tiền', TOP_STS, renderHist); }
  const tl = topFilter('hTF'); kit.tcount('hTF', tl.length, 'giao dịch'); $('#tBody').innerHTML = topRows(tl);
};

const evCls = l => l === 'ok' ? 'done' : (l === 'error' ? 'err' : l === 'warn' ? 'run' : 'done');
const ORD_PF = {};
window.ordLive = async () => { Object.keys(ORD_PF).forEach(k => delete ORD_PF[k]); const L = window.__ordLive; if (!L || L.tk !== window.__drTk || !document.getElementById('drawerBg').classList.contains('open')) return; try { const d = await ordFetch(L.id); if (L.tk === window.__drTk && (aOrd(d.order).st !== 'RUN' || d.events.length !== L.n)) openOrder(L.id, true); } catch (e) { } };
function ordFetch(id) { const c = ORD_PF[id]; if (c && Date.now() - c.t < 4000) return c.p; const p = API.get('/api/admin/orders/' + encodeURIComponent(id)); ORD_PF[id] = { t: Date.now(), p }; p.catch(() => { delete ORD_PF[id]; }); return p; }
document.addEventListener('pointerdown', e => { const tr = e.target.closest && e.target.closest('tr[onclick*="openOrder("]'); if (!tr || typeof isAdmin !== 'function' || !isAdmin()) return; const m = /openOrder\('([^']+)'/.exec(tr.getAttribute('onclick') || ''); if (m) ordFetch(m[1]).catch(() => { }); }, true);
openOrder = async function (id, admin) {
  if (admin === undefined) admin = isAdmin(); admin = admin && isAdmin();
  let o, parts = [], events = [];
  const tk = window.__drTk = (window.__drTk || 0) + 1;
  if (admin && window.pgNote) pgNote('order:' + id, () => openOrder(id, true));
  if (admin) drawerLoading(`${ic('file', 15)}<span class="tnum">${esc(id)}</span>`, 'pp-w fit');
  try {
    if (admin) { const d = await ordFetch(id); o = aOrd(d.order); parts = d.parts; events = d.events; if (window.__preCl) await window.__preCl; }
    else { o = ORD.find(x => x.id === id); if (!o) { await loadMine(); o = ORD.find(x => x.id === id); } }
  } catch (e) { if (admin && tk === window.__drTk) closeDrawer(); toast(e.message, 1); return; }
  if (!o) return;
  if (tk !== window.__drTk) return; window.__ordLive = admin && o.st === 'RUN' ? { id, tk, n: events.length } : null;
  const canRetry = admin && o.st === 'RUN';
  const net = o.total - o.refund, pro = profitOf(o), hd = o.st === 'RUN' && o.raw && o.raw.hold;
  const un = admin && o.st === 'RUN' && !hd && parts.some(p => p.status === 'unknown'), to = (l, c) => l.map(x => `<span class="hd-s ${c || ''}">${kit.src(x.id, 24)}<span>${esc(x.name)}</span><b class="tnum">${fmt(x.need)}</b></span>`).join('');
  const wait = !hd ? (un ? `<div class="od-err wait">${ic('clock', 15)}<span>Nguồn chưa phản hồi. Hệ thống đang hỏi lại cùng mã nên không mua trùng.</span></div>` : '') : admin ? `<div class="hd-b"><div class="hd-t">${ic('wallet', 17)}<b>Nạp ví nguồn là tự giao đủ</b><span class="tnum">Hạn ${hmd(hd.until)}</span></div><div class="hd-l">${to(hd.best || [])}</div>${(hd.more || []).length ? `<small>Hoặc nạp một trong các nơi sau</small><div class="hd-l">${to(hd.more, 'm')}</div>` : ''}</div>` : `<div class="od-err wait">${ic('clock', 15)}<span>Đang chuẩn bị hàng, giao chậm nhất ${hmd(hd.until)}. Quá giờ tự hoàn đủ tiền vào ví.</span></div>`;
  const acc = (o.acc || []).length ? `<div class="dw-sec"><h4>Tài khoản<span style="display:inline-flex;gap:2px"><button class="link-btn" onclick="copyTxt(${JSON.stringify(o.acc.join('\n')).replace(/"/g, '&quot;')})">${ic('copy', 12)} Sao chép</button><button class="link-btn" onclick="dlTxt('${o.id}.txt',${JSON.stringify(o.acc).replace(/"/g, '&quot;')})">${ic('download', 12)} Tải</button></span></h4>${accLines(o)}<p class="dw-hint">Chạm vào tài khoản hoặc mật khẩu để sao chép.</p></div>` : '';
  const P = window.PP, run = o.st === 'RUN', sgn = (pro > 0 ? '+' : pro < 0 ? '−' : '') + fmt(Math.abs(pro)), adHtml = () => P.body(
    P.group('', [P.row(o.refund ? 'Khách trả thực' : 'Khách trả', fmt(net), `${o.qty} × ${fmt(o.price)}${o.refund ? ', đã hoàn ' + fmt(o.refund) : ''}`, 'blue'), P.row('Tiền nhập', run ? 'Chưa chốt' : fmt(o.costTotal), run ? 'Dự kiến ' + fmt(parts.reduce((a, p) => a + (p.status === 'failed' ? 0 : p.qty * p.unit_cost), 0)) : ''), P.row('Lãi', run ? 'Chưa chốt' : sgn, !run && net && pro ? 'Giữ lại ' + fmtPct(pro / net * 100) + ' tiền thu' : '', run || !pro ? '' : pro < 0 ? 'red' : 'green')])
    + `<section class="pp-g"><h4>Thông tin đơn</h4><div class="kv"><span>Khách</span><span class="v"><button class="cell-link" onclick="closeDrawer();userOpen('${esc(o.user)}')">${esc(o.user)}</button></span><span>Sản phẩm</span><span class="v">${kit.prod(o.pid, o.pname)}</span><span>Mua qua</span><span class="v">${kit.via(o.via)}</span><span>Thời gian</span><span class="v tnum">${dt(o.ts)}</span></div></section>`,
    wait + (o.err ? `<div class="od-err">${ic('circle-alert', 15)}<span>${esc(o.err)}</span></div>` : '')
    + (parts.length ? `<h4 class="pp-h">Nguồn hàng</h4><div class="pp-t fit">${P.table([['Nguồn'], ['Số lượng', 1], ['Giá nhập', 1], ['Kết quả']], parts.map(p => `<tr class="clickable" onclick="bzDrill('sup',${p.supplier_id})"><td><span class="src-c">${kit.src(p.supplier_id, 18)}<span>${esc(p.supplier)}</span></span></td><td class="num tnum">${p.qty}</td><td class="num tnum">${fmt(p.unit_cost)}</td><td>${stTxt(p.status === 'ok' ? 'st-ok' : p.status === 'failed' ? 'st-err' : 'st-wait', p.status === 'ok' ? 'Thành công' : p.status === 'failed' ? esc(p.error || 'Thất bại') : 'Đang chờ')}</td></tr>`).join(''))}</div>` : '')
    + `<div class="pp-2 ${acc ? '' : 'one'}">${acc ? `<div class="pp-x">${acc}</div>` : ''}<div class="pp-x">${tlHtml(events)}</div></div>`);
  const html = dwHdr(`${ic('file', 16)}<span class="tnum">${o.id}</span>${admin ? dlvHtml(o) : ''}`) + (admin ? adHtml()
    : `<div class="dw-body"><div class="dw-c1"><div class="dw-sec"><div class="kv"><span>Sản phẩm</span><span class="v">${kit.prod(o.pid, o.pname)}</span><span>Số lượng</span><span class="v tnum">${o.qty} × ${fmt(o.price)}</span><span>Tổng</span><span class="v tnum">${fmt(o.total)}</span>${o.refund ? `<span>Đã hoàn</span><span class="v tnum">${fmt(o.refund)}</span><span>Đã thanh toán</span><span class="v tnum">${fmt(net)}</span>` : ''}<span>Thời gian</span><span class="v tnum">${dt(o.ts)}</span></div></div>${wait}${o.err ? `<div class="od-err${o.raw && o.raw.cancelled ? ' wait' : ''}">${ic(o.raw && o.raw.cancelled ? 'circle-check' : 'circle-alert', 16)}<span>${esc(o.err)}</span></div>` : ''}${acc}</div></div>`);
  const foot = admin ? `${hd || un ? `<button class="btn btn-ghost btn-sm" style="width:auto" onclick="holdAdm('${o.id}',${un ? 1 : 0})">${ic('rotate-ccw', 13)}Hoàn tiền</button>` : ''}${canRetry ? `<button class="btn ${hd ? 'btn-ghost' : 'btn-primary'} btn-sm" style="width:auto" onclick="retry('${o.id}')" data-tip="Cùng mã đơn, không trừ tiền hai lần">${ic('sync', 13)}Thử lại</button>` : ''}${hd ? `<button class="btn btn-primary btn-sm" style="width:auto" onclick="holdFill('${o.id}',${o.qty - (hd.have || 0)})">${ic('key-round', 13)}Nhập tài khoản</button>` : ''}`
    : hd ? '' : `<button class="btn btn-primary btn-sm" style="width:auto" onclick="closeDrawer();pickProd(${o.pid});go('shop')">${ic('cart', 13)}Mua lại</button>`;
  openDrawer(html + (foot ? `<div class="dw-foot">${foot}</div>` : '')); document.getElementById('drawer').classList.toggle('pp-w', !!admin); document.getElementById('drawer').classList.toggle('fit', !!admin);
};

function tlHtml(ev) {
  const money = ev.some(e => /^Hoàn .+ về ví/.test(e.msg)); if (money) ev = ev.filter((e, i) => !(i === ev.length - 1 && /^Không giao được, đã hoàn/.test(e.msg))).map(e => /, hoàn đủ tiền$/.test(e.msg) ? { ...e, msg: e.msg.replace(/, hoàn đủ tiền$/, '') } : e);
  let d0 = ''; const I = { ok: 'circle-check', warn: 'triangle-alert', error: 'circle-x' };
  return `<div class="dw-sec"><h4>Tiến trình</h4>${ev.length ? `<ol class="tl">${ev.map(e => { const t = ms(e.at), d = dmy(t), s = d === d0 ? '' : ' ' + d; d0 = d; return `<li class="${e.level}">${ic(I[e.level] || 'circle', 16)}<span>${esc(e.msg)}</span><time class="tnum">${hms(t)}${s}</time></li>`; }).join('')}</ol>` : '<div class="muted">Chưa có bước xử lý nào</div>'}</div>`;
}
retry = async function (id) { const b = event.currentTarget; b.disabled = true; b.innerHTML = spin('#fff') + 'Đang gửi'; try { await API.post('/api/admin/orders/' + id + '/retry'); toast('Đã gửi lại ' + id); delete ORD_PF[id]; await refreshAdmin(); openOrder(id); } catch (e) { toast(e.message, 1); b.disabled = false; } };
S.cat = ''; S.q = {};
shopList = function () {
  let l = filterRows(SHOP, $('#shopQ')?.value, ['name', 'cat', 'desc'], { cat: S.cat }); const s = ddVal('shopSort');
  if (s === 'pa') l.sort((a, b) => cheap(a) - cheap(b)); else if (s === 'pd') l.sort((a, b) => dear(b) - dear(a)); else if (s === 'name') l.sort((a, b) => a.name.localeCompare(b.name, 'vi')); else l.sort((a, b) => b.sold - a.sold);
  return l.filter(p => p.stock > 0).concat(l.filter(p => p.stock <= 0));
};
stockLbl = n => n <= 0 ? 'Hết' : 'Còn ' + fmtN(n);
window.outT = p => p.soon ? 'Sắp có' : 'Hết hàng';
const cheap = p => p.price || 1e15, dear = p => p.price || -1;
const capOf = p => p.maxq || 20;
const qOf = p => Math.max(1, Math.min(S.q[p.id] || 1, Math.max(1, maxQtyOf(p))));
function renderCats() {
  const cats = CATS.filter(c => SHOP.some(p => p.cat === c)), all = SHOP.length;
  if (S.cat && !cats.includes(S.cat)) S.cat = '';
  $('#catRail').innerHTML = `<h3>Danh mục</h3><button class="${S.cat ? '' : 'on'}" onclick="setCat('')">Tất cả<span>${all}</span></button>${cats.map(c => `<button class="${S.cat === c ? 'on' : ''}" onclick="setCat(this.dataset.c)" data-c="${esc(c)}">${esc(c)}<span>${SHOP.filter(p => p.cat === c).length}</span></button>`).join('')}`;
}
function setCat(c) { S.cat = c; LS.set('rs_cat', c); renderShop(); }
function rowBtn(p) {
  const q = qOf(p), tot = p.price * q, bal = S.me ? S.me.bal : 0;
  if (CFG.shop.maint) return `<button class="btn btn-ghost" disabled>Bảo trì</button>`;
  if (p.stock <= 0) return (PUB.ops && PUB.ops.wait && S.me && !(S.waits || []).includes(p.id)) ? `<button class="btn btn-ghost" onclick="waitFor(${p.id})">Báo khi có hàng</button>` : `<button class="btn btn-ghost" disabled>${(S.waits || []).includes(p.id) ? 'Đã đăng ký' : 'Hết'}</button>`;
  if (!S.me) return `<button class="btn btn-primary" onclick="openAuth('login')">Đăng nhập</button>`;
  return `<button class="btn btn-primary" onclick="buyRow(${p.id})">${ic('cart', 14)}Mua</button>`;
}
function rowHtml(p) {
  const out = p.stock <= 0, q = qOf(p);
  return `<div class="prow ${out ? 'out' : ''}" data-id="${p.id}">${pmark(p, 40)}
    <div class="pi"><div class="pn ellip">${esc(p.name)}</div>${p.desc ? `<div class="pd">${esc(p.desc)}</div>` : ""}<div class="pm"><span>${esc(p.cat)}</span></div></div>
    <div class="pst tnum">${stockLbl(p.stock)}</div>
    <div class="pp">${fmt(p.price)}${q > 1 && !out ? `<small>${fmt(p.price * q)} cho ${q}</small>` : ''}</div>
    ${out ? '<div></div>' : `<div class="qty"><button onclick="qtyStep(${p.id},-1)" ${q <= 1 ? 'disabled' : ''} aria-label="Giảm">${ic('minus', 13)}</button><input value="${q}" inputmode="numeric" aria-label="Số lượng" onchange="qtySet(${p.id},this.value)"><button onclick="qtyStep(${p.id},1)" aria-label="Tăng">${ic('plus', 13)}</button></div>`}
    <div class="pb">${rowBtn(p)}</div></div>`;
}
renderShop = function () {
  renderCats(); const l = shopList(); $('#shopCnt').textContent = l.length; $('#shopTitle').textContent = S.cat || 'Tất cả';
  const g = $('#shopGrid'), html = l.length ? l.map(rowHtml).join('') : kit.empty('search', 'Không tìm thấy');
  if (g._html !== html) { g.innerHTML = html; g._html = html; }
};
function redrawRow(id) { const p = shopOf(id), el = document.querySelector(`.prow[data-id="${id}"]`); if (p && el) { el.outerHTML = rowHtml(p); const g = $("#shopGrid"); if (g) g._html = null; } }
function qtySet(id, v) {
  const p = shopOf(id); let n = parseInt(v) || 1; const lim = Math.min(p.stock, capOf(p));
  if (n > lim) { n = lim; toast(p.stock < capOf(p) ? 'Kho còn ' + fmtN(p.stock) : 'Tối đa ' + capOf(p) + ' mỗi đơn', 1); }
  S.q[id] = Math.max(1, n); redrawRow(id);
}
function qtyStep(id, d) { const p = shopOf(id), n = qOf(p) + d; if (d > 0 && n > Math.min(p.stock, capOf(p))) { qtySet(id, n); return; } qtySet(id, n); }
renderBuy = function () { $('#hdrBalVal').textContent = fmt(S.me ? S.me.bal : 0); $$('.prow').forEach(el => { const p = shopOf(+el.dataset.id); if (p) el.querySelector('.pb').innerHTML = rowBtn(p); }); };
pickProd = function (id) { S.cat = ''; const q = $('#shopQ'); if (q) q.value = ''; renderShop(); const el = document.querySelector(`.prow[data-id="${id}"]`); if (el) { el.scrollIntoView({ block: 'center' }); el.style.borderColor = 'var(--brand)'; } };
function buyRow(id) {
  const p = shopOf(id), q = qOf(p); if (!p || !S.me) return;
  confirmBox({ title: 'Xác nhận mua', body: `${p.name}, số lượng ${q}, ${fmt(p.price * q)} trừ từ ví`, ok: 'Mua', onOk: () => buy(id, q) });
}
buy = async function (id, q) {
  const p = shopOf(id); if (!p || buying || !S.me) return; buying = true;
  const mail = p.need ? buyMail().trim() : '', key = id + ':' + q + ':' + mail; if (!S.ref || S.refKey !== key) { S.ref = 'W' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8); S.refKey = key; }
  try {
    const d = await API.post('/api/orders', { product_id: id, qty: q, client_ref: S.ref, email: mail });
    S.bought = 1; S.ref = null; S.q[id] = 1; S.me.bal = d.balance; if (ME) ME.balance = d.balance; showDone(aOrd(d.order)); afterBuy();
  } catch (e) {
    if (e.net) toast('Mất kết nối. Bấm mua lại, đơn không bị trùng', 1);
    else { S.ref = null; toast(e.message, 1); if (e.status === 401) { ME = null; S.me = null; applyMe(); openAuth('login'); } if (e.code === 'busy' && PUB.ops && PUB.ops.wait) confirmBox({ title: 'Báo khi có hàng', body: 'Gửi email cho bạn khi đủ ' + q + ' sản phẩm này?', ok: 'Báo cho tôi', onOk: () => waitFor(id, q) }); loadShop().then(renderShop); }
  } finally { buying = false; renderBuy(); }
};
afterBuy = function () { loadShop().then(() => { renderShop(); renderBuy(); }); applyMe(); };

var curP = null;
rowHtml = function (p) {
  const out = p.stock <= 0, h = catHue(p.cat);
  return `<button class="pcard ${out ? 'out' : ''}" style="--pc:${esc((window.pfOf && pfOf(p).c) || '')}" data-id="${p.id}" onclick="openBuy(${p.id})"><div class="pc-img">${imgOf(p)}${out ? `<span class="pc-out">${outT(p)}</span>` : ''}</div>
    <div class="pc-body"><div class="pc-name">${esc(p.name)}</div><div class="pc-desc">${esc(p.desc || 'Giao tự động ngay sau khi mua.')}</div>
    <div class="pc-foot"><span class="pc-price">${p.price ? fmt(p.price) : outT(p)}</span><span class="pc-st tnum">${p.soon ? '' : stockLbl(p.stock)}</span></div><span class="pc-btn">${out ? outT(p) : 'Mua'}</span></div></button>`;
};
redrawRow = function () { };
function buyView(p) {
  const out = p.stock <= 0, q = qOf(p), tot = p.price * q, bal = S.me ? S.me.bal : 0, cap = Math.min(p.stock, capOf(p));
  const btn = CFG.shop.maint ? `<button class="btn btn-ghost" disabled>Đang bảo trì</button>` : out ? S.me && PUB.ops && PUB.ops.wait ? (S.waits || []).includes(p.id) ? `<button class="btn btn-ghost" disabled>${ic('check', 15)}Sẽ báo khi có hàng</button>` : `<button class="btn btn-primary" onclick="waitFor(${p.id}).then(()=>curP===${p.id}&&buyView(shopOf(curP)))">${ic('bell', 15)}Báo khi có hàng</button>` : `<button class="btn btn-ghost" disabled>${outT(p)}</button>` : !S.me ? `<button class="btn btn-primary" onclick="closeModal('modalBuy');openAuth('login')">${ic('login', 15)}Đăng nhập để mua</button>` : tot > bal ? `<button class="btn btn-primary" onclick="buyTop(${tot - bal})">${ic('wallet', 15)}Nạp thêm ${fmt(tot - bal)}</button>` : `<button class="btn btn-primary" id="buyGo" onclick="buyNow()">${ic('cart', 15)}Mua ngay</button>`;
  const old = $('#buyBody2 .gv-s'), keep = old && +old.dataset.p === p.id ? old.innerHTML : '';
  $('#buyBody2').innerHTML = `<div class="bv">${kit.close("closeModal('modalBuy')", 'b-close')}
    <div class="bv-b"><div class="bv-h"><div><h2>${esc(p.name)}</h2><div class="bv-c">${esc(p.cat)}</div><div class="bv-m tnum"><span class="${out ? 'no' : 'ok'}">${p.soon ? 'Sắp có' : stockLbl(p.stock)}</span>${p.sold > 0 ? `<span>Đã bán ${soldFmt(p.sold)}</span>` : ''}${p.war ? `<span class="war">${ic('shield-check', 14)}Bảo hành ${p.war} ngày</span>` : ''}</div></div></div>
      <p class="bv-d">${esc(p.desc || (p.need ? 'Kích hoạt trên email của bạn sau khi thanh toán bằng ví.' : 'Tài khoản được cấp tự động sau khi thanh toán bằng ví.'))}</p>
      <div class="gv-s" data-p="${p.id}" ${keep ? '' : 'hidden'}>${keep}</div>
      ${out || !p.need || !S.me ? '' : `<div class="fg"><label for="bqMail">Email cần kích hoạt</label><input id="bqMail" class="inp no-ico" type="email" inputmode="email" autocomplete="email" autocapitalize="off" placeholder="ban@gmail.com" value="${esc(buyMail())}" oninput="S.mail=this.value"></div>`}</div>
    <div class="bv-f"><div class="bv-r"><div class="b-price tnum">${p.price ? `${fmt(p.price)}<small> / ${p.need ? 'email' : 'tài khoản'}</small>` : 'Sắp có'}</div>${out || p.need ? '' : `<div class="bv-q"><span>Số lượng</span><div class="qty"><button onclick="qtyModal(-1)" ${q <= 1 ? 'disabled' : ''} aria-label="Giảm">${ic('minus', 13)}</button><input id="bqIn" value="${q}" inputmode="numeric" aria-label="Số lượng" onchange="qtyModal(0,this.value)"><button onclick="qtyModal(1)" aria-label="Tăng">${ic('plus', 13)}</button></div></div>`}</div>
      ${out ? '' : `<div class="bv-s"><div><span>Tạm tính</span><b class="tnum">${fmt(tot)}</b></div>${S.me ? `<div><span>Số dư ví</span><b class="tnum">${fmt(bal)}</b></div>` : ''}</div>`}
      ${btn}</div></div>`;
  if (!keep && (p.guides || []).length && window.gdFill) gdFill($('#buyBody2 .gv-s'), p.id);
}
function openBuy(id) { curP = id; S.q[id] = 1; buyView(shopOf(id)); openModal('modalBuy'); }
function qtyModal(d, v) {
  const p = shopOf(curP); let n = d ? qOf(p) + d : (parseInt(v) || 1); const lim = Math.min(p.stock, capOf(p));
  if (n > lim) { n = lim; toast(p.stock < capOf(p) ? 'Kho còn ' + fmtN(p.stock) : 'Tối đa ' + capOf(p) + ' mỗi đơn', 1); }
  S.q[curP] = Math.max(1, n); buyView(p);
}
const MAIL_RE = /^[^@\s|,;]+@[^@\s|,;]+\.[^@\s|,;]{2,}$/;
function buyMail() { return S.mail != null ? S.mail : (ME && (ME.email || (/@/.test(ME.username) ? ME.username : ''))) || ''; }
function buyNow() { const p = shopOf(curP); if (!p || !S.me) return; if (p.need && !MAIL_RE.test(buyMail().trim())) { toast('Nhập email cần kích hoạt', 1); const i = $('#bqMail'); if (i) i.focus(); return; } const bt = $('#buyGo'); if (bt) { bt.disabled = true; bt.innerHTML = spin('#fff') + 'Đang xử lý'; } closeModalAfter = true; buy(p.id, qOf(p)); }
var closeModalAfter = false;
var _buy = buy;
buy = async function (id, q) { S.bought = 0; await _buy(id, q); if (closeModalAfter) { closeModalAfter = false; if (S.bought) closeModal('modalBuy'); } };
function buyTop(need) { closeModal('modalBuy'); go('topup'); const i = $('#tpAmt') || $('#tpIn'); if (i) { i.value = fmtN(Math.max(Math.ceil(need / 1000) * 1000, (WAL() || {}).min_topup || 10000)); i.dispatchEvent(new Event('input', { bubbles: true })); } }
renderBuy = function () { $('#hdrBalVal').textContent = fmt(S.me ? S.me.bal : 0); if ($('#modalBuy').classList.contains('open') && curP && shopOf(curP)) buyView(shopOf(curP)); };
pickProd = function (id) { go('shop'); openBuy(id); };

const CAT_IC = { 'AI': 'bolt', 'Giải trí': 'activity', 'Thiết kế & Video': 'edit', 'Văn phòng': 'file', 'Học tập': 'edit' };
function imgOf(p, big) { const h = catHue(p.cat); return p.img ? `<img src="${esc(p.img)}" alt="${esc(p.name)}" loading="lazy" onerror="this.replaceWith(phEl(${p.id}))">` : phHtml(p); }
function phHtml(p) { const h = catHue(p.cat), w = String(p.name).split(' ')[0]; return `<div class="ph" style="background:hsl(${h} 60% 95%);color:hsl(${h} 55% 38%)"><span class="ph-ic">${ic(CAT_IC[p.cat] || 'bag', 30)}</span><span class="ph-t">${esc(w)}</span></div>`; }
function phEl(id) { const d = document.createElement('div'); d.innerHTML = phHtml(shopOf(id)); return d.firstChild; }

pmark = function (p, s = 30) { return p && p.img ? `<img src="${esc(p.img)}" alt="" style="width:${s}px;height:${s}px;border-radius:7px;object-fit:cover;flex:none">` : ''; };

async function waitFor(id, q) {
  try { await API.post('/api/me/waitlist', { product_id: id, qty: q || 1 }); (S.waits = S.waits || []).push(id); toast('Sẽ báo qua email khi có hàng'); renderShop(); }
  catch (e) { toast(e.status === 401 ? 'Đăng nhập để nhận thông báo' : e.message, 1); }
}
async function loadWaits() { if (!S.me) return; try { S.waits = (await API.get('/api/me/waitlist')).products || []; } catch (e) { S.waits = []; } }
const _aw = applyMe; applyMe = function () { _aw(); if (S.me && !S.waits) loadWaits().then(() => renderShop()); };

