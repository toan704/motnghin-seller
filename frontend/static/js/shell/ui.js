'use strict';

const PALETTE = ['#e04e08', '#e8590c', '#d9a400', '#2f9e44', '#0c8599', '#1971c2', '#6741d9', '#c2255c', '#495057', '#0f172a'];
const mixA = (hex, a) => { const m = /^#([0-9a-f]{6})$/i.exec(hex || ''); if (!m) return 'var(--surface-tint)'; const n = parseInt(m[1], 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const okColor = c => /^#[0-9a-f]{6}$/i.test(c || '') ? c : '';
function chipHtml(b, sm) { const c = okColor(b.c); return `<span class="bchip ${sm ? 'sm' : ''}" style="${c ? `color:${c};background:${mixA(c, .1)}` : ''}">${b.i ? ic(b.i, sm ? 12 : 14) : ''}<span>${esc(b.t)}</span></span>`; }
const parseBadges = v => { try { const a = typeof v === 'string' ? JSON.parse(v || '[]') : (v || []); return Array.isArray(a) ? a : []; } catch (e) { return []; } };

function pfTint(pf) { const m = /^#?([0-9a-f]{6})$/i.exec((pf && pf.c) || ''); if (!m) return ''; const n = parseInt(m[1], 16), r = n >> 16, g = n >> 8 & 255, b = n & 255; return Math.max(r, g, b) - Math.min(r, g, b) < 30 ? '#5B7CFA' : '#' + m[1]; }
rowHtml = function (p) {
  const out = p.stock <= 0, bd = (p.badges || []).slice(0, 3);
  return `<button class="pcard ${out ? 'out' : ''}" style="--pc:${esc(window.pfOf ? pfTint(pfOf(p)) : '')}" data-id="${p.id}" onclick="openBuy(${p.id})"><div class="pc-img">${imgOf(p)}${p.orig ? `<span class="pc-sale">-${Math.round((1 - p.price / p.orig) * 100)}%</span>` : ''}${out ? '<span class="pc-out"><b>Hết hàng</b></span>' : ''}</div>
    <div class="pc-body"><div class="pc-name">${esc(p.name)}</div>${p.desc ? `<div class="pc-desc">${esc(p.desc)}</div>` : ''}${bd.length ? `<div class="pc-badges">${bd.map(b => chipHtml(b, 1)).join('')}</div>` : ''}
    <div class="pc-foot"><div class="pc-pr"><span class="pc-price">${p.price ? fmt(p.price) : ''}${p.orig ? `<s class="pc-old">${fmt(p.orig)}</s>` : ''}</span>${out ? '' : `<span class="pc-st tnum">${stockLbl(p.stock)}${p.sold >= 10 ? `<span class="pc-so">Đã bán ${fmtN(p.sold)}</span>` : ''}</span>`}</div>${out ? '' : `<span class="pc-btn" data-tip="Mua">${ic('cart', 16)}</span>`}</div></div></button>`;
};
phHtml = function (p) { const a = okColor(p.accent), h = catHue(p.cat), bg = a ? mixA(a, .1) : `hsl(${h} 60% 96%)`, fg = a || `hsl(${h} 55% 38%)`; return `<div class="ph" style="background:${bg};color:${fg}"><span class="ph-ic">${ic(p.icon || CAT_IC[p.cat] || 'bag', 30)}</span><span class="ph-t">${esc(String(p.name).split(' ')[0])}</span></div>`; };
const _buyView = buyView;
buyView = function (p) {
  const f = document.activeElement, on = f && f.id === 'bqMail'; _buyView(p); if (on) { const n = $('#bqMail'); if (n) { n.focus({ preventScroll: true }); n.type = 'text'; n.setSelectionRange(n.value.length, n.value.length); n.type = 'email'; } } const d = $('#buyBody2 .b-desc'); if (!d) return;
  const bd = p.badges || []; if (bd.length) d.insertAdjacentHTML('afterend', `<div class="b-badges">${bd.map(b => chipHtml(b)).join('')}</div>`);
};

var iconCb = null;
function openIcons(cb, cur) {
  iconCb = cb; const m = $('#modalIcons'); $('#icQ').value = ''; drawIcons('', cur); m.classList.add('open'); setTimeout(() => $('#icQ').focus(), 60);
}
function drawIcons(q, cur) {
  q = (q || '').toLowerCase().trim(); const l = ICON_NAMES.filter(n => !q || n.includes(q));
  $('#icGrid').innerHTML = (cur === undefined ? '' : `<button class="ic-item" onclick="pickIcon('')" data-tip="Không icon">${ic('x', 18)}</button>`) + l.map(n => `<button class="ic-item ${n === cur ? 'on' : ''}" onclick="pickIcon('${n}')" data-tip="${n}">${ic(n, 18)}</button>`).join('') || '<div class="empty">Không có</div>';
  $('#icCnt').textContent = l.length + ' icon';
}
function pickIcon(n) { $('#modalIcons').classList.remove('open'); iconCb && iconCb(n); }

const FEAT_DEF = [
  { t: 'Giao tự động', i: 'zap', c: '#1971c2' }, { t: 'Bảo hành đủ hạn', i: 'shield', c: '#2f9e44' },
  { t: 'Chính chủ', i: 'user', c: '#7048e8' }, { t: 'Tài khoản riêng', i: 'lock', c: '#0c8599' },
  { t: 'Dùng chung', i: 'users', c: '#868e96' }, { t: 'Gia hạn được', i: 'refresh-cw', c: '#1971c2' },
  { t: 'Hạn 1 tháng', i: 'clock', c: '#e8590c' }, { t: 'Hạn 1 năm', i: 'calendar-check', c: '#e8590c' },
  { t: 'Mới về', i: 'star', c: '#d9480f' }, { t: 'Giá tốt', i: 'percent', c: '#c2255c' }
];
const FEAT_COLORS = ['#1971c2', '#2f9e44', '#7048e8', '#0c8599', '#e8590c', '#c2255c', '#868e96'];
const featList = () => { const l = RAW && RAW.settings && RAW.settings.feats && RAW.settings.feats.list; return Array.isArray(l) ? l : FEAT_DEF; };
let FEAT_EDIT = false, FEAT_TMP = [];
function badgeEditor() {
  const has = t => (PE.badges || []).some(b => b.t === t);
  const L = FEAT_EDIT ? FEAT_TMP : featList();
  const body = FEAT_EDIT
    ? `<div class="feat-edit">${L.map((f, i) => `<div class="fe-row"><button type="button" class="fe-ic" style="color:${f.c}" onclick="featIcon(${i})" aria-label="Icon">${ic(f.i || 'tag', 15)}</button><input class="inp no-ico" value="${esc(f.t)}" oninput="FEAT_TMP[${i}].t=this.value" placeholder="Tên đặc điểm"><button type="button" class="fe-col" style="background:${f.c}" onclick="featColor(${i})" aria-label="Màu"></button>${kit.del(`featDel(${i})`)}</div>`).join('')}
      <button type="button" class="btn btn-ghost btn-sm" onclick="featAdd()">${ic('plus', 13)}Thêm</button></div>`
    : `<div class="feat-chips">${L.map((f, i) => `<button type="button" class="fchip ${has(f.t) ? 'on' : ''}" aria-pressed="${has(f.t)}" onclick="peFeat(${i},!${has(f.t)});this.classList.toggle('on');this.setAttribute('aria-pressed',this.classList.contains('on'))">${ic(f.i, 13)}${esc(f.t)}</button>`).join('')}</div>`;
  return `<div class="dw-sec"><h4>Hiển thị</h4>
    <div class="pe-prev" id="pePv"></div>
    <div class="fg" style="margin:0"><label class="feat-hd"><span>Đặc điểm</span>${FEAT_EDIT
      ? `<span class="feat-act">${kit.actions('featCancel()', 'featSave()')}</span>`
      : `<button type="button" class="btn btn-ghost btn-sm" onclick="featEdit()">${ic('edit', 13)}Sửa</button>`}</label>${body}</div></div>`;
}
function featRedraw() { const e = $('#peBdBox'); if (e) { e.innerHTML = badgeEditor() + '<div id="peSoldBox"></div>'; pePv(); peSoldDraw(); } }
function featEdit() { FEAT_TMP = clone(featList()); FEAT_EDIT = true; featRedraw(); }
function featCancel() { FEAT_EDIT = false; featRedraw(); }
function featAdd() { FEAT_TMP.push({ t: '', i: 'tag', c: FEAT_COLORS[FEAT_TMP.length % FEAT_COLORS.length] }); featRedraw(); const r = $$('.fe-row input'); r.length && r[r.length - 1].focus(); }
function featDel(i) { FEAT_TMP.splice(i, 1); featRedraw(); }
function featColor(i) { const f = FEAT_TMP[i]; f.c = FEAT_COLORS[(FEAT_COLORS.indexOf(f.c) + 1) % FEAT_COLORS.length]; featRedraw(); }
function featIcon(i) { openIcons(n => { FEAT_TMP[i].i = n || 'tag'; featRedraw(); }, FEAT_TMP[i].i); }
async function featSave() {
  const l = FEAT_TMP.map(f => ({ ...f, t: f.t.trim() })).filter(f => f.t);
  const seen = new Set(); const u = l.filter(f => !seen.has(f.t) && seen.add(f.t));
  try { await API.put('/api/admin/settings', { feats: { list: u } }); RAW.settings.feats = { list: u }; } catch (e) { toast(e.message, 1); return; }
  const keep = new Set(u.map(f => f.t));
  PE.badges = (PE.badges || []).filter(b => keep.has(b.t));
  FEAT_EDIT = false; featRedraw();
}
const soldFmt = n => n >= 10000 ? (n / 1000).toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + 'k' : n >= 1000 ? (n / 1000).toFixed(1).replace('.', ',').replace(',0', '') + 'k' : String(n);
function soldBox() {
  const q = PE.sold, p = pOf(PE.id), sim = q.mode === 'sim', num = (k, lb) => `<div class="fg" style="margin:0"><label>${lb}</label><input class="inp no-ico tnum" inputmode="numeric" value="${q[k]}" oninput="PE.sold.${k}=+this.value.replace(/\D/g,'')||0"></div>`;
  const opt = (arr, cur) => arr.map(([v, l]) => `<option value="${v}" ${cur === v ? 'selected' : ''}>${l}</option>`).join('');
  return `<div class="dw-sec"><h4>Lượt đã bán<span class="tnum muted" style="font-weight:500">${fmt0(p.soldShow)} hiển thị, ${fmt0(p.sold)} thực tế</span></h4>
    <div class="sold-row"><div class="fg" style="margin:0"><label>Cách hiển thị</label><div class="c-dd full left" id="peSoldMode"></div></div>
    ${sim ? `${num('base', 'Số bắt đầu')}${num('min', 'Tăng ngày, từ')}${num('max', 'Đến')}<div class="fg" style="margin:0"><label>Nhịp tăng</label><div class="c-dd full left" id="peSoldRh"></div></div>` : ''}</div></div>`;
}
const fmt0 = n => Number(n || 0).toLocaleString('vi-VN');
function peSoldDraw() {
  const e = $('#peSoldBox'); if (!e) return; e.innerHTML = soldBox();
  ddInit('peSoldMode', [{ value: 'real', label: 'Theo đơn thực tế' }, { value: 'sim', label: 'Tự tăng theo ngày' }], PE.sold.mode, v => { PE.sold.mode = v; peSoldDraw(); }); DD.peSoldMode.filter = false; ddRender('peSoldMode');
  if ($('#peSoldRh')) { ddInit('peSoldRh', [{ value: 'even', label: 'Đều' }, { value: 'weekend', label: 'Cuối tuần cao' }, { value: 'burst', label: 'Bùng nổ' }], PE.sold.rhythm, v => { PE.sold.rhythm = v; }); DD.peSoldRh.filter = false; ddRender('peSoldRh'); }
}
function peFeat(i, on) {
  const f = featList()[i]; PE.badges = (PE.badges || []).filter(b => b.t !== f.t);
  if (on) PE.badges.push({ t: f.t, i: f.i, c: f.c });
  PE.badges.sort((a, b) => { const FL = featList(), x = FL.findIndex(q => q.t === a.t), y = FL.findIndex(q => q.t === b.t); return (x < 0 ? 99 : x) - (y < 0 ? 99 : y); });
  pePv();
}
function pePv() {
  const e = $('#pePv'), p = pOf(PE.id); if (!e || !p) return;
  const q = { ...p, name: PE.name != null && PE.name !== '' ? PE.name : p.name, img: PE.img != null ? PE.img : p.img, badges: (PE.badges || []).filter(b => b.t.trim()), price: p.rprice || p.price || 0, stock: p.stock > 0 ? p.stock : 1 };
  e.innerHTML = '<span class="pe-prev-l">Xem trước thẻ</span><div class="pe-prev-c" inert>' + rowHtml(q) + '</div>';
}
function peBd() { const e = $('#peBdBox'); if (e) { e.innerHTML = badgeEditor() + '<div id="peSoldBox"></div>'; pePv(); peSoldDraw(); } }
const _openProduct = openProduct;
openProduct = function (id) {
  _openProduct(id); FEAT_EDIT = false; const p = pOf(id); if (!p) return; PE.sold = { mode: p.soldMode || 'real', base: p.soldBase || 0, min: p.soldMin || 0, max: p.soldMax || 0, rhythm: p.soldRhythm || 'even' }; PE.badges = parseBadges(p.badges).map(b => ({ t: b.t, i: b.i || '', c: b.c || '' }));
  const sec = [...$$('.dw-sec')].find(x => x.querySelector('h4') && viText(x.querySelector('h4')) === 'Thông tin'); if (sec) sec.insertAdjacentHTML('afterend', '<div id="peBdBox"></div>'); peBd();
};
const _peSave = peSave;
peSave = async function () {
  const q = PE.sold, b = { badges: PE.badges.filter(x => x.t.trim()), sold_mode: q.mode, sold_base: q.base, sold_min: Math.min(q.min, q.max), sold_max: Math.max(q.min, q.max), sold_rhythm: q.rhythm };
  try { await API.put('/api/admin/products/' + PE.id, b); } catch (e) { toast(e.message, 1); return; }
  await _peSave();
};

function initProfile() {
  const lo = $('#btnLogout'); if (!lo || $('#btnProfile')) return;
  lo.insertAdjacentHTML('beforebegin', `<button class="ctrl-btn ctrl-icon tip-bottom" id="btnProfile" data-tip="Tài khoản" aria-label="Tài khoản" style="display:none" onclick="openProfile()">${ic('user', 16)}</button>`);
  document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalProfile" onclick="if(event.target===this)closeModal('modalProfile')"><div class="modal" style="max-width:640px"><div class="modal-hdr"><span>Tài khoản</span>${kit.close("closeModal('modalProfile')")}</div><div class="modal-body" id="profBody"></div></div></div>
  <div class="modal-bg" id="modalIcons" onclick="if(event.target===this)closeModal('modalIcons')"><div class="modal" style="max-width:760px"><div class="modal-hdr"><span>Chọn icon</span>${kit.close("closeModal('modalIcons')")}</div><div class="modal-body"><div style="display:flex;gap:8px;align-items:center;margin-bottom:10px"><input id="icQ" class="inp-mini" style="flex:1;height:34px" placeholder="Tìm icon, ví dụ: shield" oninput="drawIcons(this.value)"><button type="button" class="icon-btn" style="flex:none" onclick="icUpload()" data-tip="Tải ảnh lên" aria-label="Tải ảnh lên">${ic('upload', 16)}</button><span class="muted tnum" style="font-size:12px" id="icCnt"></span></div><div class="ic-grid" id="icGrid"></div></div></div></div>`);
}
function openProfile() {
  if (!ME) return; const u = ME;
  $('#profBody').innerHTML = `<div class="prof-rows"><div><span>Tên đăng nhập</span><b>${esc(u.username)}</b></div><div><span>Số dư ví</span><b class="tnum">${fmt(S.me ? S.me.bal : u.balance)}</b></div>${u.phone ? `<div><span>Điện thoại</span><b class="tnum">${esc(u.phone)}</b></div>` : ''}</div>
  <div class="inline-err" id="pwErr"></div><div class="fg"><label>Mật khẩu hiện tại</label><input id="pwOld" class="inp no-ico" type="password" autocomplete="current-password"></div><div class="fg"><label>Mật khẩu mới</label><input id="pwNew" class="inp no-ico" type="password" autocomplete="new-password"></div><button class="btn btn-primary" onclick="savePw()">${ic('lock', 14)}Đổi mật khẩu</button>`;
  openModal('modalProfile');
}
async function savePw() {
  const er = $('#pwErr'); er.classList.remove('show');
  try { await API.post('/api/me/password', { old: $('#pwOld').value, new: $('#pwNew').value }); closeModal('modalProfile'); toast('Đã đổi mật khẩu'); } catch (e) { er.textContent = e.message; er.classList.add('show'); }
}
const _applyMe = applyMe;
applyMe = function () { _applyMe(); initProfile(); const b = $('#btnProfile'); if (b) b.style.display = ME && S.tab !== 'admin' ? '' : 'none'; };

const DD_IC = { shopSort: 'sort', hSt: 'filter', rtSt: 'filter', oUser: 'users', oSt: 'filter', oSort: 'sort', pCat: 'tag', pStk: 'box', pSort: 'sort', uSt: 'filter', uFr: 'globe', uSort: 'sort', xGate: 'bank', xMatch: 'link', wSt: 'filter' };
const _ddInit = ddInit;
const ST_IC = { completed: ['circle-check', 'var(--green)'], DONE: ['circle-check', 'var(--green)'], processing: ['timer', 'var(--amber)'], RUN: ['timer', 'var(--amber)'], failed: ['circle-alert', 'var(--red)'], FAIL: ['circle-alert', 'var(--red)'], partial: ['layers', 'var(--amber)'], refunded: ['rotate-ccw', 'var(--muted)'], REF: ['rotate-ccw', 'var(--muted)'], rejected: ['ban', 'var(--red)'], closed: ['lock', 'var(--muted)'], online: ['circle-check', 'var(--green)'], offline: ['power', 'var(--muted)'], blocked: ['ban', 'var(--red)'], pending: ['hourglass', 'var(--amber)'], in: ['circle-check', 'var(--green)'], low: ['circle-alert', 'var(--amber)'], out: ['ban', 'var(--red)'], hide: ['eye', 'var(--muted)'], new: ['sparkles', 'var(--brand)'] };
ddInit = function (id, options, value, onChange) { const k = DD_IC[id] || (/^(tpF|hTF)St$/.test(id) ? 'filter' : ''); if (k) options = options.map((o, i) => { const m = i > 0 && ST_IC[o.value]; return { ...o, icon: o.icon || `<span style="color:${m ? m[1] : 'var(--muted)'};display:inline-flex">${ic(m ? m[0] : k, 13)}</span>` }; }); _ddInit(id, options, value, onChange); };

function ruleModal() {
  if ($('#modalRules')) return;
  document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalRules" onclick="if(event.target===this)closeModal('modalRules')"><div class="modal" style="max-width:440px"><div class="modal-hdr"><span>${ic('wand-sparkles', 15)}Quy tắc giá</span>${kit.close("closeModal('modalRules')")}</div><div class="modal-body" style="display:flex;flex-direction:column;gap:14px">
    <div class="row2"><div class="fg" style="margin:0"><label>Lãi trên giá nhập</label><div class="sfx"><input class="inp no-ico tnum" id="rlPct" type="number" min="0" oninput="rulePrev()"><span>%</span></div></div><div class="fg" style="margin:0"><label>Làm tròn lên</label><div class="c-dd full left" id="rlStep"></div></div></div>
    <div class="box muted" style="font-size:13px" id="rlEx"></div>
    <div class="muted" style="font-size:12px">Sản phẩm có giá riêng thì giữ giá đó.</div></div>
    <div class="modal-foot" style="display:flex;justify-content:flex-end;gap:8px;padding:12px 16px;border-top:1px solid var(--border)">${kit.actions("closeModal('modalRules')", "rulesSave()")}</div></div></div>`);
}
var RL = { step: 1000 };
function rulePrev() { const pct = +$('#rlPct').value || 0, s = calcSteps(3000, pct, { ...CFG.pricing, mode: 'up', step: RL.step, minProfit: 0 }, 'retail'); $('#rlEx').innerHTML = `Ví dụ: vốn ${fmt(3000)}, cộng ${fmtPct(pct)} là ${fmt(Math.round(s.raw))}, làm tròn lên <b>${fmt(s.price)}</b>.`; }
function openRules() {
  ruleModal(); RL.step = +CFG.pricing.step || 1000; $('#rlPct').value = CFG.pricing.pct;
  ddInit('rlStep', [100, 500, 1000, 2000, 5000, 10000].map(v => ({ value: String(v), label: fmt(v) })), String(RL.step), v => { RL.step = +v; rulePrev(); }); DD.rlStep.filter = false; ddRender('rlStep');
  rulePrev(); openModal('modalRules');
}
async function rulesSave() {
  DR = clone(CFG); DR.pricing.pct = +$('#rlPct').value || 0; DR.pricing.step = RL.step;
  try { await API.put('/api/admin/settings', cfgToServer(DR, ['pricing'])); await Promise.all([loadSettings(), loadProducts(), loadSuppliers()]); await loadPublic(); applyShop(); loadShop(); closeModal('modalRules'); drawProducts(); toast('Đã lưu'); } catch (e) { toast(e.message, 1); }
}

const _openProduct2 = openProduct;
openProduct = function (id) {
  _openProduct2(id); const body = $('#drawer .dw-body'); if (!body || !pOf(id)) return; $('#drawer').classList.add('pe-fixed', 'pe-2col');
  const secs = [...body.children]; secs.forEach(x => { const h = x.querySelector && x.querySelector('h4'), t = h ? h.textContent : '';
    if (/^Thông tin/.test(t) && !x.classList.contains('pe-main')) x.classList.add('pe-info'); });
  const L = document.createElement('div'); L.className = 'pe-l'; secs.forEach(x => L.appendChild(x));
  const R = document.createElement('aside'); R.className = 'pe-r'; R.id = 'peAside';
  body.classList.add('pe-grid'); body.append(R, L);
  peAsideDraw();
  const dr = $('#drawer'); let q = 0; const go = () => { cancelAnimationFrame(q); q = requestAnimationFrame(peAsideDraw); };
  ['input', 'change', 'click'].forEach(ev => dr.addEventListener(ev, go));
};
function peAsideDraw() {
  const R = $('#peAside'); if (!R || !PE) return; const p = pOf(PE.id); if (!p) return;
  const w = PE[PE.who], auto = p.cost ? calcSteps(p.cost, rulePctOf(p, PE.who), CFG.pricing, PE.who).price : 0, price = w.mode === 'fixed' ? w.fixed : auto, pro = price - p.cost;
  const act = PE.src.filter(x => x.enabled), stock = p.sources.reduce((a, s, i) => a + (PE.src[i] && PE.src[i].enabled && s.usable ? (s.stock || 0) : 0), 0);
  const sold = p.sources.reduce((a, s) => a + (s.sold || 0), 0), s30 = p.sources.reduce((a, s) => a + (s.sold30 || 0), 0);
  if (!R.querySelector('#peKpi')) { const pv = $('#pePv'); R.innerHTML = '<div class="pv-h">Khách nhìn thấy</div><div id="pvSlot"></div><div class="pv-h">Số liệu</div><dl class="pv-kpi tnum" id="peKpi"></dl>'; if (pv) $('#pvSlot').appendChild(pv); }
  $('#peKpi').innerHTML = `<div><dt>Vốn</dt><dd>${p.cost ? fmt(p.cost) : '—'}</dd></div><div><dt>Lãi mỗi đơn</dt><dd style="color:${pro < 0 ? 'var(--red)' : 'var(--green)'}">${price ? sgn(pro) : '—'}${price && p.cost ? ' (' + fmtPct(pro / price * 100) + ')' : ''}</dd></div><div><dt>Tồn kho</dt><dd>${stock}</dd></div><div><dt>Nguồn đang bật</dt><dd>${act.length}/${PE.src.length}</dd></div><div><dt>Đã bán</dt><dd>${sold}</dd></div><div><dt>30 ngày qua</dt><dd>${s30}</dd></div>`;
  if ($('#pePv')) { pePv(); const w2 = $('#pePv .pe-prev-l'); if (w2) w2.remove(); }
}
(function () {
  const IC = { 'Hoàn tất': 'circle-check', 'Đã hồi phục': 'circle-check', 'Đang xử lý': 'timer', 'Đã phản hồi': 'reply', 'Đã tiếp nhận': 'inbox', 'Chờ phản hồi': 'timer', 'Một phần': 'layers', 'Lỗi': 'circle-alert', 'Đang lỗi': 'circle-alert', 'Không phản hồi': 'circle-alert', 'Đã hoàn': 'rotate-ccw', 'Từ chối': 'ban', 'Bị từ chối': 'ban', 'Đã đóng': 'lock', 'Chờ thanh toán': 'hourglass', 'Hết hạn': 'circle-alert', 'Đang treo': 'circle-alert', 'Ổn': 'circle-check', 'Đang lỗ': 'circle-alert', 'Lãi mỏng': 'circle-alert' };
  window.stTxt = function (cls, txt) { const k = IC[txt]; return `<span class="st-txt ${cls}">${k ? `<span class="st-ic">${ic(k, 12)}</span>` : '<i></i>'}${esc(txt)}</span>`; };
})();

const _openProduct3 = openProduct;
openProduct = function (id) {
  _openProduct3(id); const L = $('#drawer .pe-l'); if (!L || L.querySelector('.pe-tabs')) return;
  const n = (pOf(id) && pOf(id).sources.length) || 0, T = [['info', 'Thông tin'], ['feat', 'Đặc điểm'], ['sold', 'Lượt bán'], ['sup', 'Nguồn hàng' + (n ? ' ' + n : '')]];
  L.dataset.tab = 'info';
  const FT = $('#drawer .dw-foot');
  if (FT && !FT.querySelector('.pe-fx')) FT.insertAdjacentHTML('afterbegin', `<span class="pe-fx"><button type="button" class="btn btn-ghost btn-sm pe-del" onclick="closeDrawer();prodDel([${id}])">${ic('trash-2', 14)}Xóa sản phẩm</button><button type="button" class="btn btn-ghost btn-sm pe-stk" onclick="closeDrawer();prodStock(${id})">${ic('package', 14)}Nhập kho thủ công</button></span>`);
  L.insertAdjacentHTML('afterbegin', `<div class="utabs pe-tabs" role="tablist">${T.map(([k, l], i) => `<button type="button" role="tab" class="${i ? '' : 'on'}" aria-selected="${!i}" data-k="${k}">${l}</button>`).join('')}</div>`);
  L.querySelector('.pe-tabs').addEventListener('click', e => { const b = e.target.closest('button[data-k]'); if (!b) return; L.dataset.tab = b.dataset.k; L.querySelectorAll('.pe-tabs button').forEach(x => { const on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', on); }); const m = L.parentElement; if (m) m.scrollTop = 0; });
};
