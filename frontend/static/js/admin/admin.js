'use strict';
function wbrMail(x) { return esc(x).replace(/([@._-])/g, '$1<wbr>'); }

var RECENT = [];
const ST_API = { DONE: 'completed', RUN: 'processing', FAIL: 'failed', PART: 'partial', REF: 'refunded' };
const ST_OPTS = [{ value: 'completed', label: 'Hoàn tất' }, { value: 'processing', label: 'Đang xử lý' }, { value: 'failed', label: 'Lỗi' }, { value: 'partial', label: 'Một phần' }, { value: 'refunded', label: 'Đã hoàn' }];
var PRICE_CACHE = {};

const pickRange0 = pickRange;
PRESETS.unshift(['all', 'Mọi lúc']);
pickRange = function (k, a, b) {
  NOW = Date.now();
  if (k === 'all') { RANGE = { key: 'all', label: 'Mọi lúc', from: 0, to: NOW }; $('#drpLbl').textContent = RANGE.label; $('#drpPop').classList.remove('open'); oPage = 1; renderPresets(); admShow(S.adm); return; }
  pickRange0(k, a, b);
};
function touchRange() { NOW = Date.now(); if (RANGE.key !== 'custom' && RANGE.key !== 'yesterday') RANGE.to = NOW; }

function tmFilter(rows, id, key) { const g = kit.drpVal(id); return g ? rows.filter(r => kit.inRange(r[key] || 0, g)) : rows; }
function tmMount(id, anchor, cb) {
  if ($('#' + id) || !$(anchor)) return; $(anchor).insertAdjacentHTML('beforebegin', kit.drp(id, cb)); const e = $('#' + id); if (e) e.classList.add('adm-drp');
}

admShow = async function (s) {
  S.adm = s; touchRange();
  $$('#admSeg button').forEach(b => b.classList.toggle('active', b.dataset.k === s));
  $$('.adm-sub').forEach(e => e.classList.toggle('active', e.id === 'adm-' + s));
  placeDrp(s);
  try { history.replaceState(null, '', '#admin/' + s); } catch (e) { }
  try {
    const bg = p => p.then(() => { if (S.tab === 'admin') renderAdmTabs(); }).catch(() => { });
    if (s === 'dash') { if (OV) renderDash(); bg(loadSuppliers()); await Promise.all([loadOverview(), loadRecent()]); if (S.adm === 'dash') renderDash(); }
    else if (s === 'orders') { if (!USERS.length) bg(loadUsers()); if (OQ && OQ.rows && OQ.rows.length) drawOrders(); bg(loadOverviewQuiet()); bg(loadSuppliers()); renderOrders(true); }
    else if (s === 'products') { await Promise.all([loadProducts(), loadSuppliers(), CFG.pricing && CFG.pricing.pct != null ? 0 : loadSettings(), loadOverviewQuiet()]); renderProducts(); }
    else if (s === 'users') { if (USERS.length) renderUsers(); bg(loadOverviewQuiet()); await loadUsers(); if (S.adm === 'users') renderUsers(); }
    else if (s === 'tx') { if (TX.length) renderTx(); bg(loadOverviewQuiet()); await loadTx(); if (S.adm === 'tx') renderTx(); }
    else if (s === 'cfg') { const b = JSON.stringify(CFG); await Promise.all([loadSettings(), loadSuppliers(), loadProducts()]); if (JSON.stringify(CFG) !== b || !$('#cfgMain .cfg-pane.on')) renderCfg(); }
  } catch (e) { toast(e.message, 1); }
  updateSupChips(); renderAdmTabs();
};
async function loadOverviewQuiet() { try { const a = RANGE_TABS.includes(S.adm) ? RANGE : { from: sod(Date.now()), to: Date.now() }; OV = await API.get('/api/admin/overview?' + qs({ from: secs(a.from), to: secs(a.to) })); } catch (e) { } }
async function loadRecent() {
  const d = await API.get('/api/admin/orders?' + qs({ from: secs(RANGE.from), to: secs(RANGE.to), size: 14, q: ($('#rtQ')?.value || '').trim(), status: ddVal('rtSt') })); RECENT = d.rows.map(aOrd);
}
async function refreshAdmin() { await admShow(S.adm); }
renderAdmTabs = function () {
  const t = OV ? OV.todo : {};
  const badge = { orders: (t.failed || 0) + (t.processing || 0), products: t.sup_err || 0, users: 0, tx: t.bank || 0 };
  $('#admSeg').innerHTML = ADM.map(([k, l, i]) => `<button class="adm-tab ${S.adm === k && S.tab === 'admin' ? 'active' : ''}" data-k="${k}" role="tab" onclick="admShow('${k}')">${ic(i)}${l}${badge[k] ? `<span class="tab-n tnum">${badge[k]}</span>` : ''}</button>`).join('');
};

const XL_MQ = matchMedia('(min-width: 1500px)');
const LG_MQ = matchMedia('(min-width: 901px)'), xlOff = c => !XL_MQ.matches && c.classList.contains('xl') || !LG_MQ.matches && c.classList.contains('lg'); LG_MQ.addEventListener('change', () => { const e = document.getElementById('uBody'); if (e) e._kp = null; if (S.adm === 'users') renderUsers(); });
function xlFit(body) { const tb = body && body.closest('table'); if (!tb) return; const row = tb.tHead && tb.tHead.rows[0]; if (row) { if (!row._xl) row._xl = [...row.children]; const on = row._xl.filter(c => !xlOff(c)); if (row.children.length !== on.length) row.replaceChildren(...on); } body.querySelectorAll('td.xl, td.lg').forEach(c => xlOff(c) && c.remove()); }
XL_MQ.addEventListener('change', () => { ['oBody', 'uBody', 'rtBody', 'xBody'].forEach(i => { const e = document.getElementById(i); if (e) e._kp = null; }); if (S.tab === 'admin') ({ dash: renderDash, orders: () => drawOrders(), users: () => renderUsers(), tx: () => renderTx() }[S.adm] || (() => { }))(); });
function sumRow(id, html) { const e = document.getElementById(id); if (!e) return; const h = e.closest('.card-hdr'); if (h) { e.className = 'kpi-row sum-row'; e.removeAttribute('style'); h.after(e); } if (e._h !== html) { e._h = html; e.innerHTML = html; } }
renderDash = function () {
  if (!OV) return;
  const c = OV.cur, p = OV.prev, days = OV.days_left == null ? 99 : OV.days_left;
  const k = kit.tile;
  const Sr = OV.series || [], was = p.revenue ? 'kỳ trước ' + short(p.revenue) : c.revenue ? '' : 'Chưa có đơn trong kỳ';
  $('#kpiRow').innerHTML =
    k('banknote', 'Doanh thu', fmt(c.revenue), deltaHtml(c.revenue, p.revenue), was, "go('admin','biz')", 'blue', Sr.map(x => x.rev)) +
    k('trending-up', 'Lãi gộp', fmt(c.profit), deltaHtml(c.profit, p.profit), c.revenue ? 'giữ lại ' + fmtPct(c.profit / c.revenue * 100) : 'Chưa có lãi trong kỳ', "go('admin','biz');setTimeout(()=>bizView('prod'),400)", c.profit < 0 ? 'red' : 'green', Sr.map(x => x.pro)) +
    k('file', 'Đơn đã giao', fmtN(c.orders), deltaHtml(c.orders, p.orders), c.fail ? c.fail + ' lỗi' : c.orders ? 'mỗi đơn ' + short(Math.round(c.revenue / c.orders)) : 'Chưa có đơn trong kỳ', "go('admin','orders')", 'violet', Sr.map(x => x.n)) +
    k('users', 'Khách mua', fmtN(c.buyers || 0), deltaHtml(c.buyers || 0, p.buyers || 0), c.newu ? c.newu + ' khách mới' : 'Không có khách mới', "go('admin','users')", 'teal') +
    k('wallet', 'Ví nguồn', fmt(OV.supplier_total), '', `${days < 99 ? 'Đủ mua khoảng ' + Math.floor(days) + ' ngày' : 'Xem từng nguồn'}`, 'srcWallets()', days < 3 ? 'red' : 'amber');
  renderChart(); renderSide(); renderRecent(true); holdBar();
};
renderChart = function () {
  const hourly = OV.hourly; let B = OV.series.map(x => { const t = x.t * 1000; return { t, l: hourly ? pad(new Date(t).getHours()) + 'h' : dmy(t), full: hourly ? hm(t) + ' - ' + hm(t + HOUR) + ' ' + dmy(t) : dmy(t), rev: x.rev, pro: x.pro }; });
  if (!B.length) { $('#chartWrap').innerHTML = `<div class="empty">Chưa có dữ liệu</div>`; return; }
  let slots = null; if (hourly) { slots = new Array(24).fill(null); B.forEach(b => { slots[new Date(b.t).getHours()] = b; }); }
  const wrap = $('#chartWrap'), W = Math.max(300, Math.round(wrap.clientWidth || 640)), H = 150, L = 40, R = 14, T = 12, Bt = 22, ph = H - T - Bt;
  const pts = slots ? slots.map((b, i) => b && { ...b, i }).filter(Boolean) : B.map((b, i) => ({ ...b, i }));
  const span = slots ? 24 : Math.max(1, B.length - 1), pw = W - L - R;
  const vals = pts.flatMap(x => [x.rev, x.pro]); const mx0 = Math.max(1, ...vals), mn0 = Math.min(0, ...vals);
  const mag = Math.pow(10, Math.floor(Math.log10(mx0))), mx = Math.ceil(mx0 / (mag / 2)) * (mag / 2), mn = mn0 < 0 ? -Math.ceil(-mn0 / (mag / 2)) * (mag / 2) : 0;
  const X = i => L + (span ? i / span : .5) * pw, Y = v => T + ph - (v - mn) / (mx - mn) * ph;
  const ln = k => pts.map((x, n) => (n ? 'L' : 'M') + X(x.i).toFixed(1) + ',' + Y(x[k]).toFixed(1)).join(' ');
  const area = pts.length > 1 ? `${ln('rev')} L${X(pts[pts.length - 1].i).toFixed(1)},${Y(0).toFixed(1)} L${X(pts[0].i).toFixed(1)},${Y(0).toFixed(1)} Z` : '';
  const ticks = !vals.some(v => v) ? [0] : [...new Set([mx, mx / 2, 0, ...(mn < 0 ? [mn] : [])])];
  const grid = ticks.map(v => `<line x1="${L}" y1="${Y(v).toFixed(1)}" x2="${W - R}" y2="${Y(v).toFixed(1)}" stroke="${v === 0 ? 'var(--border-strong)' : 'var(--border)'}"/><text x="${L - 7}" y="${(Y(v) + 3.5).toFixed(1)}" text-anchor="end" fill="var(--muted)" font-size="10.5" class="tnum">${v ? (v < 0 ? '-' : '') + short(Math.abs(v)) : '0'}</text>`).join('');
  const lab = slots ? [0, 3, 6, 9, 12, 15, 18, 21, 24].filter(h => W > 420 || h % 6 === 0).map(h => ({ i: h, l: pad(h) + 'h' })) : (() => { const st = Math.max(1, Math.ceil(B.length / (W > 420 ? 7 : 4))); return B.map((x, i) => i % st === 0 ? { i, l: x.l } : null).filter(Boolean); })();
  const xl = lab.map(x => `<text x="${X(x.i).toFixed(1)}" y="${H - 6}" text-anchor="${x.i === 0 && slots ? 'start' : x.i === (slots ? 24 : B.length - 1) ? 'end' : 'middle'}" fill="var(--muted)" font-size="10.5" class="tnum">${x.l}</text>`).join('');
  const dot = pts.length === 1 ? `<circle cx="${X(pts[0].i)}" cy="${Y(pts[0].rev)}" r="3" fill="var(--t-blue)"/>` : '';
  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" style="display:block" id="chSvg"><defs><linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="var(--t-blue)" stop-opacity=".2"/><stop offset="100%" stop-color="var(--t-blue)" stop-opacity="0"/></linearGradient></defs>${grid}${xl}${area ? `<path d="${area}" fill="url(#ag)"/>` : ''}<path d="${ln('rev')}" fill="none" stroke="var(--t-blue)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="${ln('pro')}" fill="none" stroke="var(--green)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>${dot}<line id="chV" x1="0" x2="0" y1="${T}" y2="${T + ph}" stroke="var(--border-strong)" stroke-dasharray="3 3" style="display:none"/><circle id="chD1" r="3.5" fill="var(--surface)" stroke="var(--t-blue)" stroke-width="2" style="display:none"/><circle id="chD2" r="3" fill="var(--surface)" stroke="var(--green)" stroke-width="2" style="display:none"/><rect x="${L}" y="0" width="${pw}" height="${H}" fill="transparent" id="chHit"/></svg><div class="chart-tip" id="chTip"></div>`;
  const hit = $('#chHit'), svg = $('#chSvg'), tip = $('#chTip');
  hit.addEventListener('mousemove', e => {
    const r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W, f = (px - L) / pw * span; let b = pts[0], dm = 1e9; pts.forEach(q => { const d = Math.abs(q.i - f); if (d < dm) { dm = d; b = q; } });
    $('#chV').setAttribute('x1', X(b.i)); $('#chV').setAttribute('x2', X(b.i)); $('#chV').style.display = ''; $('#chD1').setAttribute('cx', X(b.i)); $('#chD1').setAttribute('cy', Y(b.rev)); $('#chD2').setAttribute('cx', X(b.i)); $('#chD2').setAttribute('cy', Y(b.pro)); $('#chD1').style.display = $('#chD2').style.display = '';
    tip.innerHTML = `<div class="tl">${b.full}</div><div class="tr"><span><i style="background:var(--t-blue)"></i>Doanh thu</span><b class="tnum">${fmt(b.rev)}</b></div><div class="tr"><span><i style="background:#34d399"></i>Lãi</span><b class="tnum">${fmt(b.pro)}</b></div>`;
    const wr = wrap.getBoundingClientRect(); let lx = e.clientX - wr.left + 14; if (lx > wr.width - 170) lx = e.clientX - wr.left - 168; tip.style.left = lx + 'px'; tip.style.top = Math.max(0, e.clientY - wr.top - 30) + 'px'; tip.classList.add('show');
  });
  hit.addEventListener('mouseleave', () => { tip.classList.remove('show'); ['#chV', '#chD1', '#chD2'].forEach(q => $(q).style.display = 'none'); });
  if (!wrap._ro && window.ResizeObserver) { wrap._ro = new ResizeObserver(() => { const w = Math.round(wrap.clientWidth); if (w && Math.abs(w - (wrap._w || 0)) > 8) { wrap._w = w; if (typeof OV !== 'undefined' && OV) renderChart(); } }); wrap._ro.observe(wrap); }
  wrap._w = Math.round(wrap.clientWidth);
};
function holdBar() {
  const k = $('#kpiRow'); if (!k) return; let b = $('#holdBar'); const t = OV && OV.todo;
  if (!t || !t.hold) { if (b) b.remove(); return; }
  if (!b) { k.insertAdjacentHTML('beforebegin', '<button type="button" class="hd-bar" id="holdBar"></button>'); b = $('#holdBar'); }
  b.innerHTML = `${ic('wallet', 17)}<span><b>${t.hold} đơn đang chờ nạp ví nguồn</b><small class="tnum">Cần thêm ${fmt(t.hold_need)}</small></span><em>Xem${ic('chevron-right', 14)}</em>`;
  b.onclick = () => t.hold === 1 && t.hold_code ? openOrder(t.hold_code, true) : oGo('processing', 'month');
}
renderSide = function () {
  $$('#sideSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === S.side));
  if (!OV) return;
  if (S.side === 'todo') {
    const t = OV.todo;
    const items = [
      t.warranty && [t.warranty_unread ? 'err' : 'warn', 'headset', 'Yêu cầu hỗ trợ', 'Chờ xử lý' + (t.warranty_unread ? ', ' + t.warranty_unread + ' chưa đọc' : ''), t.warranty, "go('admin','sup')"],
      t.hold && ['err', 'wallet', 'Đơn chờ nạp ví nguồn', 'Nạp thêm ' + fmt(t.hold_need), t.hold, "oGo('processing','month')"],
      t.failed && ['err', 'alert', 'Đơn lỗi', '24 giờ', t.failed, "oGo('failed','month')"],
      t.sup_err && ['err', 'alert', 'Nguồn hàng lỗi', 'Kiểm tra kết nối', t.sup_err, "go('admin','products');pTab('cmp')"],
      (t.sup_low || (OV.days_left != null && OV.days_left < 3)) && ['err', 'wallet', 'Ví nguồn thấp', OV.days_left != null && OV.days_left < 99 ? '~' + Math.floor(OV.days_left) + ' ngày' : 'Dưới ngưỡng', t.sup_low || '', "go('admin','cfg');cfgGo('sup')"],
      t.processing && ['warn', 'clock', 'Đang xử lý', 'Chờ nguồn', t.processing, "oGo('processing','month')"],
      t.low_stock && ['warn', 'box', 'Sắp hết hàng', 'Tồn dưới 10', t.low_stock, "pGo('low')"],
      t.cost_up && ['warn', 'tag', 'Giá nhập tăng', 'Xem lại giá', t.cost_up, "pGo('')"],
      t.review && ['info', 'plus', 'Sản phẩm mới', 'Chờ duyệt', t.review, "pGo('new')"],
            t.bank && ['warn', 'bank', 'Giao dịch chưa khớp', 'Cần ghép tay', t.bank, "go('admin','tx')"]].filter(Boolean);
    const lv = { err: 'Khẩn', warn: 'Cần chú ý', info: 'Mới' }, row = x => `<button type="button" class="todo ${x[0]}" onclick="${x[5]}"><span class="tn tnum">${x[4] || '!'}</span><span class="tt"><b>${x[2]}</b><small>${x[3]}</small></span>${ic('chevR', 14)}</button>`;
    const grp = ['err', 'warn', 'info'].map(k => { const l = items.filter(x => x[0] === k); return l.length ? `<div class="td-g"><div class="td-h">${lv[k]}</div>${l.map(row).join('')}</div>` : ''; }).join('');
    const tb = $('#sideSeg button[data-v="todo"]'); if (tb) tb.innerHTML = `Cần xử lý${items.length ? `<span class="ut-n tnum">${items.length}</span>` : ''}`;
    $('#sideBody').innerHTML = items.length ? grp : `<div class="empty" style="padding:28px 12px">Không có việc cần xử lý</div>`;
  } else {
    const top = OV.top || [], mx = Math.max(1, ...top.map(x => Math.abs(x.pro || 0)));
    $('#sideBody').innerHTML = top.length ? top.map((x, i) => `<div class="rank"><span class="rn tnum">${i + 1}</span><span class="rk-lg">${(() => { try { return window.pfLogo(window.pfOf({ name: x.product_name }), 26); } catch (e) { return ''; } })()}</span><div class="rk-b"><div class="rk-t"><b class="ellip">${esc(x.product_name)}</b><span class="tnum rk-v" style="color:${(x.pro || 0) < 0 ? 'var(--red)' : 'var(--green)'}">${short(x.pro || 0)}</span></div></div></div>`).join('') : `<div class="empty" style="padding:28px 12px">Chưa có đơn trong kỳ</div>`;
  }
};
var rtT = null;
renderRecent = function (noFetch) {
  const draw = () => { kit.patch($('#rtBody'), RECENT.length ? RECENT.map(o => `<tr class="clickable" onclick="openOrder('${o.id}')"><td class="tnum muted nowrap" data-tip="${dt(o.ts)}">${rel(o.ts)}</td><td><span class="cell-link">${kit.code(o.id)}</span></td><td><button class="cell-link us-b" onclick="event.stopPropagation();userOpen('${esc(o.user)}')">${kit.user(o.upic, o.user, o.uname)}</button></td><td>${kit.prod(o.pid, o.pname, o.qty)}</td><td class="xl num tnum">${o.qty}</td><td class="xl">${o.src ? `<span class="src-c">${o.srcs.map(i => kit.src(i, 20)).join('')}<span class="ellip">${esc(o.src)}</span></span>` : '—'}</td><td class="xl">${kit.via(o.via)}</td><td class="xl num tnum">${o.costTotal ? fmt(o.costTotal) : '—'}</td><td class="num tnum">${fmt(o.total)}</td>${kit.lai(profitOf(o))}<td>${dlvHtml(o)}</td></tr>`).join('') : emptyRow(11, 'Không có đơn')); xlFit($('#rtBody')); };
  if (noFetch === true) { draw(); return; }
  clearTimeout(rtT); rtT = setTimeout(async () => { try { await loadRecent(); draw(); } catch (e) { } }, 180);
};
oGo = function (st, rng) { go('admin', 'orders'); ['oUser', 'oSt'].forEach(i => ddSet(i, '')); $('#oQ').value = ''; ddSet('oSt', st); if (rng) pickRange(rng); else { oPage = 1; renderOrders(); } };
window.userOpen = async function (n) {
  if (!USERS.length) await loadUsers(); const u = USERS.find(x => x.name === n); if (!u) { toast('Không thấy khách ' + n, 1); return; }
  userInfo(u.id);
};
userGo = function (n) { go('admin', 'orders'); ['oSt'].forEach(i => ddSet(i, '')); ddSet('oUser', n); pickRange('30d'); };

var otT = null, oLast = null;
renderOrders = function (now) { clearTimeout(otT); otT = setTimeout(doOrders, now === true ? 0 : 180); };
async function doOrders() {
  touchRange(); let q; try { q = await loadOrders(); } catch (e) { toast(e.message, 1); return; } if (!q) return;
  drawOrders();
}
function drawOrders() {
  const q = OQ, rows = q.rows, tot = q.total;
  const Ln = q.line || {}, run = q.counts.processing || 0, bad = (q.counts.failed || 0) + (q.counts.partial || 0);
  sumRow('oSum', kit.tile('file', 'Đơn', fmtN(tot), '', [run && run + ' đang xử lý', bad && bad + ' lỗi'].filter(Boolean).join(', ') || (tot ? 'Đã giao đủ' : 'Chưa có đơn'), '', 'violet', Ln.n) + kit.tile('banknote', 'Doanh thu', fmt(q.rev), '', tot ? 'Mỗi đơn ' + fmt(Math.round(q.rev / tot)) : 'Chưa có doanh thu', '', 'blue', Ln.rev) + kit.tile('trending-up', 'Lãi', fmt(q.pro), '', q.rev ? 'Giữ lại ' + fmtPct(q.pro / q.rev * 100) + ' doanh thu' : 'Chưa có lãi', '', q.pro < 0 ? 'red' : 'green', Ln.pro)
    + kit.tile('users', 'Khách mua', fmtN(q.buyers), '', q.buyers ? 'Mỗi khách ' + fmt(Math.round(q.rev / q.buyers)) : 'Chưa có khách mua', '', 'teal') + kit.tile('rotate-ccw', 'Đã hoàn tiền', fmt(q.refund), '', q.refunds ? fmtN(q.refunds) + ' đơn, ' + fmtPct(100 * q.refunds / Math.max(1, tot)) + ' số đơn' : 'Không có đơn hoàn', '', q.refund ? 'amber' : 'grey'));
  renderChips('oChips', [{ on: ddVal('oUser'), l: ddVal('oUser'), clr: "ddSet('oUser','');oPage=1;renderOrders()" }, { on: ddVal('oSt'), l: DD.oSt.options.find(o => o.value === ddVal('oSt'))?.label, clr: "ddSet('oSt','');oPage=1;renderOrders()" }, { on: $('#oQ').value.trim(), l: '“' + $('#oQ').value.trim() + '”', clr: "$('#oQ').value='';oPage=1;renderOrders()" }], 'o');
  kit.patch($('#oBody'), rows.length ? rows.map(o => `<tr class="clickable ${oSel.has(o.id) ? 'selected' : ''}" onclick="openOrder('${o.id}')">
    <td class="chk" onclick="event.stopPropagation()"><input type="checkbox" class="cb" ${oSel.has(o.id) ? 'checked' : ''} onchange="selRow('o','${o.id}',this.checked)" aria-label="Chọn đơn"></td>
    <td class="tnum muted nowrap" data-tip="${dt(o.ts)}">${rel(o.ts)}</td>
    <td class="nowrap"><span class="cell-link">${kit.code(o.id)}</span> <button class="icon-btn" onclick="event.stopPropagation();copyTxt('${o.id}')" data-tip="Sao chép" aria-label="Sao chép">${ic('copy', 13)}</button></td>
    <td><button class="cell-link us-b" onclick="event.stopPropagation();userOpen('${esc(o.user)}')">${kit.user(o.upic, o.user, o.uname)}</button></td>
    <td>${kit.prod(o.pid, o.pname, o.qty)}</td>
    <td class="xl num tnum">${o.qty}</td><td class="xl">${o.src ? `<span class="src-c">${o.srcs.map(i => kit.src(i, 20)).join('')}<span class="ellip">${esc(o.src)}</span></span>` : '—'}</td><td class="xl">${kit.via(o.via)}</td><td class="xl num tnum">${o.costTotal ? fmt(o.costTotal) : '—'}</td>
    <td class="num tnum">${fmt(o.total)}</td>${kit.lai(profitOf(o))}
    <td>${dlvHtml(o)}</td>
    <td class="w38" onclick="event.stopPropagation()"><button class="icon-btn" onclick="orderMenu(event,'${o.id}')" aria-label="Thao tác">${ic('more', 15)}</button></td></tr>`).join('')
    : emptyRow(13, 'Không có đơn', `<button class="btn btn-ghost btn-sm" onclick="clearAll('o');pickRange('30d')">Mở rộng 30 ngày</button>`)); xlFit($('#oBody'));
  $('#oFoot').innerHTML = '';
  const all = $('#oAll'); all.checked = rows.length && rows.every(o => oSel.has(o.id)); all.onchange = () => { rows.forEach(o => all.checked ? oSel.add(o.id) : oSel.delete(o.id)); drawOrders(); };
  pager('oPager', 'oSizeDd', oPage, oSize, tot, p => { oPage = p; renderOrders(); }, s => { oSize = +s; oPage = 1; renderOrders(); }); bulkBar('o');
}
clearAll = function (k) { if (k === 'o') { ['oUser', 'oSt'].forEach(i => ddSet(i, '')); $('#oQ').value = ''; oPage = 1; renderOrders(); } else { ['pCat', 'pStk'].forEach(i => ddSet(i, '')); $('#pQ').value = ''; pPage = 1; renderProducts(); } };
selRow = function (k, id, on) { const s = k === 'o' ? oSel : pSel; on ? s.add(id) : s.delete(id); k === 'o' ? drawOrders() : drawProducts(); };
bulkBar = function (k) {
  const s = k === 'o' ? oSel : pSel, el = $('#' + k + 'Bulk'); el.classList.toggle('show', s.size > 0);
  el.innerHTML = k === 'o' ? `<span class="tnum">${s.size} chọn</span><button onclick="exportCsv('orders',true)">${ic('download', 12)}Xuất</button><button onclick="oSel.clear();drawOrders()" aria-label="Bỏ chọn">${ic('x', 12)}</button>` :
    `<span class="tnum">${s.size} chọn</span><button onclick="bulkOpen()">${ic('percent', 12)}Chỉnh lãi</button><button onclick="bulkShow(true)">${ic('eye', 12)}Hiện</button><button onclick="bulkShow(false)">${ic('eyeoff', 12)}Ẩn</button>${s.size > 1 ? `<button onclick="prodMergeSel()">${ic('link', 12)}Gộp</button>` : ''}<button onclick="prodDel([...pSel])">${ic('trash-2', 12)}Xóa</button><button onclick="pSel.clear();drawProducts()" aria-label="Bỏ chọn">${ic('x', 12)}</button>`;
};
orderMenu = function (e, id) {
  const o = OQ.rows.find(x => x.id === id);
  rowMenu(e, [{ i: 'eye', l: 'Xem', f: () => openOrder(id) }, { i: 'copy', l: 'Sao chép mã', f: () => copyTxt(id) }, ...(o.st === 'RUN' ? [{ i: 'sync', l: 'Thử lại', f: async () => { try { await API.post('/api/admin/orders/' + id + '/retry'); 0; refreshAdmin(); } catch (er) { toast(er.message, 1); } } }] : []), ...(o.st !== 'RUN' ? ['hr', { i: 'msg', l: 'Hỗ trợ', f: () => supAdm(id) }] : [])]);
};

exportCsv = async function (k, sel) {
  let rows;
  if (k === 'orders') {
    let l = OQ.rows;
    if (sel) l = l.filter(o => oSel.has(o.id));
    else if (OQ.total > OQ.rows.length) { l = []; try { for (let p = 1; p <= 20 && l.length < OQ.total; p++) { const d = await API.get('/api/admin/orders?' + qs({ from: secs(RANGE.from), to: secs(RANGE.to), q: ($('#oQ').value || '').trim(), user: ddVal('oUser'), status: ddVal('oSt'), page: p, size: 200 })); l = l.concat(d.rows.map(aOrd)); if (d.rows.length < 200) break; } } catch (e) { toast(e.message, 1); return; } }
    rows = [['Thoi gian', 'Ma don', 'Khach', 'San pham', 'SL', 'Tong', 'Lai', 'Giao hang'], ...l.map(o => [dt(o.ts), o.id, o.user, o.pname, o.qty, o.total, profitOf(o), DLV[o.st][1]])];
  } else rows = [['Thoi gian', 'Ma GD', 'Cong', 'So tien', 'Noi dung'], ...TX.map(x => [dt(x.ts), x.id, x.gate, x.amt, x.txt])];
  const csv = '﻿' + rows.map(r => r.map(v => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\n'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' })); a.download = `${k}-${dmy(RANGE.from).replace('/', '')}-${dmy(RANGE.to).replace('/', '')}.csv`; a.click(); toast('Đã xuất ' + (rows.length - 1) + ' dòng');
};

const retailOf = p => p.rprice;
getProducts = function () {
  let l = PRODUCTS.filter(p => !p.archived).map(p => ({ ...p, _price: p.rprice || 0, _m: p.rprice ? (p.rprice - p.cost) / p.rprice * 100 : 0 }));
  const sv = ddVal('pStk'); l = filterRows(l, $('#pQ')?.value, ['name', 'sku', 'cat'], { cat: ddVal('pCat') });
  if (sv === 'in') l = l.filter(p => p.stock >= 10 && !p.gone); else if (sv === 'low') l = l.filter(p => p.stock > 0 && p.stock < 10); else if (sv === 'out') l = l.filter(p => p.stock <= 0); else if (sv === 'hide') l = l.filter(p => !p.show && !p.isNew); else if (sv === 'new') l = l.filter(p => p.isNew || p.gone);
  const s = ddVal('pSort'); const f = { name: (a, b) => a.name.localeCompare(b.name, 'vi'), m: (a, b) => b._m - a._m, pa: (a, b) => a._price - b._price, pd: (a, b) => b._price - a._price, stk: (a, b) => a.stock - b.stock, sold: (a, b) => b.sold - a.sold }[s]; if (f) l = [...l].sort(f);
  return l;
};
window.P_TAB = 'my';
window.pTab = function (k) {
  P_TAB = k; const c = $('#adm-products .card'); if (!c) return; c.classList.toggle('p-kho-on', k !== 'my');
  $$('#pTabs button').forEach(b => b.classList.toggle('on', b.dataset.k === k));
  const sb = $('#btnSupPop'); if (sb) sb.classList.toggle('on', k !== 'my');
  const h = $('#pKho'); if (h) h.hidden = k === 'my';
  if (k !== 'my' && window.khGroup) khGroup(k === 'led' ? 'led' : 'cmp');
  if (window.slideRefresh) slideRefresh();
};
renderProducts = function () {
  drawProducts(); const t = $('#adm-products .adm-tools');
  if (t && !$('#btnSupPop')) t.insertAdjacentHTML('beforeend', `<button type="button" class="icon-btn" id="btnSupPop" onclick="supPop()" data-tip="Nguồn và so sánh giá" aria-label="Nguồn hàng">${ic('building-2', 16)}</button>`);
  const c = $('#adm-products .card'), hd = c && c.querySelector('.card-hdr');
  if (hd && !$('#pTabs')) { hd.insertAdjacentHTML('afterend', `<div class="utabs" id="pTabs"><button type="button" data-k="my" class="on" onclick="pTab('my')">${ic('shopping-bag', 14)}<span>Sản phẩm của tôi</span></button><button type="button" data-k="cmp" onclick="pTab('cmp')">${ic('layers', 14)}<span>Nguồn và so sánh giá</span></button><button type="button" data-k="led" onclick="pTab('led')">${ic('archive', 14)}<span>Kho thủ công và sổ tài khoản</span></button></div><div id="pKho" hidden></div>`); pTab(P_TAB); }
};
TSORT.hooks.push({ match: t => !!t.querySelector('#pBody'), run: (txt, dir) => { const k = { 'Sản phẩm': 'name', 'Giá bán': dir > 0 ? 'pa' : 'pd', 'Tồn': 'stk' }[txt]; if (!k) return false; ddSet('pSort', k); drawProducts(); return true; } });
const srcLine = (s, hd) => hd ? `<div class="sl hd"><span>Nguồn hàng</span><span>Vốn</span></div>` : `<div class="sl ${s.usable ? '' : 'off'}"><span class="ellip" data-tip="${esc(s.title || s.code)}">${esc(s.sup_name)}</span><span class="tnum">${fmt(s.cost)}</span></div>`;
document.addEventListener('scroll', function (e) { const w = e.target; if (!w || !w.closest || !w.classList || !w.classList.contains('tbl-wrap') || !w.closest('#adm-products')) return; if (w.scrollTop + w.clientHeight > w.scrollHeight - 200 && window.pCap < getProducts().length) { window.pCap += 60; drawProducts(); } }, true);
function drawProducts() {
  if (!$('#pSrcTh')) { const th = $('#pAll').closest('th'); th.nextElementSibling.insertAdjacentHTML('afterend', `<th id="pSrcTh" style="min-width:150px">Nguồn rẻ nhất</th>`); }
  const l = getProducts(), tot = l.length; { const fk = ($('#pQ') || {}).value + '|' + ddVal('pCat') + '|' + ddVal('pStk') + '|' + ddVal('pSort'); if (!window.pCap || window.pFk !== fk) { window.pCap = 60; window.pFk = fk; } } const rows = l.slice(0, window.pCap), c = CFG.pricing || {};
  $('#pSum').textContent = `${tot} sản phẩm`;
  $('#ruleStrip').innerHTML = `<button class="btn btn-ghost btn-sm rule-chip" onclick="openRules()" data-tip="Chỉnh quy tắc tính giá bán tự động" aria-label="Quy tắc giá">${ic('wand-sparkles', 14)}<span>Quy tắc giá</span><span class="muted tnum">lãi ${c.pct}%, làm tròn ${short(c.step)}</span></button>`;
  renderChips('pChips', [{ on: ddVal('pCat'), l: ddVal('pCat'), clr: "ddSet('pCat','');pPage=1;renderProducts()" }, { on: ddVal('pStk'), l: DD.pStk.options.find(o => o.value === ddVal('pStk'))?.label, clr: "ddSet('pStk','');pPage=1;renderProducts()" }, { on: $('#pQ').value.trim(), l: '“' + $('#pQ').value.trim() + '”', clr: "$('#pQ').value='';pPage=1;renderProducts()" }], 'p');
  $('#pBody').innerHTML = rows.length ? rows.map(p => {
    const pr = p._price, pro = pr - p.cost, dc = p.cost - p.prev, fl = FLASH.has(p.id) ? 'flash' : '', stc = stockCls(p.stock);
    const own = (p.pct != null || p.fixed || false) ? `<span class="bdg bdg-own" data-tip="Giá riêng">${ic('edit', 10)}Riêng</span>` : '';
    return `<tr class="clickable ${p.gone ? 'is-gone' : ''} ${pSel.has(p.id) ? 'selected' : ''}" onclick="openProduct(${p.id})">
    <td class="chk keep" onclick="event.stopPropagation()"><input type="checkbox" class="cb" ${pSel.has(p.id) ? 'checked' : ''} onchange="selRow('p',${p.id},this.checked)" aria-label="Chọn"></td>
    <td><div class="pcell">${window.khLg ? khLg(p.name) : pmark(p)}<div style="min-width:0"><div class="pname ellip">${esc(p.name)}${p.isNew ? ' <span class="bdg bdg-new">Mới</span>' : ''}${p.gone ? ' <span class="bdg bdg-err">Hết nguồn</span>' : ''}</div><div class="psub tnum ellip">${esc(p.sku)}</div></div></div></td>
    <td class="srcs">${p.sources.length ? (() => { const u = p.sources.filter(x => x.usable), best = (u.length ? u : p.sources).slice().sort((x, y) => x.cost - y.cost)[0]; return `<div class="sl"><span class="ellip" data-tip="${esc(p.sources.map(x => x.sup_name + ' ' + fmt(x.cost)).join(', '))}">${esc(best.sup_name)}</span><span class="tnum">${fmt(best.cost)}</span>${p.sources.length > 1 ? `<span class="muted tnum">+${p.sources.length - 1} dự phòng</span>` : ''}${dc ? `<span class="delta ${dc > 0 ? 'down' : 'up'}" data-tip="Giá nhập đổi so với trước">${ic(dc > 0 ? 'arrUp' : 'arrDn', 10)}${fmtN(Math.abs(dc))}</span>` : ''}</div>`; })() : '<span class="muted">—</span>'}</td>
    <td class="num tnum ${fl}"><b>${pr ? fmt(pr) : '—'}</b> ${own}</td>
    <td class="keep" onclick="event.stopPropagation()"><button type="button" class="stk stk-btn ${stc} ${fl}" onclick="stockOpen(${p.id})" data-tip="Xem tồn theo nguồn và đơn đã bán" aria-label="Xem tồn theo nguồn"><b class="tnum">${p.stock}</b></button></td>
    <td class="keep" onclick="event.stopPropagation()"><span class="switch ${p.show ? 'on' : ''} ${p.gone || p.isNew ? 'dis' : ''}" role="switch" tabindex="0" aria-checked="${p.show}" aria-label="Hiện sản phẩm" onclick="toggleShow(${p.id})" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();toggleShow(${p.id})}"></span></td>
    <td class="keep w38" onclick="event.stopPropagation()"><button class="icon-btn" onclick="productMenu(event,${p.id})" aria-label="Thao tác">${ic('more', 15)}</button></td></tr>`;
  }).join('') : emptyRow(8, 'Không có sản phẩm', `<button class="btn btn-ghost btn-sm" onclick="clearAll('p')">Xóa lọc</button>`);
  FLASH = new Set();
  const all = $('#pAll'); all.checked = rows.length && rows.every(p => pSel.has(p.id)); all.onchange = () => { rows.forEach(p => all.checked ? pSel.add(p.id) : pSel.delete(p.id)); drawProducts(); };
  $('#pPager').innerHTML = ''; bulkBar('p'); renderAdmTabs();
}
pGo = function (v) { go('admin', 'products'); ddSet('pStk', v); pPage = 1; };
productMenu = function (e, id) {
  const p = pOf(id);
  rowMenu(e, [{ i: 'edit', l: 'Sửa giá', f: () => openProduct(id) }, { i: 'box', l: 'Tồn kho và đã bán', f: () => stockOpen(id) }, { i: 'trend', l: 'Xem kinh doanh', f: () => bizFor('prod', (pOf(id) || {}).name || '') }, ...(!p.isNew && !p.gone ? [{ i: p.show ? 'eyeoff' : 'eye', l: p.show ? 'Ẩn' : 'Hiện', f: () => toggleShow(id) }] : []), ...(p.isNew ? ['hr', { i: 'check', l: 'Duyệt', f: () => approve(id) }] : []), 'hr', { i: 'plus', l: 'Nhập kho thủ công', f: () => prodStock(id) }, { i: 'link', l: 'Gộp vào sản phẩm khác', f: () => mergeOpen(id) }, 'hr', { i: 'trash', l: 'Xóa sản phẩm', f: () => prodDel([id]) }]);
};
async function putProduct(id, body, msg) { try { await API.put('/api/admin/products/' + id, body); await loadProducts(); FLASH.add(id); drawProducts(); loadShop().then(() => { if (S.tab === 'shop') renderShop(); }); if (msg) toast(msg); return true; } catch (e) { toast(e.message, 1); return false; } }
toggleShow = function (id, after) {
  const p = pOf(id); if (!p || p.gone || p.isNew) return;
  const go_ = async () => {
    const was = p.show, tr = document.querySelector(`#pBody tr[onclick="openProduct(${id})"]`), sw = tr && tr.querySelector('.switch'), paint = () => { if (sw) { sw.classList.toggle('on', !!p.show); sw.setAttribute('aria-checked', !!p.show); } };
    p.show = was ? 0 : 1; paint();
    try { await API.put('/api/admin/products/' + id, { enabled: p.show }); toast(p.show ? 'Đã hiện' : 'Đã ẩn'); loadShop().then(() => { if (S.tab === 'shop') renderShop(); }).catch(() => { }); after && after(); }
    catch (e) { p.show = was; paint(); toast(e.message, 1); }
  };
  if (p.show && p.stock > 0) { confirmBox({ title: 'Ẩn sản phẩm', body: `${p.name} sẽ ngừng bán ngay.`, ok: 'Ẩn', onOk: go_ }); return; }
  go_();
};
approve = async function (id) { const p = pOf(id); try { await API.post('/api/admin/products/' + id + '/approve'); await loadProducts(); drawProducts(); await loadOverviewQuiet(); renderAdmTabs(); loadShop(); toast('Đã duyệt ' + p.name); } catch (e) { toast(e.message, 1); } };
bulkShow = async function (on) { try { await API.post('/api/admin/products/bulk', { ids: [...pSel], action: on ? 'show' : 'hide' }); toast(on ? 'Đã hiện' : 'Đã ẩn'); pSel.clear(); await loadProducts(); drawProducts(); loadShop(); } catch (e) { toast(e.message, 1); } };
bulkOpen = function () { $('#bkTitle').textContent = 'Chỉnh lãi, ' + pSel.size + ' sản phẩm'; bkMode = 'set'; $('#bkVal').value = CFG.pricing.pct; $$('#bkSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === 'set')); $('#bkRow').style.display = ''; openModal('modalBulk'); };
bulkApply = async function () {
  const v = +$('#bkVal').value || 0, ids = [...pSel];
  try {
    if (bkMode === 'reset') await API.post('/api/admin/products/bulk', { ids, action: 'rule' });
    else if (bkMode === 'set') await API.post('/api/admin/products/bulk', { ids, action: 'pct', value: v, who: 'retail' });
    else { const g = {}; ids.forEach(id => { const p = pOf(id), np = (p.pct ?? rulePctOf(p, 'retail')) + v; (g[np] = g[np] || []).push(id); }); await Promise.all(Object.entries(g).map(([np, l]) => API.post('/api/admin/products/bulk', { ids: l, action: 'pct', value: +np, who: 'retail' }))); }
    ids.forEach(i => FLASH.add(i)); closeModal('modalBulk'); toast('Đã cập nhật ' + ids.length + ' sản phẩm'); pSel.clear(); await loadProducts(); drawProducts(); loadShop();
  } catch (e) { toast(e.message, 1); }
};
syncNow = async function () {
  const b = $('#btnSync'); if (b.disabled) return; b.disabled = true; b.innerHTML = `<div class="spinner" style="width:12px;height:12px;border-width:2px"></div>Đang lấy`;
  try { const act = SUPS.filter(s => s.enabled); if (!act.length) { toast('Chưa bật nguồn hàng nào', 1); } else { await Promise.all(act.map(s => API.post('/api/admin/suppliers/' + s.id + '/sync'))); await Promise.all([loadProducts(), loadSuppliers()]); FLASH = new Set(PRODUCTS.filter(p => p.cost !== p.prev).map(p => p.id)); drawProducts(); updateSupChips(); 0; } }
  catch (e) { toast(e.message, 1); } finally { b.disabled = false; b.innerHTML = `${ic('sync', 13)}Đồng bộ`; }
};
function mergeOpen(id) {
  const p = pOf(id), o = PRODUCTS.filter(x => x.id !== id && !x.archived);
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:14px"><label>Gộp vào</label><div class="c-dd full left" id="mgDd"></div></div>`;
  ddInit('mgDd', o.map(x => ({ value: String(x.id), label: x.name })), String(o[0]?.id || '')); DD.mgDd.filter = false; ddRender('mgDd');
  confirmBox({ title: 'Gộp sản phẩm', body: `Mọi nguồn của ${p.name} chuyển sang sản phẩm đích.`, ok: 'Gộp', keepExtra: true, onOk: async () => { try { await API.post('/api/admin/products/' + id + '/merge', { into: +ddVal('mgDd') }); 0; closeDrawer(); await loadProducts(); drawProducts(); loadShop(); } catch (e) { toast(e.message, 1); } } });
}

rnd = function (v, mode, step) { step = Math.max(1, +step || 1); const q = v / step; if (mode === 'nine') { const tail = Math.floor(step / 10); return Math.ceil((v + tail) / step - 1e-9) * step - tail; } return (mode === 'up' ? Math.ceil(q - 1e-9) : mode === 'down' ? Math.floor(q + 1e-9) : Math.floor(q + .5)) * step; };
calcSteps = function (cost, pct, c, who) { const raw = cost * (1 + pct / 100); const mp = c.minProfit; let v = rnd(raw, c.mode, c.step), floored = false; if (v - cost < mp) { v = rnd(cost + mp, c.mode === 'nine' ? 'nine' : 'up', c.step); floored = true; } return { raw, price: v, floored }; };
function rulePctOf(p, who, c) { c = c || CFG.pricing; const v = c.cats[p.cat]; return v != null && v !== '' ? +v : +c.pct; }
function priceFor(p, c, who) {
  const fx = p.fixed; if (fx) return fx; if (!p.cost) return null;
  const own = p.pct; const pct = own != null ? +own : rulePctOf(p, who, c);
  let pr = calcSteps(p.cost, pct, c, who).price;
  return pr;
}
calcPrice = (p, c) => priceFor(p, c || CFG.pricing, 'retail');
ruleOf = function (p, c) { if (p.fixed) return { kind: 'fixed' }; if (p.pct != null) return { kind: 'own', pct: p.pct }; const cp = c.cats[p.cat]; if (cp != null && cp !== '') return { kind: 'cat', pct: +cp }; return { kind: 'def', pct: +c.pct }; };

var PE = null;
openProduct = function (id) {
  const p = pOf(id); if (!p) return;
  PE = { id, who: 'retail', retail: { mode: p.fixed ? 'fixed' : p.pct != null ? 'pct' : 'rule', pct: p.pct ?? rulePctOf(p, 'retail'), fixed: p.fixed || p.rprice || 0 },
    src: p.sources.map(s => ({ ps_id: s.ps_id, priority: s.priority, enabled: !!s.enabled })), show: p.show, name: p.name, cat: p.cat, war: p.war || 0, maxq: p.maxq, img: p.img || '', icon: p.icon || '', desc: p.desc || '' };
  const html = dwHdr(`${pmark(p, 26)}<span class="ellip">${esc(p.name)}</span>`) + `<div class="dw-body">
    ${p.isNew ? `<div class="impact" style="background:var(--brand-soft);border-color:rgba(224,78,8,.25)"><span class="il" style="color:var(--brand)">${ic('plus')}Mới từ nguồn hàng</span><button class="btn btn-primary btn-sm" style="width:auto" onclick="approve(${id});closeDrawer()">${ic('check', 13)}Duyệt</button></div>` : ''}
    ${p.gone ? `<div class="impact" style="background:var(--red-soft);border-color:transparent"><span class="il" style="color:var(--red)">${ic('alert')}Không còn nguồn khả dụng</span></div>` : ''}
    <div class="dw-sec pe-main"><h4>Thông tin</h4>
      <div class="pm-l"><div id="peImgBox" onclick="$('#peFile').click()"></div><span id="peImgAct" class="pm-act"></span><input type="file" id="peFile" accept="image/png,image/jpeg,image/webp" style="display:none" onchange="peUpload(this)">
        <div class="pm-ico"><span>Biểu tượng thẻ</span><button type="button" class="icon-btn pe-icbtn" onclick="peIcon()" data-tip="Chọn biểu tượng" aria-label="Chọn biểu tượng"><span id="peIcoV" style="display:inline-flex"></span></button><span id="peIcoAct"></span></div></div>
      <div class="pm-r">
        <div class="fg"><label>Tên hiển thị</label><input class="inp no-ico" id="peName" value="${esc(p.name)}" oninput="PE.name=this.value"></div>
        <div class="fg"><label>Giá bán</label><div id="peIn"></div></div>
        <div class="pm-2"><div class="fg"><label>Bảo hành</label><div class="c-dd full left" id="peWar"></div></div></div>
        <div class="fg pm-d"><label>Mô tả</label><textarea class="inp no-ico" oninput="PE.desc=this.value">${esc(p.desc || '')}</textarea></div>
      </div>
    </div>
    <div class="dw-sec"><h4>Nguồn hàng<span class="tnum muted" style="font-weight:500">${p.sources.length}</span></h4>
      ${p.sources.length > 1 ? (() => { const t = p.sources.reduce((a, s) => ({ sold: a.sold + (s.sold || 0), rev: a.rev + (s.rev || 0), profit: a.profit + (s.profit || 0) }), { sold: 0, rev: 0, profit: 0 }); return `<div class="src-sum tnum"><span>Tổng bán <b>${t.sold}</b></span><span>Doanh thu <b>${fmt(t.rev)}</b></span><span>Lãi <b style="color:var(--green)">${sgn(t.profit)}</b></span></div>`; })() : ''}
      ${p.sources.length ? `<table class="tbl-mini" id="peSrcT"><thead><tr><th>Nguồn hàng</th><th class="num">Vốn</th><th class="num">Tồn</th><th style="width:76px"><button type="button" class="bz-q" data-help="Thứ tự từ trên xuống là thứ tự mua: nguồn đứng trên được mua trước." aria-label="Giải thích thứ tự">${ic('circle-question-mark', 12)}</button></th><th style="width:44px">Bật</th></tr></thead><tbody>${p.sources.map((s, i) => `<tr class="${s.usable ? '' : 'muted'}"><td><div style="font-weight:500">${esc(s.sup_name)}</div><div class="muted tnum" style="font-size:12px">${esc(s.code)}${s.title ? ', ' + esc(s.title) : ''}${!s.present ? ', đã gỡ' : ''}${s.sup_status === 'err' ? ', lỗi' : ''}</div><div class="src-st tnum">Bán ${s.sold || 0}, thu ${fmt(s.rev || 0)}, lãi <b style="color:${(s.profit || 0) < 0 ? 'var(--red)' : 'var(--green)'}">${sgn(s.profit || 0)}</b>${s.sold30 ? `, 30 ngày ${s.sold30}` : ''}</div></td><td class="num tnum">${fmt(s.cost)}${s.cost !== s.prev_cost ? `<div><span class="delta ${s.cost > s.prev_cost ? 'down' : 'up'}">${fmtN(Math.abs(s.cost - s.prev_cost))}</span></div>` : ''}</td><td class="num tnum">${s.stock}</td><td class="pe-mv"><button type="button" class="icon-btn" onclick="peMove(${i},-1)" ${i === 0 ? 'disabled' : ''} data-tip="Mua trước" aria-label="Lên">${ic('arrow-up', 14)}</button><button type="button" class="icon-btn" onclick="peMove(${i},1)" ${i === p.sources.length - 1 ? 'disabled' : ''} data-tip="Mua sau" aria-label="Xuống">${ic('arrow-down', 14)}</button></td><td><span class="switch ${s.enabled ? 'on' : ''}" role="switch" tabindex="0" onclick="this.classList.toggle('on');PE.src[${i}].enabled=this.classList.contains('on')"></span></td></tr>`).join('')}</tbody></table>
      ${p.sources.length > 1 ? `<div style="display:flex;gap:6px;flex-wrap:wrap">${p.sources.map(s => `<button class="btn btn-ghost btn-sm" onclick="splitSrc(${id},${s.ps_id})">${ic('undo', 12)}Tách ${esc(s.sup_name)}</button>`).join('')}</div>` : ''}` : `<div class="muted" style="font-size:13px">Chưa có nguồn</div>`}
    </div>
  </div><div class="dw-foot">${kit.actions("closeDrawer()", "peSave()")}</div>`;
  openDrawer(html); peImg(PE.img); peIconDraw();
  ddInit('peWar', [[0, 'Không hỗ trợ'], [3, '3 ngày'], [7, '7 ngày'], [15, '15 ngày'], [30, '30 ngày'], [60, '60 ngày'], [90, '90 ngày'], [180, '180 ngày'], [365, '1 năm']].map(([v, l]) => ({ value: String(v), label: l })), String(PE.war), v => { PE.war = +v; }); DD.peWar.filter = false; ddRender('peWar');
  peRender();
};
function splitSrc(id, psid) { confirmBox({ title: 'Tách nguồn hàng', body: 'Nguồn hàng này thành sản phẩm riêng, chờ duyệt.', ok: 'Tách', onOk: async () => { try { await API.post('/api/admin/products/' + id + '/split', { ps_id: psid }); 0; closeDrawer(); await loadProducts(); drawProducts(); await loadOverviewQuiet(); renderAdmTabs(); } catch (e) { toast(e.message, 1); } } }); }
peRender = function () {
  const p = pOf(PE.id), w = PE[PE.who], c = CFG.pricing, auto = p.cost ? calcSteps(p.cost, rulePctOf(p, PE.who), c, PE.who).price : 0;
  const val = w.mode === 'fixed' ? w.fixed : auto;
  $('#peIn').innerHTML = `<div class="sfx"><input class="inp no-ico tnum" id="peFix" type="text" inputmode="numeric" value="${fmtN(val)}" oninput="peFixIn(this.value)"><span>đ</span></div><div id="pePipe" class="pe-pipe"></div>`;
  pePipe();
};
var peFixIn = function (v) { const w = PE[PE.who], p = pOf(PE.id), n = parseN(v), auto = p.cost ? calcSteps(p.cost, rulePctOf(p, PE.who), CFG.pricing, PE.who).price : 0; if (!n || n === auto) { w.mode = 'rule'; w.fixed = 0; } else { w.mode = 'fixed'; w.fixed = n; } pePipe(); };
pePipe = function () {
  const p = pOf(PE.id), w = PE[PE.who], auto = p.cost ? calcSteps(p.cost, rulePctOf(p, PE.who), CFG.pricing, PE.who).price : 0, price = w.mode === 'fixed' ? w.fixed : auto, pro = price - p.cost;
  $('#pePipe').innerHTML = `<div><small>Vốn</small><b class="tnum">${p.cost ? fmt(p.cost) : '—'}</b></div><div><small>Lãi</small><b class="tnum" style="color:${pro < 0 ? 'var(--red)' : 'var(--green)'}">${sgn(pro)}${price ? ' (' + fmtPct(pro / price * 100) + ')' : ''}</b></div>`;
};
function peIconDraw() { const v = $('#peIcoV'); if (v) v.innerHTML = PE.icon ? ic(PE.icon, 18) : ic('palette', 18); const a = $('#peIcoAct'); if (a) a.innerHTML = PE.icon ? kit.del("PE.icon='';peIconDraw()", 'Bỏ biểu tượng') : ''; }
function peIcon() { openIcons(n => { PE.icon = n || ''; peIconDraw(); }, PE.icon || ''); }
peSave = async function () {
  const p = pOf(PE.id), b = { name: PE.name.trim() || p.name, category: PE.cat, max_qty: PE.maxq, warranty_days: PE.war, sources: PE.src, image: PE.img || '', icon: PE.icon || '', description: PE.desc ?? p.desc };
  { const w = PE.retail; b.retail_mode = w.mode; b.retail_pct = w.mode === 'pct' ? w.pct : null; b.retail_fixed = w.mode === 'fixed' ? w.fixed : null; }
  if (!p.gone && !p.isNew) b.enabled = PE.show ? 1 : 0;
  if (await putProduct(PE.id, b, 'Đã lưu ' + p.sku)) closeDrawer();
};

var brIcon = (name, z = 16) => {
  const n = String(name || '').toLowerCase(), sv = b => `<svg class="br-ic" width="${z}" height="${z}" viewBox="0 0 24 24" aria-hidden="true">${b}</svg>`;
  if (/chrome|chromium/.test(n) && !/edge|opera/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#fbbc04"/><path d="M12 12 L12 2 A10 10 0 0 1 20.66 7 Z" fill="#ea4335"/><path d="M12 12 L20.66 7 A10 10 0 0 1 12 22 Z" fill="#fbbc04"/><path d="M12 12 L12 22 A10 10 0 0 1 3.34 7 Z" fill="#34a853"/><path d="M12 12 L3.34 7 A10 10 0 0 1 12 2 Z" fill="#ea4335"/><circle cx="12" cy="12" r="4.4" fill="#fff"/><circle cx="12" cy="12" r="3.2" fill="#4285f4"/>');
  if (/safari/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#1a9bf0"/><circle cx="12" cy="12" r="8.4" fill="none" stroke="#fff" stroke-width=".8"/><path d="M16.5 7.5 L13.2 13.2 L7.5 16.5 L10.8 10.8 Z" fill="#fff"/><path d="M16.5 7.5 L13.2 13.2 L10.8 10.8 Z" fill="#ef4444"/>');
  if (/firefox/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#ff7139"/><path d="M5 9 C6 5 11 3 15 5 C13 5 12 6 12 8 C16 8 19 11 18 15 C17 19 12 21 8 19 C4 17 3 13 5 9 Z" fill="#fbbf24" opacity=".9"/><circle cx="12" cy="13" r="4" fill="#7c3aed"/>');
  if (/edge/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#0ea5e9"/><path d="M4.5 13 C5 7 11 5 15 7 C19 9 19 14 14 14 L9.5 14 C9.5 17 13 18 17 16 C15 20 8 21 5.5 17 C4.7 15.8 4.5 14.5 4.5 13 Z" fill="#34d399"/>');
  if (/opera/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#ef4444"/><ellipse cx="12" cy="12" rx="3.6" ry="6.6" fill="#fff"/><ellipse cx="12" cy="12" rx="2" ry="5" fill="#ef4444"/>');
  if (/samsung/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#6d4cff"/><circle cx="12" cy="12" r="5" fill="none" stroke="#fff" stroke-width="2"/>');
  if (/coc/.test(n)) return sv('<circle cx="12" cy="12" r="10" fill="#22c55e"/><circle cx="12" cy="12" r="4.5" fill="#fff"/>');
  return sv('<circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="1.6"/><ellipse cx="12" cy="12" rx="4" ry="10" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M2 12h20" stroke="currentColor" stroke-width="1.2"/>');
};
var brTag = b => `<span class="br-tag">${brIcon(b, 16)}<span>${esc(b || '—')}</span></span>`;
var UCAP = 40, UTIER = '', XCAP = 60;
var custTier = sp => { const w = (typeof CFG !== 'undefined' && CFG.wallet) || {}, big = w.custBig || 5e6, mid = w.custMid || 1e6; const k = sp >= big ? 'big' : sp >= mid ? 'mid' : sp > 0 ? 'small' : 'new'; return [kit.RK[k][1], '', k]; };
window.uFrom = (k, run) => k === 'gmail' ? `<span class="u-fr gm"${run ? ` data-tip="${esc(run)}"` : ''}>${ic('mail', 14)}<span>Gmail</span></span>` : `<span class="u-fr">${ic('globe', 14)}<span>Tự đến</span></span>`;
window.uTier = k => { UTIER = UTIER === k ? '' : k; UCAP = 40; renderUsers._now = 1; renderUsers(); renderUsers._now = 0; };
renderUsers = function () {
  const ev = window.event; if (ev && ev.type === 'input' && ev.target && ev.target.id === 'uQ' && !renderUsers._now) { clearTimeout(renderUsers._t); renderUsers._t = setTimeout(() => { UCAP = 40; renderUsers._now = 1; renderUsers(); renderUsers._now = 0; }, 170); return; }
  const boss = UTIER || ddVal('uSt') || ddVal('uFr') ? [] : filterRows(USERS.filter(u => u.role === 'admin'), $('#uQ')?.value, ['name', 'gname', 'email'], {}), en = USERS.filter(u => u.role !== 'admin').map(u => ({ ...u, _st: u.blocked ? 'blocked' : u.online ? 'online' : 'offline' }));
  ddCounts('uSt', en, '_st');
  en.forEach(u => { u._tr = custTier(u.spent || 0)[2]; });
  en.forEach(u => { u._fr = u.came || 'web'; });
  let l = filterRows(en, $('#uQ')?.value, ['name', 'gname', 'email'], { _st: ddVal('uSt'), _fr: ddVal('uFr') }); const s = ddVal('uSort');
  const base = l; if (UTIER) l = l.filter(u => UTIER === 'online' ? u.online : u._tr === UTIER);
  if (s === 'bal') l.sort((a, b) => b.bal - a.bal); else if (s === 'n') l.sort((a, b) => b.n - a.n); else if (s === 'spent') l.sort((a, b) => b.spent - a.spent);
  { let st = $('#uStrip'); if (!st) { const w = $('#adm-users .tbl-wrap'); if (w) w.insertAdjacentHTML('beforebegin', '<div class="u-strip" id="uStrip" role="toolbar" aria-label="Lọc theo hạng khách"></div>'); st = $('#uStrip'); }
    const g = k => base.filter(u => u._tr === k), sum = (l, f) => l.reduce((x, u) => x + (u[f] || 0), 0), spent = sum(base, 'spent') || 1, onl = base.filter(u => u.online).length, wal = sum(base, 'bal'), hold = base.filter(u => u.bal > 0).length;
    if (st) st.innerHTML = `<button type="button" class="kpi click t-teal ${UTIER === 'online' ? 'on' : ''}" onclick="uTier('online')"><span class="kpi-l">${ic('users', 16)}Khách</span><span class="kpi-v tnum">${l.length === base.length ? base.length : l.length + ' / ' + base.length}</span><span class="kpi-sub tnum"><span>${onl} đang online</span></span></button>
      <div class="u-rank">${Object.entries(kit.RK).map(([k, r]) => [k, ...r]).map(([k, i, n, c]) => { const q = g(k); return `<button type="button" class="t-${c} ${UTIER === k ? 'on' : ''}" onclick="uTier('${k}')"><span class="kpi-l">${ic(i, 16)}${n}</span><span class="kpi-v tnum">${q.length}</span><span class="kpi-sub tnum"><span>${k === 'new' ? 'chưa có đơn' : fmtPct(100 * sum(q, 'spent') / spent) + ' tiền mua'}</span></span></button>`; }).join('')}</div>
      <div class="kpi t-amber"><span class="kpi-l">${ic('wallet', 16)}Tiền trong ví</span><span class="kpi-v tnum">${fmt(wal)}</span><span class="kpi-sub tnum"><span>của ${hold} khách</span></span></div>`; }
  const ago = t => { if (!t) return '—'; const m = Math.floor((Date.now() - t) / 6e4); return m < 1 ? 'Vừa xong' : m < 60 ? m + ' phút trước' : m < 1440 ? Math.floor(m / 60) + ' giờ trước' : m < 43200 ? Math.floor(m / 1440) + ' ngày trước' : dt(t); };
  const seen = u => u.online ? stTxt('st-ok', 'Đang online') : ago(u.seen), tw = (n, m) => m && m !== n && m !== '@' + n ? `<span class="muted">${wbrMail(m)}</span>` : '', z = v => v ? v : '<span class="muted">—</span>';
  const bRow = u => { const me = window.ME && ME.username === u.name; return `<tr class="u-boss"><td><button class="cell-link cell-av u-id" onclick="userInfo(${u.id})">${gav(u.picture, 30, u.name)}<span class="u-nm"><strong>${esc(u.gname || u.name)}${me ? ' <span class="u-me">Bạn</span>' : ''}</strong>${tw(u.gname || u.name, u.email || '@' + u.name)}</span></button></td><td class="num muted">—</td><td class="num muted">—</td><td class="num muted">—</td><td class="xl num muted">—</td><td class="xl muted">—</td><td class="xl muted nowrap tnum">${dmy(u.created)}</td><td class="nowrap"><span class="rk u-ad">${ic('shield-check', 14)}<span>Quản trị</span></span></td><td class="lg muted">—</td><td class="muted nowrap">${seen(u)}</td><td class="nowrap">${u.blocked ? stTxt('st-err', 'Đã khóa') : '<span class="muted u-ok">Hoạt động</span>'}</td><td class="nowrap u-act w150"><button class="icon-btn" onclick="bossMenu(event,${u.id})" aria-label="Thao tác">${ic('more', 15)}</button></td></tr>`; };
  kit.patch($('#uBody'), l.length || boss.length ? boss.map(bRow).join('') + l.slice(0, UCAP).map(u => { const g = !!u.email, nm = u.gname || u.name; return `<tr><td><button class="cell-link cell-av u-id" onclick="userOpen('${esc(u.name)}')">${gav(u.picture, 30, u.name)}<span class="u-nm"><strong>${esc(nm)}</strong>${tw(nm, g ? u.email : '@' + u.name)}${u.came ? `<span class="u-frs">${uFrom(u.came)}</span>` : ''}</span></button></td><td class="num tnum">${fmt(u.bal)}</td><td class="num tnum">${z(u.n)}</td><td class="num tnum">${z(u.spent && fmt(u.spent))}</td><td class="xl num tnum">${z(u.dep && fmt(u.dep))}</td><td class="xl muted nowrap">${u.last ? ago(u.last) : '—'}</td><td class="xl muted nowrap tnum">${dmy(u.created)}</td><td class="nowrap">${kit.rank(custTier(u.spent || 0)[2])}</td><td class="lg nowrap">${uFrom(u.came, u.cameName)}</td><td class="muted nowrap">${seen(u)}</td><td class="nowrap">${u.blocked ? stTxt('st-err', 'Đã khóa') : '<span class="muted u-ok">Hoạt động</span>'}</td>
  <td class="nowrap u-act w150"><button class="icon-btn" data-tip="Xem đơn" onclick="userGo('${esc(u.name)}')" aria-label="Xem đơn">${ic('file', 14)}</button><button class="icon-btn" data-tip="Xem kinh doanh" onclick="bizFor('user','${esc(u.name)}')" aria-label="Xem kinh doanh">${ic('trend', 14)}</button><button class="icon-btn" data-tip="Cộng / trừ ví" onclick="openCredit(${u.id})" aria-label="Cộng trừ ví">${ic('wallet', 14)}</button><button class="icon-btn" onclick="userMenu(event,${u.id})" aria-label="Thao tác">${ic('more', 15)}</button></td></tr>`; }).join('') : emptyRow(12, 'Không có khách')); xlFit($('#uBody'));
  $('#uFoot').innerHTML = l.length > UCAP ? `<tr class="am-r"><td colspan="12">${kit.more('UCAP+=60;renderUsers()')}</td></tr>` : '';
};
var uGo = function (st) { go('admin', 'users'); ddSet('uSt', st || ''); ddSet('uFr', ''); $('#uQ').value = ''; renderUsers(); };
async function userPut(id, body, msg) { try { await API.put('/api/admin/users/' + id, body); await loadUsers(); renderUsers(); await loadOverviewQuiet(); renderAdmTabs(); toast(msg); } catch (e) { toast(e.message, 1); } }
function userWar(id, off) { const go = () => userPut(id, { war_off: off }, off ? 'Đã tạm dừng bảo hành' : 'Đã mở lại bảo hành'); if (off) confirmBox({ title: 'Tạm dừng bảo hành?', body: 'Khách vẫn mua hàng bình thường nhưng không gửi được yêu cầu hỗ trợ mới.', ok: 'Tạm dừng', onOk: go }); else go(); }
function bossMenu(e, id) { const u = USERS.find(x => x.id === id); rowMenu(e, [{ i: 'user', l: 'Thông tin tài khoản', f: () => userInfo(id) }, { i: 'key', l: 'Đặt mật khẩu', f: () => userPw(id) }, ...(ME && ME.id === id ? [] : ['hr', { i: 'ban', l: u.blocked ? 'Mở khóa' : 'Khóa', d: !u.blocked, f: () => u.blocked ? userPut(id, { blocked: false }, 'Đã mở khóa') : confirmBox({ title: `Khóa quản trị ${u.name}?`, body: 'Tài khoản này bị đăng xuất ngay và không vào được nữa.', ok: 'Khóa', danger: true, onOk: () => userPut(id, { blocked: true }, 'Đã khóa') }) }])]); }
userMenu = function (e, id) {
  const u = USERS.find(x => x.id === id);
  rowMenu(e, [{ i: 'user', l: 'Thông tin tài khoản', f: () => userInfo(id) }, { i: 'file', l: 'Xem đơn', f: () => userGo(u.name) }, { i: 'trend', l: 'Xem kinh doanh', f: () => bizFor('user', u.name) }, { i: 'wallet', l: 'Cộng / trừ ví', f: () => openCredit(id) },
    { i: 'key', l: 'Đặt mật khẩu', f: () => userPw(id) }, { i: 'login', l: 'Đăng nhập tài khoản này', f: () => userImp(id) },
    'hr', { i: 'shield', l: u.warOff ? 'Mở lại bảo hành' : 'Tạm dừng bảo hành', f: () => userWar(id, !u.warOff) }, { i: 'ban', l: u.blocked ? 'Mở khóa' : 'Khóa', d: !u.blocked, f: () => userPut(id, { blocked: !u.blocked }, u.blocked ? 'Đã mở khóa' : 'Đã khóa') }]);
};
function userPw(id) {
  const u = USERS.find(x => x.id === id);
  $('#msgExtra').innerHTML = `<div style="display:flex;gap:8px;margin:2px 0 6px"><input class="inp no-ico" id="upPw" maxlength="64" autocomplete="off" placeholder="Mật khẩu mới (6 ký tự trở lên)" style="flex:1"><button class="btn btn-ghost btn-sm" type="button" onclick="$('#upPw').value=randPw()" data-tip="Tạo ngẫu nhiên">${ic('sync', 14)}Ngẫu nhiên</button></div>`;
  confirmBox({ title: 'Đặt mật khẩu', body: `Tài khoản ${u.name} bị đăng xuất khỏi mọi thiết bị.`, ok: 'Lưu', keepExtra: true, onOk: async () => {
    const pw = ($('#upPw') ? $('#upPw').value : '').trim();
    if (pw && pw.length < 6) { toast('Mật khẩu từ 6 ký tự', 1); openModal('modalMsg'); return; }
    try { const d = await API.post('/api/admin/users/' + id + '/reset-password', pw ? { password: pw } : {}); if (pw) { showSecret('Đã đặt mật khẩu', pw); } else showSecret('Mật khẩu mới', d.password); } catch (er) { toast(er.message, 1); }
  } });
  setTimeout(() => $('#upPw') && $('#upPw').focus(), 80);
}
function userImp(id) {
  const u = USERS.find(x => x.id === id);
  confirmBox({ title: 'Đăng nhập thay', body: `Vào cửa hàng với tài khoản ${u.name}. Có nút "Về admin" để quay lại.`, ok: 'Đăng nhập', onOk: async () => { try { await API.post('/api/admin/users/' + id + '/impersonate'); location.reload(); } catch (er) { toast(er.message, 1); } } });
}
async function userInfo(id) {
  let m = $('#modalUinfo'); if (!m) { document.body.insertAdjacentHTML('beforeend', '<div class="modal-bg" id="modalUinfo" onclick="if(event.target===this)closeModal(\'modalUinfo\')"><div class="modal ui-wide"></div></div>'); m = $('#modalUinfo'); }
  m.firstElementChild.innerHTML = `<div class="modal-hdr"><span>${ic('user', 15)}Thông tin khách</span>${kit.close("closeModal('modalUinfo')")}</div><div class="modal-body">${dsk(9)}</div>`; openModal('modalUinfo');
  let d; try { d = await API.get('/api/admin/users/' + id); } catch (e) { closeModal('modalUinfo'); toast(e.message, 1); return; }
  const u = d.user, T = v => v ? dt(ms(v)) : '—', lg = d.logins || [];
  const gg = !!u.email, nm = u.full_name || u.username, pwx = !gg && u.password;
  const sp = u.spent || 0, tier = custTier(sp);
  const k = (l, v, h, c) => `<div class="${c || ''}"><small>${l}</small><b class="tnum">${v}</b>${h ? `<span class="muted">${h}</span>` : ''}</div>`;
  const kv = (a, b) => `<span>${a}</span><span class="v">${b}</span>`;
  const l0 = lg[0], where = x => esc([x.city, x.region, x.country].filter(Boolean).filter((v, i, a) => a.indexOf(v) === i).join(', ') || 'Chưa rõ');
  m.firstElementChild.innerHTML = `<div class="modal-hdr"><span>${ic('user', 15)}Thông tin khách</span>${kit.close("closeModal('modalUinfo')")}</div>
    <div class="modal-body ui-body">
      <div class="ui-id">${typeof gav === 'function' ? gav(u.picture, 48, u.username) : ''}<div class="ui-nm"><b>${esc(nm)}</b><span class="muted">${wbrMail(gg ? u.email : '@' + u.username)}${u.phone ? ', ' + esc(u.phone) : ''}</span></div>${kit.rank(tier[2])}${u.blocked ? stTxt('st-err', 'Đã khóa') : ''}${u.war_off ? stTxt('st-wait', 'Tạm dừng bảo hành') : ''}<button type="button" class="bz-q" data-help="Phân hạng theo tổng tiền đã mua. Mức Vàng và Kim cương chỉnh ở Cấu hình, Ví và thưởng." aria-label="Giải thích">${ic('circle-question-mark', 12)}</button></div>
      <div class="pg-k sm">${k('Số dư ví', fmt(u.balance), '', 't-amber')}${k('Đã mua', fmt(sp), (u.orders || 0) + ' đơn', 't-blue')}${k('Đã nạp', fmt(u.topup_total || 0), (u.topup_count || 0) + ' lần', 't-green')}${k('Mua gần nhất', u.last_order ? dt(ms(u.last_order)) : '—')}</div>
      <div class="ui-cols"><div class="dw-sec"><h4>Tài khoản</h4><div class="kv">${kv('Ngày tạo', T(u.created_at))}${u.role === 'admin' ? '' : kv('Đến từ', u.came === 'gmail' ? 'Gmail' + (u.came_name ? ', ' + esc(u.came_name) : '') : 'Tự đến')}${kv('Online gần nhất', (USERS.find(x => x.id === id) || {}).online ? 'Đang online' : T(u.last_seen || u.last_login)) + kv('Đăng nhập', (u.login_count || 0) + ' lần')}${l0 ? kv('Thiết bị', esc(l0.device + ', ' + l0.os)) + kv('Trình duyệt', brTag(l0.browser)) + kv('Vị trí', where(l0)) + kv('Địa chỉ IP', `<span class="tnum">${esc(l0.ip)}</span>`) : kv('Thiết bị', '—')}${pwx ? kv('Mật khẩu', `<span class="pw-row"><code class="tnum">${esc(u.password)}</code><button class="icon-btn" onclick="copyTxt('${esc(u.password).replace(/'/g, '')}')" aria-label="Sao chép" data-tip="Sao chép">${ic('copy', 14)}</button></span>`) : ''}${(d.keys || []).length ? kv('Khóa API', d.keys.length + ' khóa') : ''}</div></div>
      <div class="dw-sec"><h4>Biến động ví</h4><div class="ui-sc">${d.ledger.length ? `<table class="tbl-mini wk-mini"><tbody>${d.ledger.slice(0, 60).map(l => `<tr><td class="muted nowrap tnum">${T(l.created_at)}</td><td>${walKind(l.kind)}</td><td class="num nowrap">${walAmt(l.amount)}</td></tr>`).join('')}</tbody></table>` : '<div class="muted">Chưa có giao dịch</div>'}</div></div></div>
      <div class="dw-sec ui-lgn"><h4>Lịch sử đăng nhập</h4><div class="ui-sc">${lg.length ? `<table class="tbl-mini ui-lg"><thead><tr><th>Thời gian</th><th>Địa chỉ IP</th><th>Vị trí</th><th>Thiết bị</th><th>Trình duyệt</th></tr></thead><tbody>${lg.slice(0, 40).map(x => `<tr><td class="tnum nowrap">${T(x.at)}</td><td class="tnum">${esc(x.ip)}</td><td>${where(x)}</td><td>${esc(x.device)}, ${esc(x.os)}</td><td>${brTag(x.browser)}</td></tr>`).join('')}</tbody></table>` : '<div class="muted">Chưa ghi nhận lần đăng nhập nào</div>'}</div></div>
    </div>
    <div class="modal-foot ui-foot" ${u.role === 'admin' ? 'hidden' : ''}><button class="btn btn-ghost btn-sm" onclick="closeModal('modalUinfo');userGo('${esc(u.username)}')">${ic('file', 13)}Đơn</button><button class="btn btn-ghost btn-sm" onclick="closeModal('modalUinfo');bizFor('user','${esc(u.username)}')">${ic('trend', 13)}Kinh doanh</button><button class="btn btn-ghost btn-sm" onclick="closeModal('modalUinfo');openCredit(${id})">${ic('wallet', 13)}Ví</button>${gg ? '' : `<button class="btn btn-ghost btn-sm" onclick="closeModal('modalUinfo');userPw(${id})">${ic('key', 13)}Mật khẩu</button>`}<button class="btn btn-primary btn-sm" style="width:auto" onclick="closeModal('modalUinfo');userImp(${id})">${ic('login', 13)}Đăng nhập thay</button></div>`;
  openModal('modalUinfo');
}
function showSecret(title, val) { $('#msgExtra').innerHTML = `<div class="code-box" style="margin-bottom:14px;white-space:normal;word-break:break-all;font-size:14px">${esc(val)}</div>`; confirmBox({ title, body: 'Chỉ hiện một lần.', ok: 'Sao chép', keepExtra: true, onOk: () => copyTxt(val) }); }
let uKind = 'user';
window.randPw = () => { const a = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789', b = crypto.getRandomValues(new Uint32Array(12)); return [...b].map(x => a[x % a.length]).join(''); };
function uRand() { $('#uPw').value = randPw(); }
function uRole(k) { uKind = k; $$('#modalUser [data-role]').forEach(b => { const on = b.dataset.role === k; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); }); $('#uCus').style.display = k === 'admin' ? 'none' : ''; $('#uTeam').style.display = k === 'admin' ? '' : 'none'; }
openUserModal = function () { $('#uErr').classList.remove('show'); $('#uName').value = $('#uPhone').value = ''; $('#uBal').value = '0'; uRand(); uRole('user'); openModal('modalUser'); setTimeout(() => $('#uName').focus(), 60); };
saveUser = async function () {
  const n = $('#uName').value.trim().toLowerCase(), pw = $('#uPw').value.trim(), boss = uKind === 'admin', er = $('#uErr'), no = t => { er.textContent = t; er.classList.add('show'); }; er.classList.remove('show');
  if (!/^[a-z0-9._]{3,24}$/.test(n)) { no('Tên đăng nhập 3 đến 24 ký tự, chỉ chữ thường, số, dấu chấm'); return; } if (pw.length < (boss ? 8 : 6)) { no(`Mật khẩu từ ${boss ? 8 : 6} ký tự`); return; }
  try { const d = await API.post('/api/admin/users', { username: n, password: pw, role: uKind, team: $('#uTeamCk').checked, phone: boss ? '' : $('#uPhone').value.trim() }); const bal = boss ? 0 : parseN($('#uBal').value); if (bal > 0) await API.post('/api/admin/users/' + d.id + '/wallet', { amount: bal, note: 'Số dư ban đầu' }); closeModal('modalUser'); await loadUsers(); renderUsers(); $('#msgExtra').innerHTML = `<div class="mk-cf"><span>Tên đăng nhập</span><b data-noi18n>${esc(n)}</b></div><div class="mk-cf"><span>Mật khẩu</span><b data-noi18n>${esc(d.password)}</b></div>`; confirmBox({ title: boss ? 'Đã tạo tài khoản quản trị' : 'Đã tạo tài khoản', body: '', ok: 'Sao chép', keepExtra: true, onOk: () => copyTxt(`Tên đăng nhập: ${n}\nMật khẩu: ${d.password}`) }); }
  catch (e) { no(e.message); }
};
openCredit = function (id) { crU = USERS.find(u => u.id === id); crSign = 1; $$('#crSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === '1')); $('#crUser').textContent = crU.name; $('#crAmt').value = '50.000'; $('#crNote').value = ''; $('#crErr').classList.remove('show'); setSw($('#crBonus'), false); $('#crBonusRow').style.visibility = ''; crPrev(); openModal('modalCredit'); };
var bonusOfAdm = a => { const w = (CFG.wallet || PUB.wallet), t = [...(w.tiers || [])].sort((x, y) => y.from - x.from).find(x => a >= x.from); return t ? t.pct : (w.bonusDef || 0); };
crPrev = function () { const a = parseN($('#crAmt').value), b = crSign > 0 && isSw($('#crBonus')) ? Math.round(a * bonusOfAdm(a) / 100) : 0; $('#crAfter').textContent = fmt(Math.max(0, crU.bal + crSign * a + b)); $('#crBonusRow').style.visibility = crSign > 0 ? '' : 'hidden'; $('#crOk').disabled = !$('#crNote').value.trim() || !a; };
crSubmit = async function () {
  const a = parseN($('#crAmt').value); if (crSign < 0 && a > crU.bal) { const e = $('#crErr'); e.textContent = 'Vượt số dư'; e.classList.add('show'); return; }
  try { await API.post('/api/admin/users/' + crU.id + '/wallet', { amount: crSign * a, note: $('#crNote').value.trim(), bonus: crSign > 0 && isSw($('#crBonus')) }); closeModal('modalCredit'); await loadUsers(); renderUsers(); toast((crSign > 0 ? 'Đã cộng ' : 'Đã trừ ') + fmt(a)); }
  catch (e) { const el = $('#crErr'); el.textContent = e.message; el.classList.add('show'); }
};

renderTx = function () {
  const base = TX.map(x => ({ ...x, _g: x.gate, _m: x.match })); let l = filterRows(base, $('#xQ')?.value, ['id', 'txt', 'ref'], { _m: ddVal('xMatch') });
  ddCounts('xMatch', base, '_m'); { const inn = l.reduce((a, x) => a + x.amt, 0), un = l.filter(x => !['wallet', 'order', 'ignored'].includes(x.match)), t0 = Math.min(...l.map(x => +x.ts)), t1 = Math.max(...l.map(x => +x.ts)), bk = f => { if (l.length < 2 || t1 <= t0) return null; const a = new Array(16).fill(0); l.forEach(x => { a[Math.min(15, Math.floor(16 * (x.ts - t0) / (t1 - t0 + 1)))] += f(x); }); return a; };
    sumRow('xSum', kit.tile('banknote', 'Tiền vào', fmt(inn), '', l.length ? 'Mỗi lần ' + fmt(Math.round(inn / l.length)) : 'Chưa có tiền vào trong kỳ', '', 'green', bk(x => x.amt)) + kit.tile('credit-card', 'Giao dịch', fmtN(l.length), '', l.length ? (l.length - un.length) + ' đã xử lý' : 'Chưa có giao dịch', '', 'violet', bk(() => 1)) + (kit.tile('link', 'Chưa khớp', fmtN(un.length), '', un.length ? fmt(un.reduce((a, x) => a + x.amt, 0)) + ' chờ ghép' : 'Đã ghép đủ', '', un.length ? 'amber' : 'grey'))
      + (() => { const p = (TXX.topups || []).filter(t => t.status === 'paid'), b = p.reduce((a, t) => a + (t.bonus || 0), 0), n = new Set(p.map(t => t.user_id)).size; return kit.tile('users', 'Khách nạp', fmtN(n), '', n ? 'Mỗi khách ' + fmt(Math.round(p.reduce((a, t) => a + t.amount, 0) / n)) : 'Chưa có khách nạp', '', 'teal') + kit.tile('gift', 'Thưởng đã cộng', fmt(b), '', p.length ? 'cho ' + p.length + ' lần nạp' : 'Chưa có thưởng', '', 'blue'); })()); }
  kit.patch($('#xBody'), l.length ? l.slice(0, XCAP).map(x => `<tr><td class="tnum muted nowrap">${dt(x.ts)}</td><td class="tnum">${esc(x.id)} <button class="icon-btn" onclick="copyTxt('${esc(x.id)}')" data-tip="Sao chép" aria-label="Sao chép">${ic('copy', 13)}</button></td><td class="num tnum" style="color:var(--green);">+${fmtN(x.amt)}</td><td class="xl">${esc(x.gate || '—')}</td><td>${esc(x.txt)}</td><td class="xl">${(t => t ? `<button class="cell-link" onclick="userOpen('${esc(t.username)}')">${esc(t.username)}</button>` : '—')((TXX.topups || []).find(t => t.tx_ref && t.tx_ref === x.id || t.code && t.code === x.ref))}</td><td>${x.match === 'wallet' ? `<span>Nạp ví <span class="tnum muted">${esc(x.ref)}</span></span>` : x.match === 'order' ? `<span class="tnum">${esc(x.ref)}</span>` : x.match === 'ignored' ? `<span class="muted">Đã bỏ qua</span>` : `<span class="btn-row"><span class="bdg bdg-warn">Chưa khớp</span><button class="btn btn-ghost btn-sm" onclick="matchTx(${x.bid})">${ic('link', 13)}Ghép</button><button class="btn btn-ghost btn-sm" onclick="ignoreTx(${x.bid})">${ic('ban', 13)}Bỏ qua</button></span>`}</td><td class="x-del">${['wallet', 'order'].includes(x.match) ? '' : `<button class="icon-btn" onclick="delTx(${x.bid})" data-tip="Xóa" aria-label="Xóa giao dịch ${esc(x.id)}">${ic('trash-2', 15)}</button>`}</td></tr>`).join('') : emptyRow(8, 'Không có giao dịch')); xlFit($('#xBody'));
  $('#xFoot').innerHTML = l.length > XCAP ? `<tr class="am-r"><td colspan="8">${kit.more('XCAP+=100;renderTx()')}</td></tr>` : '';
};
refreshBank = async function () { await loadTx(); renderTx(); 0; };
matchTx = function (bid) {
  const x = TX.find(t => t.bid === bid);
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:14px"><label>Cộng vào ví của</label><input id="mtUser" class="inp no-ico" type="text" placeholder="Tài khoản khách" autocomplete="off"></div>`;
  confirmBox({ title: 'Ghép giao dịch', body: `${fmt(x.amt)}, ${x.txt}`, ok: 'Ghép', keepExtra: true, onOk: async () => { try { await API.post('/api/admin/bank/' + bid + '/match', { username: $('#mtUser').value.trim() }); 0; await loadTx(); renderTx(); await loadOverviewQuiet(); renderAdmTabs(); } catch (e) { toast(e.message, 1); } } });
  setTimeout(() => $('#mtUser')?.focus(), 80);
};
function delTx(bid) { const x = TX.find(t => t.bid === bid); confirmBox({ title: 'Xóa giao dịch này?', body: `${fmt(x.amt)}, ${x.txt}. Không còn tính vào số liệu nào và không lấy lại được.`, ok: 'Xóa', danger: true, onOk: async () => { try { await API.del('/api/admin/bank/' + bid); toast('Đã xóa giao dịch'); await loadTx(); renderTx(); await loadOverviewQuiet(); renderAdmTabs(); } catch (e) { toast(e.message, 1); } } }); }
function ignoreTx(bid) { confirmBox({ title: 'Bỏ qua giao dịch', body: 'Giao dịch này không cộng vào ví nào.', ok: 'Bỏ qua', onOk: async () => { try { await API.post('/api/admin/bank/' + bid + '/ignore'); await loadTx(); renderTx(); await loadOverviewQuiet(); renderAdmTabs(); } catch (e) { toast(e.message, 1); } } }); }

function peImg(u) { PE.img = u; const bx = $('#peImgBox'); if (bx) { bx.classList.toggle('has', !!u); bx.innerHTML = u ? `<img src="${esc(u)}" alt="">` : ic('upload', 18) + '<small>Tải ảnh lên</small>'; } const ac = $('#peImgAct'); if (ac) ac.innerHTML = u ? `${kit.del(`peImg('')`, 'Bỏ ảnh')}` : ''; }
const CROP = { W: 480, H: 300, OW: 1200, OH: 750 }; let cr = null;
function peUpload(inp) {
  const f = inp.files[0]; if (!f) return; const rd = new FileReader();
  rd.onload = () => { const im = new Image(); im.onload = () => cropOpen(im); im.onerror = () => toast('Không đọc được ảnh', 1); im.src = rd.result; };
  rd.readAsDataURL(f); inp.value = '';
}
function cropOpen(im) {
  if (!$('#modalCrop')) document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalCrop"><div class="modal" style="max-width:560px"><div class="modal-hdr"><span>${ic('image', 15)}Cắt ảnh</span>${kit.close("closeModal('modalCrop')")}</div><div class="modal-body"><div class="crop-box" id="cropBox"><canvas id="cropCv" width="${CROP.W * 2}" height="${CROP.H * 2}"></canvas></div><div class="crop-ctl"><span class="muted">${ic('minus', 14)}</span><input type="range" id="cropZ" min="0" max="100" value="0" aria-label="Thu phóng"><span class="muted">${ic('plus', 14)}</span><span class="crop-q tnum" id="cropQ"></span></div><div class="modal-ftr" style="padding:0;margin-top:14px;display:flex;gap:8px;justify-content:flex-end"><button class="btn btn-ghost no" onclick="closeModal('modalCrop')">Hủy</button><button class="btn btn-primary" id="cropOk" onclick="cropSave()">${ic('check', 14)}Dùng ảnh</button></div></div></div></div>`);
  const base = Math.max(CROP.W / im.width, CROP.H / im.height);
  cr = { im, base, z: 1, x: (CROP.W - im.width * base) / 2, y: (CROP.H - im.height * base) / 2 };
  const z = $('#cropZ'); z.value = 0; z.oninput = () => { const o = cr.z; cr.z = 1 + z.value / 100 * 3; const cx = CROP.W / 2, cy = CROP.H / 2, k = cr.z / o; cr.x = cx - (cx - cr.x) * k; cr.y = cy - (cy - cr.y) * k; cropDraw(); };
  const cv = $('#cropCv'); let d = null;
  cv.onpointerdown = e => { d = { x: e.clientX, y: e.clientY, ox: cr.x, oy: cr.y }; cv.setPointerCapture(e.pointerId); };
  cv.onpointermove = e => { if (!d) return; const k = CROP.W / cv.getBoundingClientRect().width; cr.x = d.ox + (e.clientX - d.x) * k; cr.y = d.oy + (e.clientY - d.y) * k; cropDraw(); };
  cv.onpointerup = cv.onpointercancel = () => { d = null; };
  cv.onwheel = e => { e.preventDefault(); z.value = Math.max(0, Math.min(100, +z.value - Math.sign(e.deltaY) * 6)); z.oninput(); };
  openModal('modalCrop'); cropDraw();
}
function cropDraw() {
  const c = cr, cv = $('#cropCv'), x = cv.getContext('2d'), s = c.base * c.z, w = c.im.width * s, h = c.im.height * s;
  c.x = Math.min(0, Math.max(CROP.W - w, c.x)); c.y = Math.min(0, Math.max(CROP.H - h, c.y));
  x.setTransform(2, 0, 0, 2, 0, 0); x.fillStyle = '#fff'; x.fillRect(0, 0, CROP.W, CROP.H); x.imageSmoothingQuality = 'high'; x.drawImage(c.im, c.x, c.y, w, h);
  const px = Math.round(CROP.OW / (CROP.W / s) / 1) ; const srcW = Math.round(CROP.W / s), ok = srcW >= 900, q = $('#cropQ');
  q.textContent = ok ? 'Ảnh nét' : (srcW >= 600 ? 'Hơi mờ' : 'Ảnh nhỏ, sẽ mờ'); q.className = 'crop-q tnum ' + (ok ? 'ok' : srcW >= 600 ? 'warn' : 'bad');
}
async function cropSave() {
  const c = cr, s = c.base * c.z, o = document.createElement('canvas'); o.width = CROP.OW; o.height = CROP.OH;
  const x = o.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, o.width, o.height); x.imageSmoothingQuality = 'high';
  const k = CROP.OW / CROP.W; x.drawImage(c.im, c.x * k, c.y * k, c.im.width * s * k, c.im.height * s * k);
  let q = .9, data = o.toDataURL('image/jpeg', q); while (data.length * .75 > 1_400_000 && q > .5) { q -= .08; data = o.toDataURL('image/jpeg', q); }
  const b = $('#cropOk'); b.disabled = true;
  try { const d = await API.post('/api/admin/upload', { data }); peImg(d.url); closeModal('modalCrop'); 0; } catch (e) { toast(e.message, 1); } finally { b.disabled = false; }
}

function placeDrp(s) {
  const w = $('#drpWrap'); if (!w) return; const show = RANGE_TABS.includes(s); w.style.display = show ? '' : 'none'; if (!show) return;
  let host = null;
  if (s === 'dash') host = $('#adm-dash .dash-top .card-hdr');
  else host = $('#adm-' + s + ' .adm-tools');
  if (!host) return; const last = host.lastElementChild;
  if (s === 'dash' || !last) host.appendChild(w); else host.insertBefore(w, last);
  w.classList.add('in-tools');
}

toggleDrp = function (e) {
  e.stopPropagation(); const p = $('#drpPop'), open = !p.classList.contains('open'); p.classList.toggle('open', open);
  if (!open) return; buildCal();
  const r = $('#drpTrigger').getBoundingClientRect(), w = Math.min(468, innerWidth - 24);
  p.style.position = 'fixed'; p.style.zIndex = 400; p.style.width = w + 'px';
  p.style.left = Math.max(12, Math.min(r.right - w, innerWidth - w - 12)) + 'px'; p.style.right = 'auto';
  const h = p.offsetHeight || 340, below = innerHeight - r.bottom - 12;
  p.style.top = (below >= h || r.top < h ? r.bottom + 6 : r.top - h - 6) + 'px'; p.style.bottom = 'auto';
};
window.addEventListener('resize', () => { const p = $('#drpPop'); if (p) p.classList.remove('open'); });

function bizFor(view, q) { go('admin', 'biz'); setTimeout(() => { if (window.bizView) bizView(view); const i = document.getElementById('bizQ'); if (i) { i.value = q; if (window.bizDraw) bizDraw(); } }, 500); }

function bankChip() {
  const el = document.getElementById('bankChip'), l = window.BANKLINK; if (!el || !l) return;
  const ok = l.mode === 'ok', wt = l.mode === 'wait';
  el.className = 'bank-chip ' + (ok ? 'ok' : wt ? 'wait' : l.mode === 'off' ? '' : 'err'); el.dataset.tip = ok ? '' : (l.text || '');
  el.innerHTML = `${ic(ok ? 'bank' : wt ? 'refresh-cw' : 'circle-alert', 15)}<span>${ok ? 'Đã kết nối' : wt ? 'Đang nối lại' : l.mode === 'off' ? 'Chưa bật tự động' : 'Mất kết nối ngân hàng'}</span>`; if (ok) el.dataset.tip = 'Ngân hàng tự báo khi có tiền vào';
  const tl = document.querySelector('#adm-tx .adm-tools'), ex = tl && tl.querySelector(':scope > .btn:last-child'); if (ex && ex.previousElementSibling !== el) tl.insertBefore(el, ex);
}

function prodAdd() {
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:10px"><label>Tên sản phẩm</label><input id="paName" class="inp no-ico" maxlength="120" placeholder="Ví dụ: Canva Pro 1 tháng"></div>
  <div class="row2" style="margin-bottom:10px"><div class="fg"><label>Giá bán</label><input id="paPrice" class="inp no-ico tnum" inputmode="numeric" placeholder="Để trống: theo quy tắc giá"></div><div class="fg"><label>Giá nhập mỗi tài khoản</label><input id="paCost" class="inp no-ico tnum" inputmode="numeric" placeholder="0"></div></div>
  <div class="fg"><label>Tài khoản trong kho (không bắt buộc)</label><textarea id="paLines" class="inp no-ico tnum" rows="5" style="height:auto;font-family:var(--mono,monospace);font-size:12px" placeholder="email1|matkhau1&#10;email2|matkhau2"></textarea><div class="muted" style="font-size:12px;margin-top:4px">Mỗi dòng một tài khoản giao cho khách. Dòng trùng bị bỏ.</div></div>`;
  ['paPrice', 'paCost'].forEach(i => $('#' + i).addEventListener('input', e => { const v = parseN(e.target.value); e.target.value = v ? fmtN(v) : ''; }));
  confirmBox({ title: 'Thêm sản phẩm', body: 'Sản phẩm tự bật hiển thị cho khách.', ok: 'Thêm', keepExtra: true, onOk: async () => {
    const name = $('#paName').value.trim(); if (!name) { toast('Nhập tên sản phẩm', 1); return; }
    try {
      const d = await API.post('/api/admin/products', { name, price: parseN($('#paPrice').value) });
      const lines = $('#paLines').value; let n = 0;
      if (lines.trim()) n = (await API.post('/api/admin/products/' + d.id + '/stock', { lines, cost: parseN($('#paCost').value) })).added;
      await Promise.all([loadProducts(), loadSuppliers().catch(() => { })]); drawProducts(); loadShop(); toast('Đã thêm' + (n ? `, kho ${n} tài khoản` : ''));
    } catch (e) { toast(e.message, 1); }
  } });
}
function prodStock(id) {
  const p = pOf(id); if (!p) return;
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:10px"><label>Giá nhập mỗi tài khoản</label><input id="psCost" class="inp no-ico tnum" inputmode="numeric" placeholder="0"></div>
  <div class="fg"><label>Danh sách tài khoản</label><textarea id="psLines" class="inp no-ico tnum" rows="7" style="height:auto;font-family:var(--mono,monospace);font-size:12px" placeholder="email1|matkhau1&#10;email2|matkhau2"></textarea><div class="muted" style="font-size:12px;margin-top:4px">Dùng khi bạn có sẵn hàng dư để bán. Chạy chung một kho với hàng từ nguồn hàng, ưu tiên theo cài đặt nguồn.</div></div>`;
  $('#psCost').addEventListener('input', e => { const v = parseN(e.target.value); e.target.value = v ? fmtN(v) : ''; });
  confirmBox({ title: 'Nhập kho: ' + p.name, body: 'Thêm tài khoản vào sản phẩm này.', ok: 'Thêm vào kho', keepExtra: true, onOk: async () => {
    const lines = $('#psLines').value; if (!lines.trim()) { toast('Nhập danh sách tài khoản', 1); return; }
    try { const d = await API.post('/api/admin/products/' + id + '/stock', { lines, cost: parseN($('#psCost').value) }); await Promise.all([loadProducts(), loadSuppliers().catch(() => { })]); drawProducts(); loadShop(); toast(`Đã thêm ${d.added}` + (d.skipped ? `, bỏ ${d.skipped} dòng trùng` : '')); } catch (e) { toast(e.message, 1); }
  } });
}
function prodDel(ids) {
  ids = ids.filter(Boolean); if (!ids.length) return;
  const one = ids.length === 1 ? (pOf(ids[0]) || {}).name : ids.length + ' sản phẩm';
  confirmBox({ title: 'Xóa sản phẩm', body: `${one}: sản phẩm biến mất khỏi danh sách và cửa hàng. Đơn cũ vẫn giữ nguyên lịch sử. Tài khoản nhập tay chưa bán bị xóa.`, ok: 'Xóa', danger: true, onOk: async () => {
    try { await API.post('/api/admin/products/bulk', { ids, action: 'delete' }); pSel.clear(); await Promise.all([loadProducts(), loadSuppliers().catch(() => { })]); drawProducts(); loadShop(); toast('Đã xóa ' + ids.length); } catch (e) { toast(e.message, 1); }
  } });
}
function prodMergeSel() {
  const ids = [...pSel]; if (ids.length < 2) return; const o = ids.map(pOf).filter(Boolean);
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:14px"><label>Giữ lại sản phẩm</label><div class="c-dd full left" id="mgDd"></div></div>`;
  ddInit('mgDd', o.map(x => ({ value: String(x.id), label: x.name })), String(o[0].id)); DD.mgDd.filter = false; ddRender('mgDd');
  confirmBox({ title: `Gộp ${o.length} sản phẩm`, body: 'Mọi nguồn hàng gộp về sản phẩm được giữ lại, các sản phẩm còn lại bị lưu trữ.', ok: 'Gộp', keepExtra: true, onOk: async () => {
    const keep = +ddVal('mgDd'); try { for (const x of o) if (x.id !== keep) await API.post('/api/admin/products/' + x.id + '/merge', { into: keep }); pSel.clear(); await loadProducts(); drawProducts(); loadShop(); toast('Đã gộp'); } catch (e) { toast(e.message, 1); }
  } });
}

window.peMove = function (i, d) {
  const j = i + d, S = PE.src, tb = document.querySelector('#peSrcT tbody'); if (!tb || j < 0 || j >= S.length) return;
  [S[i], S[j]] = [S[j], S[i]]; S.forEach((x, k) => { x.priority = k + 1; });
  const r = [...tb.rows], a = r[i], b = r[j], re = (h) => h.replace(/PE\.src\[(\d+)\]|peMove\((\d+),/g, (m, x, y) => x !== undefined ? 'PE.src[' + (+x === i ? j : +x === j ? i : x) + ']' : 'peMove(' + (+y === i ? j : +y === j ? i : y) + ',');
  const ha = re(a.outerHTML), hb = re(b.outerHTML); a.outerHTML = hb; b.outerHTML = ha;
  [...tb.rows].forEach((tr, k) => { const u = tr.querySelectorAll('.pe-mv button'); if (u[0]) u[0].disabled = k === 0; if (u[1]) u[1].disabled = k === S.length - 1; });
};
