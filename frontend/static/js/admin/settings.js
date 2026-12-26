'use strict';

CFG_TABS = [['bank', 'Thanh toán', 'bank', 'bank'], ['wallet', 'Ví và thưởng', 'wallet', 'wallet'], ['shop', 'Cửa hàng', 'bag', 'shop'], ['ops', 'Bán hàng', 'box', 'ops'], ['tg', 'Thông báo', 'bell', 'tg'], ['audit', 'Nhật ký', 'file', '']];
MODE_L.nine = 'Đuôi 9';
S.cfgTab = 'bank';
const BIN = { 'MB Bank': '970422', 'Vietcombank': '970436', 'ACB': '970416', 'TPBank': '970423', 'BIDV': '970418', 'Techcombank': '970407', 'VPBank': '970432', 'Sacombank': '970403', 'VietinBank': '970415', 'Agribank': '970405' };
const catList = () => (DR.shop && DR.shop.categories) || CATS || [];

function panePrice() {
  return SEC('percent', 'Giá bán', `
    <div class="row2">${F('Lãi trên giá nhập', IN('pricing.pct', { t: 'n', type: 'number', sfx: '%' }))}${F('Làm tròn lên bội số', '<div class="c-dd full left" id="cfg_step"></div>')}</div>
    <div class="box muted" style="font-size:13px" id="priceEx"></div>
    <div class="muted" style="font-size:12px">Sản phẩm nào nhập giá riêng ở mục Sản phẩm thì giữ giá đó.</div>`) +
    `<div class="impact"><span class="il">${ic('tag')}<span id="impTxt"></span></span><button class="btn btn-ghost btn-sm" id="impBtn" onclick="showDiff()">${ic('eye', 13)}Xem</button></div>`;
}
function supContact(s) {
  const c = (s.contact || '').trim();
  if (!c) return `<div class="sup-ct muted"><span>Liên hệ: chưa có</span><button type="button" class="cell-link" onclick="openSup(${s.id})">Nhập</button></div>`;
  const url = /^https?:\/\//i.test(c) ? c : /^@[\w]{3,}$/.test(c) ? 'https://t.me/' + c.slice(1) : /^\+?[\d .]{8,}$/.test(c) ? 'tel:' + c.replace(/[^\d+]/g, '') : '';
  return `<div class="sup-ct muted"><span>Liên hệ:</span>${url ? `<a class="cell-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(c.replace(/^https?:\/\/(www\.)?/i, ''))}</a>` : `<span style="color:var(--text)">${esc(c)}</span>`}</div>`;
}
function supCard(s, i) {
  const k = KINDS.find(x => x.kind === s.kind) || { label: s.kind, needs_key: false };
  const needKey = k.needs_key && !s.key_set;
  const st = !s.enabled ? stTxt('st-idle', 'Tắt') : s.status === 'err' ? stTxt('st-err', 'Lỗi') : s.status === 'new' ? stTxt('st-wait', 'Chưa đồng bộ') : stTxt('st-ok', 'Hoạt động');
  const low = s.enabled && s.balance < s.warn_balance;
  return `<div class="sup-card ${s.enabled ? '' : 'off'}" data-sid="${s.id}">
    <div class="sup-top" style="cursor:pointer" onclick="if(!event.target.closest('.sw-hit,.icon-btn,button'))supItems(${s.id})"><span class="sup-ic">${kit.src(s.id, 28, s)}</span><div style="flex:1;min-width:0"><div class="sn ellip">${esc(s.name)}</div><div class="muted" style="font-size:12px">${esc(k.label)}</div></div>${s.enabled && s.status !== 'ok' ? st : ''}<span class="sw-hit" data-tap-ok><span class="switch ${s.enabled ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!s.enabled}" aria-label="Bật nguồn" onclick="supToggle(${s.id},${s.enabled ? 0 : 1})"></span></span></div>
    <div class="sup-stats">${s.kind === 'local' ? '<div><small>Ví</small><b>Không dùng</b></div><div><small>Độ trễ</small><b>Không có</b></div>' : `<div><small>Ví</small><b class="tnum" style="${low ? 'color:var(--red)' : ''}">${fmt(s.balance)}</b></div><div><small>Độ trễ</small><b class="tnum">${s.latency_ms ? s.latency_ms + 'ms' : '—'}</b></div>`}<div><small>Mã hàng</small><b class="tnum">${s.in_stock}/${s.live}</b></div><div><small>Đồng bộ</small><b class="tnum">${s.last_sync ? rel(ms(s.last_sync)) : '—'}</b></div></div>
    ${s.kind === 'local' ? '' : supContact(s)}${needKey ? `<div class="sup-new">${ic('key', 12)} Chưa nhập API key</div>` : ''}${s.last_error && s.status === 'err' ? `<div class="sup-err">${esc(s.last_error)}</div>` : ''}
    <div class="sup-foot">${s.kind === 'local' ? `<button class="icon-btn" onclick="supLocal(${s.id})" data-tip="Nhập kho" aria-label="Nhập kho">${ic('plus', 15)}</button>` : ""}<button class="icon-btn" onclick="supItems(${s.id})" data-tip="Mã hàng" aria-label="Mã hàng">${ic('box', 15)}</button><button class="icon-btn" onclick="openSup(${s.id})" data-tip="Sửa" aria-label="Sửa">${ic('edit', 15)}</button><button class="icon-btn" onclick="go('admin','biz');bizView('sup')" data-tip="Xem lãi lỗ" aria-label="Xem lãi lỗ">${ic('trend', 15)}</button>${kit.del(`supDel(${s.id})`, 'Xóa', 'margin-left:auto')}</div></div>`;
}
function paneSup() {
  const SV = SUPS.filter(s => s.kind !== 'local'), act = SV.filter(s => s.enabled), days = OV && OV.days_left != null ? OV.days_left : null;
  return SEC('truck', 'Nguồn hàng', `
    <div class="row3"><div class="box"><div class="muted" style="font-size:12px">Đang bật</div><div class="tnum" style="font-weight:500;margin-top:2px">${act.length}/${SV.length}</div></div><div class="box"><div class="muted" style="font-size:12px">Tổng ví</div><div class="tnum" style="font-weight:500;margin-top:2px">${fmt(SUP.balance)}</div></div><div class="box"><div class="muted" style="font-size:12px">Đủ dùng</div><div class="tnum" style="font-weight:500;margin-top:2px">${days == null || days >= 99 ? '—' : '~' + Math.floor(days) + ' ngày'}</div></div></div>
    <div class="sup-list">${SV.map(supCard).join('')}<button class="sup-add" onclick="openSup()">${ic('plus', 14)}Thêm nguồn hàng</button></div>`) +
    SEC('sliders', 'Chọn nguồn hàng', `<div class="muted" style="font-size:13px;line-height:1.5">Khi sản phẩm có nhiều nguồn. Nguồn hết hàng hoặc lỗi luôn được bỏ qua.</div>`, '<div class="c-dd left" id="cfg_route" style="width:180px"></div>');
}
async function supToggle(id, on) { try { await API.put('/api/admin/suppliers/' + id, { enabled: on }); await loadSuppliers(); renderCfgKeep(); updateSupChips(); toast(on ? 'Đã bật' : 'Đã tắt'); } catch (e) { toast(e.message, 1); } }
async function supSync(b, id) { const h = b.innerHTML; b.disabled = true; b.innerHTML = spin() + 'Đang lấy'; try { await API.post('/api/admin/suppliers/' + id + '/sync'); await loadSuppliers(); renderCfgKeep(); updateSupChips(); 0; } catch (e) { toast(e.message, 1); b.disabled = false; b.innerHTML = h; } }
function supDel(id) { const s = SUPS.find(x => x.id === id); confirmBox({ title: 'Xóa nguồn hàng', body: `${s.name}: sản phẩm chỉ có nguồn này sẽ hết hàng. Nếu đã có đơn, nguồn chỉ bị tắt.`, ok: 'Xóa', danger: 1, onOk: async () => { try { const d = await API.del('/api/admin/suppliers/' + id); await loadSuppliers(); renderCfgKeep(); toast(d.archived ? 'Đã tắt, giữ lịch sử đơn' : 'Đã xóa'); } catch (e) { toast(e.message, 1); } } }); }
var spEdit = null;
function openSup(id) {
  spEdit = id ? SUPS.find(x => x.id === id) : null; $('#spErr').classList.remove('show');
  $('#spTitle').textContent = spEdit ? 'Sửa nguồn hàng' : 'Thêm nguồn hàng';
  const kinds = KINDS.filter(k => k.kind !== 'local').map(k => ({ value: k.kind, label: k.label }));
  ddInit('spKind', kinds, spEdit ? spEdit.kind : (kinds[0] && kinds[0].value), v => spKindChange(v)); DD.spKind.filter = false; ddRender('spKind');
  $('#spKind').style.pointerEvents = spEdit ? 'none' : ''; $('#spKind').style.opacity = spEdit ? .6 : '';
  $('#spName').value = spEdit ? spEdit.name : ''; $('#spUrl').value = spEdit ? spEdit.base_url : ''; $('#spKey').value = ''; $('#spContact').value = spEdit ? (spEdit.contact || '') : ''; $('#spPri').value = spEdit ? spEdit.priority : (Math.max(0, ...SUPS.map(s => s.priority)) + 1); $('#spWarn').value = fmtN(spEdit ? spEdit.warn_balance : 2000000);
  SPEC.form(spEdit);
  spKindChange(ddVal('spKind'), true); openModal('modalSup'); setTimeout(() => $('#spName').focus(), 60);
}
function spKindChange(v, keep) {
  const k = KINDS.find(x => x.kind === v) || {}; $('#spUrlRow').style.display = k.default_url !== undefined && k.default_url !== '' || k.needs_key ? '' : 'none'; $('#spKeyRow').style.display = k.needs_key ? '' : 'none';
  $('#spKey').placeholder = spEdit && spEdit.key_set ? 'Giữ nguyên' : ''; if (!keep || !$('#spUrl').value) $('#spUrl').value = spEdit ? spEdit.base_url : (k.default_url || ''); if (!spEdit && !$('#spName').value.trim()) $('#spName').dataset.def = k.label || ''; if (!spEdit) $('#spContact').value = k.default_contact || '';
}
$('#spWarn').addEventListener('input', e => { const v = parseN(e.target.value); e.target.value = v ? fmtN(v) : ''; });
async function supSave() {
  const er = $('#spErr'); er.classList.remove('show');
  const tags = SPEC.value(), b = { tags, name: $('#spName').value.trim() || ($('#spName').dataset.def || ''), base_url: $('#spUrl').value.trim(), priority: +$('#spPri').value || 10, contact: $('#spContact').value.trim(), warn_balance: parseN($('#spWarn').value) };
  if ($('#spKey').value.trim()) b.api_key = $('#spKey').value.trim();
  try {
    if (spEdit) await API.put('/api/admin/suppliers/' + spEdit.id, b); else await API.post('/api/admin/suppliers', { ...b, kind: ddVal('spKind') });
    const sid = spEdit ? spEdit.id : 0; closeModal('modalSup'); await loadSuppliers(); renderCfgKeep(); updateSupChips();
    const sv = SUPS.find(x => x.id === sid) || SUPS.find(x => x.name === b.name);
    if (b.api_key && sv) { toast(sv.key_set ? 'Đã lưu key, đang kiểm tra kết nối' : 'Key chưa được lưu, hãy thử lại', !sv.key_set);
      if (sv.key_set) { try { const r = await API.post('/api/admin/suppliers/' + sv.id + '/sync', {}); await loadSuppliers(); renderCfgKeep(); updateSupChips(); const n = SUPS.find(x => x.id === sv.id); toast(n && n.status === 'ok' ? `Kết nối thành công, ${n.live} mã hàng, ví ${fmt(n.balance)}đ` : 'Kết nối lỗi: ' + ((n && n.last_error) || 'không rõ'), !(n && n.status === 'ok')); } catch (e) { await loadSuppliers(); renderCfgKeep(); toast('Kết nối lỗi: ' + e.message, 1); } }
    } else toast('Đã lưu');
  } catch (e) { er.textContent = e.message; er.classList.add('show'); }
}
async function supItems(sid) {
  const s = SUPS.find(x => x.id === sid); let d; drawerLoading(`${ic('box', 15)}<span>${esc(s.name)}</span>`, 'dw-wide'); try { d = await API.get('/api/admin/suppliers/' + sid + '/items'); } catch (e) { closeDrawer(); toast(e.message, 1); return; }
  const items = d.items, draw = q => {
    const l = filterRows(items, q, ['title', 'code', 'product_name'], {});
    return l.length ? l.map(i => `<tr class="${i.present ? '' : 'muted'}"><td><div style="font-weight:500">${esc(i.title)}</div><div class="muted tnum" style="font-size:12px">${esc(i.code)}${i.present ? '' : ', đã gỡ'}</div></td><td class="num tnum">${fmt(i.cost)}</td><td class="num tnum">${i.stock}</td><td class="it-p">${i.product_name ? `<span>${esc(i.product_name)}</span>` : '<span class="bdg bdg-warn">Chưa gắn</span>'}</td><td class="w40"><span class="sw-hit" data-tap-ok><span class="switch ${i.use ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!i.use}" aria-label="Lấy mã hàng này về tab Sản phẩm" onclick="itemUse(${i.id},${sid},${i.use ? 0 : 1})"></span></span></td><td class="w40"><button class="icon-btn" onclick="itemMap(${i.id},${sid})" data-tip="Gắn sản phẩm" aria-label="Gắn sản phẩm">${ic('link', 14)}</button></td></tr>`).join('') : `<tr><td colspan="6"><div class="empty">Không có mã hàng</div></td></tr>`;
  };
  openDrawer(dwHdr(`${ic('box', 15)}<span class="ellip">${esc(s.name)}</span><span class="tnum muted" style="font-weight:500">${items.length}</span>`) + `<div class="dw-body" style="display:block"><div class="muted" style="font-size:13px;margin-bottom:8px">Bật: mã hàng được đưa vào tab Sản phẩm để bán. Tắt: không lấy về. Nút Hiện trong tab Sản phẩm là việc riêng, quyết định khách có thấy hay không.</div><div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px"><button type="button" class="btn btn-ghost btn-sm" onclick="itemsUseAll(${sid},1)">Lấy các mục đang lọc</button><button type="button" class="btn btn-ghost btn-sm" onclick="itemsUseAll(${sid},0)">Bỏ các mục đang lọc</button></div><input class="inp no-ico" style="width:100%;margin-bottom:10px" id="itQ" placeholder="Tìm mã hàng" oninput="$('#itBody').innerHTML=window._itDraw(this.value)"><table class="tbl-mini it-t"><thead><tr><th>Mã hàng</th><th class="num">Vốn</th><th class="num">Tồn</th><th class="it-p">Sản phẩm</th><th>Lấy về</th><th></th></tr></thead><tbody id="itBody">${draw('')}</tbody></table></div>`);
  window._itDraw = draw; window._itItems = items; document.getElementById('drawer').classList.add('dw-wide');
}
async function itemUse(iid, sid, on) { try { await API.post('/api/admin/items/' + iid + '/use', { on: !!on }); await loadProducts(); supItems(sid); if (typeof drawProducts === 'function') drawProducts(); } catch (e) { toast(e.message, 1); } }
async function itemsUseAll(sid, on) {
  const q = ($('#itQ') || {}).value || '', l = filterRows(window._itItems || [], q, ['title', 'code', 'product_name'], {}).filter(i => !!i.use !== !!on).map(i => i.id);
  if (!l.length) { toast('Không có mã hàng nào cần đổi'); return; }
  confirmBox({ title: on ? 'Lấy về ' + l.length + ' mã hàng' : 'Bỏ ' + l.length + ' mã hàng', body: on ? 'Các mã hàng đang lọc sẽ được đưa vào tab Sản phẩm.' : 'Các mã hàng đang lọc sẽ bị bỏ khỏi tab Sản phẩm. Sản phẩm không còn nguồn nào và chưa có đơn sẽ bị xóa; đã có đơn thì được lưu trữ.', ok: on ? 'Lấy về' : 'Bỏ', danger: !on, onOk: async () => { try { const d = await API.post('/api/admin/suppliers/' + sid + '/items/use', { on: !!on, ids: l }); toast('Đã đổi ' + d.n + ' mã hàng'); await loadProducts(); supItems(sid); if (typeof drawProducts === 'function') drawProducts(); } catch (e) { toast(e.message, 1); } } });
}
function itemMap(iid, sid) {
  const o = PRODUCTS.filter(p => !p.archived);
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:14px"><label>Gắn vào sản phẩm</label><div class="c-dd full left" id="imDd"></div></div>`;
  ddInit('imDd', o.map(p => ({ value: String(p.id), label: p.name })), String(o[0]?.id || '')); DD.imDd.filter = false; ddRender('imDd');
  confirmBox({ title: 'Gắn mã hàng', body: 'Mã hàng này sẽ là một nguồn của sản phẩm.', ok: 'Gắn', keepExtra: true, onOk: async () => { try { await API.post('/api/admin/items/' + iid + '/map', { product_id: +ddVal('imDd') }); 0; await loadProducts(); supItems(sid); } catch (e) { toast(e.message, 1); } } });
}

function paneBank() {
  const b = DR.bank, pub = SITE(), hook = pub + '/api/pay/webhook';
  const PW = (k, v, set) => `<input class="inp no-ico" type="password" data-k="${k}" data-t="s" value="${esc(v)}" placeholder="${set ? 'Giữ nguyên' : ''}" autocomplete="new-password">`;
  return `<div class="bank-grid"><div class="bank-col">` + SEC('bank', 'Tài khoản nhận', `
    <div class="row2">${F('Ngân hàng', '<div class="c-dd full left" id="cfg_bank"></div>')}${F('Số tài khoản', IN('bank.stk', { t: 'raw' }))}</div>
    <div class="row2">${F('Chủ tài khoản', IN('bank.owner'))}${F('Hết hạn mã nạp', IN('bank.expire', { t: 'n', type: 'number', sfx: 'giây' }))}</div>`) +
    SEC('bank', 'Tự động nhận tiền', `
    <div class="row2">${F('Tên đăng nhập', IN('bank.vcbLogin'))}${F('Mật khẩu', PW('bank.vcbPass', b.vcbPass, b.vcbPassSet))}</div>
    <div class="row2">${F('Browser ID', `<div style="display:flex;gap:6px">${IN('bank.vcbDevice')}<button class="btn btn-ghost btn-sm" style="height:var(--h-ctrl);white-space:nowrap" onclick="grabBrowserId()">${ic('refresh-cw', 13)}Lấy ID</button></div>`)}${F('Token webhook', PW('bank.token', b.token, b.tokenSet))}</div>
    ${F('Webhook', `<div style="display:flex;gap:6px"><input class="inp no-ico" value="${esc(hook)}" readonly aria-label="Webhook"><button class="btn btn-ghost btn-sm" onclick="copyTxt('${esc(hook)}')" aria-label="Sao chép">${ic('copy', 13)}</button></div>`)}`,
    `<button class="btn btn-ghost btn-sm" onclick="testBank(this)">${ic('activity', 13)}Kiểm tra đăng nhập</button>`) +
    `</div><div class="sec"><div class="sec-h"><span>${ic('eye', 15)}Xem trước</span></div><div class="sec-b" style="align-items:center;text-align:center"><div class="qr-wrap" style="width:170px;height:170px;padding:6px;background:#fff;border:1px solid var(--border);border-radius:10px" id="bpQr"></div><div style="font-weight:500" id="bpBank">${esc(b.bank)}</div><div class="tnum" style="font-size:13px" id="bpStk">${esc(b.stk)}</div><div class="muted" style="font-size:12px" id="bpOwner">${esc(b.owner)}</div></div></div></div>`;
}
async function grabBrowserId() {
  try {
    const raw = [navigator.userAgent, navigator.language, screen.width + 'x' + screen.height, screen.colorDepth, new Date().getTimezoneOffset(), navigator.hardwareConcurrency || ''].join('|');
    const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw)), id = [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 32);
    const el = document.querySelector('[data-k="bank.vcbDevice"]'); el.value = id; el.dispatchEvent(new Event('input', { bubbles: true }));
  } catch (e) { toast('Không tạo được Browser ID', 1); }
}
function bankPreview() {
  const b = DR.bank, e = $('#bpQr'); if (!e) return; const bin = BIN[b.bank] || '970422';
  if (!b.stk) { e.innerHTML = `<div class="empty" style="padding:30px 0">Chưa có STK</div>`; return; }
  const key = bin + '|' + b.stk; if (e.dataset.k === key) return; e.dataset.k = key;
  API.get('/api/admin/bank-qr?bin=' + bin + '&stk=' + encodeURIComponent(b.stk)).then(r => { if (e.dataset.k === key) e.innerHTML = `<img src="${r.qr}" alt="Mã QR mẫu" style="width:100%;height:100%;object-fit:contain">`; }).catch(() => { e.innerHTML = ''; });
}
function paneWallet() {
  const w = DR.wallet;
  return SEC('wallet', 'Nạp tiền', `<div class="row3">${F('Nạp tối thiểu', IN('wallet.minTopup', { t: 'money', sfx: 'đ' }))}${F('Nạp tối đa', IN('wallet.maxTopup', { t: 'money', sfx: 'đ' }))}${F('Thưởng mặc định', IN('wallet.bonusDef', { t: 'n', type: 'number', sfx: '%' }))}</div>`) +
    SEC('trend', 'Bậc thưởng', `<table class="tbl-mini"><thead><tr><th>Nạp từ</th><th style="width:130px">Thưởng</th><th style="width:40px"></th></tr></thead><tbody>${w.tiers.map((t, i) => `<tr><td><div class="sfx"><input class="inp no-ico tnum" data-k="wallet.tiers.${i}.from" data-t="money" value="${fmtN(t.from)}" inputmode="numeric"><span>đ</span></div></td><td><div class="sfx"><input class="inp no-ico tnum" type="number" data-k="wallet.tiers.${i}.pct" data-t="n" value="${t.pct}"><span>%</span></div></td><td>${kit.del(`DR.wallet.tiers.splice(${i},1);renderCfg();cfgChanged()`, 'Xóa bậc')}</td></tr>`).join('')}</tbody></table>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px"><button class="btn btn-ghost btn-sm" onclick="DR.wallet.tiers.push({from:(DR.wallet.tiers.at(-1)?.from||0)*2||100000,pct:(DR.wallet.tiers.at(-1)?.pct||0)+2});renderCfg();cfgChanged()">${ic('plus', 13)}Thêm bậc</button><span class="muted tnum" style="font-size:12px" id="tierPrev"></span></div>`, '') +
    SEC('users', 'Phân hạng khách', `<div class="row2">${F('Vàng, đã mua từ', IN('wallet.custMid', { t: 'money', sfx: 'đ' }))}${F('Kim cương, đã mua từ', IN('wallet.custBig', { t: 'money', sfx: 'đ' }))}</div>`, '');
}
function paneShop() {
  const cats = catList(), P = {};
  P.cats = SEC('tag', 'Danh mục', `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center" id="catChips">${cats.map((c, i) => `<span class="chip">${esc(c)}<button onclick="catDel(${i})" aria-label="Xóa">${ic('x', 11)}</button></span>`).join('')}<span class="cat-add"><input class="inp no-ico" id="catNew" placeholder="Thêm danh mục" onkeydown="if(event.key==='Enter'){event.preventDefault();catAdd()}"><button class="icon-btn" onclick="catAdd()" data-tip="Thêm" aria-label="Thêm danh mục">${ic('plus', 14)}</button></span></div>`);
  P.plat = SEC('palette', 'Nền tảng', platRows());
  P.hero = FOLDS('image', 'Banner đầu trang', `${SW('shop.heroOn', 'Hiện banner trên trang khách', 'eye')}${F('Tiêu đề', IN('shop.heroTitle'))}${F('Mô tả', `<textarea class="inp no-ico" data-k="shop.heroSub" data-t="s" rows="2" style="resize:vertical">${esc(DR.shop.heroSub)}</textarea>`)}${F('Ý nổi bật, mỗi dòng một ý, {gia} là giá thấp nhất', `<textarea class="inp no-ico" data-k="shop.heroPerks" data-t="s" rows="4" style="resize:vertical">${esc(DR.shop.heroPerks)}</textarea>`)}<div class="row2">${F('Chữ nút chính', IN('shop.heroBtn'))}${F('Chữ nút hỗ trợ', IN('shop.heroHelp'))}</div>${F('Hướng dẫn hỗ trợ, mỗi dòng một bước', `<textarea class="inp no-ico" data-k="shop.helpSteps" data-t="s" rows="4" style="resize:vertical">${esc(DR.shop.helpSteps)}</textarea>`)}`, '');
  P.notice = FOLDS('bell', 'Thông báo trang chủ', `${SW('shop.noticeOn', 'Hiện khi khách vào', 'bell')}${F('Tiêu đề', IN('shop.noticeTitle'))}${F('Nội dung', `<textarea class="inp no-ico" data-k="shop.noticeBody" data-t="s" rows="3" style="resize:vertical">${esc(DR.shop.noticeBody)}</textarea>`)}`, `<button class="btn btn-ghost btn-sm" onclick="$('#ntTitle').textContent=DR.shop.noticeTitle;$('#ntBody').textContent=DR.shop.noticeBody;openModal('modalNotice')">${ic('eye', 13)}Xem trước</button>`);
  P.maint = SEC('alert', 'Bảo trì', SW('shop.maint', 'Tạm ngừng nhận đơn', 'ban'));
  P.g = gSection(); P.glass = SEC('layers', 'Gương mờ', GLASS.pane());
  return ['hero', 'glass', 'plat', 'notice', 'maint', 'g'].map(k => P[k]).join('');
}
const FOLDS = (ico, t, body, right) => SEC(ico, t, body, right);
function platRows() {
  const src = PRODUCTS.length ? PRODUCTS.filter(p => !p.archived) : SHOP, ov = DR.shop.platforms || {}, seen = new Map();
  src.forEach(p => { const b = pfBase(p); if (!seen.has(b.k)) seen.set(b.k, { b, name: p.name }); });
  if (!seen.size) return '<div class="muted" style="font-size:13px">Chưa có sản phẩm</div>';
  const rows = [...seen.values()].map(({ b, name }) => {
    const o = ov[b.k] || {}, pf = pfOf({ name }, ov), has = !!(o.n || o.icon);
    return `<tr><td><span class="plat-id"><span class="plat-lg">${pfLogo(pf, 22)}</span>${esc(b.n)}</span></td><td><input class="inp no-ico" value="${esc(o.n || '')}" placeholder="${esc(b.n)}" maxlength="30" aria-label="Tên hiển thị ${esc(b.n)}" onchange="platSet('${b.k}','n',this.value)"></td><td class="u-act"><button class="icon-btn" onclick="platIcon('${b.k}')" data-tip="Chọn biểu tượng" aria-label="Chọn biểu tượng">${ic('palette', 14)}</button>${has ? `<button class="icon-btn" onclick="platReset('${b.k}')" data-tip="Về mặc định" aria-label="Về mặc định">${ic('rotate-ccw', 14)}</button>` : ''}</td></tr>`;
  }).join('');
  return `<table class="tbl-mini plat-t"><thead><tr><th>Nền tảng <button type="button" class="bz-q" data-help="Nền tảng được nhận từ tên sản phẩm. Đặt tên hoặc biểu tượng riêng ở đây; để trống thì dùng tên và logo có sẵn. Biểu tượng đặt riêng trong từng sản phẩm được ưu tiên hơn." aria-label="Giải thích">${ic('circle-question-mark', 12)}</button></th><th>Tên hiển thị</th><th style="width:76px"></th></tr></thead><tbody>${rows}</tbody></table>`;
}
function platSet(k, f, v) { const m = (DR.shop.platforms = DR.shop.platforms || {}); const o = (m[k] = m[k] || { n: '', icon: '' }); o[f] = String(v || '').trim(); if (!o.n && !o.icon) delete m[k]; renderCfg(); cfgChanged(); }
function platIcon(k) { openIcons(n => platSet(k, 'icon', n || ''), ((DR.shop.platforms || {})[k] || {}).icon || ''); }
function platReset(k) { delete (DR.shop.platforms || {})[k]; renderCfg(); cfgChanged(); }
function catAdd() { const v = $('#catNew').value.trim(); if (!v) return; if (DR.shop.categories.includes(v)) { toast('Danh mục đã có', 1); return; } DR.shop.categories.push(v); DR.pricing.cats[v] = null; renderCfg(); cfgChanged(); }
function catDel(i) { const c = DR.shop.categories[i]; if (PRODUCTS.some(p => p.cat === c)) { toast('Còn sản phẩm thuộc danh mục này', 1); return; } DR.shop.categories.splice(i, 1); delete DR.pricing.cats[c]; renderCfg(); cfgChanged(); }
const GID_RE = /[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com/i;
function gSection() {
  const g = DR.shop.gid || '', saved = GID_RE.test((CFG.shop || {}).gid || ''), okG = GID_RE.test(g), origin = SITE();
  const help = `Tạo OAuth client loại Web trong Google Cloud, thêm địa chỉ ${origin} vào Authorized JavaScript origins, rồi dán Client ID vào ô này. Dán cả đoạn cũng được, hệ thống tự lấy Client ID.`;
  return SEC('user', 'Đăng nhập bằng Google', `<div class="g-row"><input class="inp no-ico" data-k="shop.gid" data-t="s" value="${esc(g)}" placeholder="Client ID: xxxx.apps.googleusercontent.com" oninput="gidClean(this)" autocomplete="off"><button type="button" class="bz-q" data-help="${esc(help)}" aria-label="Hướng dẫn">${ic('circle-question-mark', 13)}</button><button class="btn btn-ghost btn-sm" style="width:auto" onclick="gidPreview()" ${saved ? '' : 'disabled'}>${ic('eye', 13)}Xem thử</button></div><div class="muted" id="gidSt" style="font-size:12px">${g ? (okG ? 'Đúng định dạng. Bấm Lưu để áp dụng.' : 'Chưa đúng định dạng Client ID') : saved ? 'Nút Google đang hiện' : 'Nút Google đang ẩn'}</div><span id="gidState" hidden></span>`);
}
function gidPreview() { openAuth('login'); }
function bulkOpen() {
  const AU = [['all', 'Tất cả'], ['balance', 'Có dư'], ['buyers', 'Từng mua'], ['idle', 'Ngưng mua']];
  if (!$('#modalBulk')) document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalBulk" onclick="if(event.target===this)closeModal('modalBulk')"><div class="modal" style="max-width:760px"><div class="modal-hdr"><span>Gửi thư hàng loạt</span>${kit.close("closeModal('modalBulk')")}</div><div class="modal-body" style="display:flex;flex-direction:column;gap:10px"></div></div></div>`);
  $('#modalBulk .modal-body').innerHTML = `<div class="seg" id="mbAud" style="width:100%">${AU.map((a, i) => `<button type="button" data-k="${a[0]}" class="${i ? '' : 'on'}" onclick="mbAud('${a[0]}')">${a[1]}</button>`).join('')}</div><div class="muted" id="mbCnt" style="font-size:12px"></div>
    <input class="inp no-ico" id="mbSub" maxlength="150" placeholder="Tiêu đề"><textarea class="inp" id="mbBody" rows="5" maxlength="5000" placeholder="Nội dung thư" style="height:auto;min-height:110px;padding-top:8px"></textarea>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><button class="btn btn-primary btn-sm" style="width:auto" onclick="mbSend()">${ic('send', 13)}Gửi thư</button><span class="muted" id="mbProg" style="font-size:12px"></span></div>`;
  mbKind = 'all'; openModal('modalBulk'); mbAud();
}
var mbKind = 'all';
function gidClean(el) { const mt = String(el.value).match(GID_RE); if (mt && mt[0] !== el.value) { el.value = mt[0]; } DR.shop.gid = el.value.trim(); const st = $('#gidSt'); if (st) st.textContent = !el.value ? '' : GID_RE.test(el.value) ? 'Đúng định dạng. Bấm Lưu để bật nút.' : 'Chưa đúng định dạng Client ID'; cfgChanged('shop'); }
async function mailTest(b) {
  const st = $('#mailSt'); if (!st) return; b.disabled = true; st.textContent = 'Đang gửi';
  try { const d = await API.post('/api/admin/mail/test', { user: DR.tg.mail.user, pass: DR.tg.mail.pass, from_name: DR.tg.mail.fromName, to: DR.tg.mail.owner }); st.textContent = d.ok ? 'Đã gửi thư thử tới ' + d.to + '. Kiểm tra hộp thư rồi bấm Lưu.' : d.error; st.style.color = d.ok ? 'var(--green)' : 'var(--red)'; }
  catch (e) { st.textContent = e.message; st.style.color = 'var(--red)'; } finally { b.disabled = false; }
}
async function mbAud(k) { mbKind = k || mbKind; $$('#mbAud button').forEach(b => b.classList.toggle('on', b.dataset.k === mbKind)); try { const d = await API.get('/api/admin/mail/audience?kind=' + mbKind); $('#mbCnt').textContent = d.count + ' khách có Gmail' + (d.ready ? '' : '. Chưa bật gửi thư, hãy lưu cấu hình Gmail trước'); } catch (e) { } }
function mbSend() {
  const s = ($('#mbSub').value || '').trim(), b = ($('#mbBody').value || '').trim(); if (s.length < 3 || b.length < 5) { toast('Nhập tiêu đề và nội dung', 1); return; }
  confirmBox({ title: 'Gửi thư hàng loạt', body: 'Gửi tới ' + ($('#mbCnt').textContent.split(' ')[0] || '0') + ' khách. Thư đã gửi không thu hồi được.', ok: 'Gửi', onOk: async () => {
    try { const d = await API.post('/api/admin/mail/bulk', { kind: mbKind, subject: s, body: b }); const pr = $('#mbProg'); const tk = async () => { try { const j = await API.get('/api/admin/mail/job/' + d.job); if (pr) pr.textContent = j.state === 'done' ? `Xong: ${j.sent} thành công${j.failed ? ', ' + j.failed + ' lỗi' + (j.err ? ' (' + j.err + ')' : '') : ''}` : `Đang gửi ${j.sent}/${j.total || '...'}`; if (j.state !== 'done' && $('#mbProg')) setTimeout(tk, 1500); } catch (e) { } }; tk(); }
    catch (e) { toast(e.message, 1); } } });
}
function paneTg() {
  const T = DR.tg, M = T.mail;
  const G = [['Cần xử lý ngay', [['Đơn lỗi hoặc cần kiểm tra', 'fail'], ['Đơn chờ nạp ví nguồn', 'short'], ['Tiền vào chưa khớp', 'unmatched'], ['Hỗ trợ khách', 'warranty', 'warranty'], ['Nguồn lỗi hoặc ví thấp', 'supplier'], ['Lỗi kết nối ngân hàng', 'bank']]],
    ['Bán hàng', [['Đơn mới', 'order', 'order'], ['Nạp tiền', 'topup', 'topup'], ['Khách mới', 'newuser', 'welcome'], ['Có hàng lại', null, 'restock'], ['Mã nạp hết hạn', 'expired']]],
    ['Kho, giá, an toàn', [['Hết hàng', 'stock'], ['Giá nhập đổi', 'cost', null, 'pop'], ['Bảo hành cao, rủi ro', 'risk'], ['Đăng nhập, chỉnh ví, mật khẩu', 'security']]],
    ['HĐQT', [['Lịch mới, đổi, hủy', 'team_new'], ['Sắp tới giờ họp', 'team_soon'], ['Góp, chi, chia tiền', 'team_fund']]]];
  const sw = (k, on, off) => k ? `<div class="ev-c ${off ? 'off' : ''}" data-sw="${on}"><span class="switch ${getK(DR, on) ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!getK(DR, on)}"></span></div>` : '<div class="ev-c na">-</div>';
  const ch = (ico, name, key, on, st, body, foot) => `<div class="ch"><div class="ch-h"><span class="ch-t">${ic(ico, 15)}${name}</span><div data-sw="${key}"><span class="switch ${on ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!on}"></span></div></div><div class="muted ch-s">${st}</div>${body}${foot}</div>`;
  const tgReady = T.on && (T.tokenSet || T.token) && T.chat, mlReady = M.on && M.user && (M.passSet || M.pass);
  const cards = `<div class="ch-grid">${ch('send', 'Telegram', 'tg.on', T.on, tgReady ? 'Đã sẵn sàng gửi cho bạn.' : 'Nhập token bot và Chat ID, bật công tắc, rồi gửi thử.',
    `<div class="row2">${F('Bot token', `<input class="inp no-ico" type="password" data-k="tg.token" data-t="s" value="${esc(T.token)}" placeholder="${T.tokenSet ? 'Giữ nguyên' : '123456:ABC'}" autocomplete="new-password">`)}${F('Chat ID', IN('tg.chat', { t: 'raw', ph: '-100' }))}</div>`,
    `<div class="ch-f"><button class="btn btn-ghost btn-sm" onclick="testTg(this)">${ic('send', 13)}Gửi thử</button></div>`)}
    ${ch('user', 'Gmail', 'tg.mail.on', M.on, mlReady ? 'Đã sẵn sàng gửi thư.' : 'Dùng một Gmail để gửi thư cho khách và cho bạn.',
    `<div class="row2">${F('Gmail gửi', IN('tg.mail.user', { t: 'raw', ph: 'ten@gmail.com' }))}${F('Mật khẩu ứng dụng', `<input class="inp no-ico" type="password" data-k="tg.mail.pass" data-t="s" value="${esc(M.pass)}" placeholder="${M.passSet ? 'Giữ nguyên' : 'xxxx xxxx xxxx xxxx'}" autocomplete="new-password">`, 'Bật xác minh 2 bước cho Gmail rồi tạo mật khẩu ứng dụng 16 ký tự')}</div>
     <div class="row2">${F('Email nhận của bạn', IN('tg.mail.owner', { t: 'raw', ph: 'Dùng cho cột Email của bạn' }))}${F('Tên hiển thị', IN('tg.mail.fromName', { t: 'raw', ph: 'Mặc định tên cửa hàng' }))}</div>`,
    `<div class="ch-f"><button class="btn btn-ghost btn-sm" onclick="mailTest(this)">${ic('send', 13)}Gửi thư thử</button><a class="btn btn-ghost btn-sm" href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">${ic('link', 13)}Tạo mật khẩu ứng dụng</a><button class="btn btn-ghost btn-sm" onclick="bulkOpen()" ${mlReady ? '' : 'disabled'}>${ic('send', 13)}Gửi hàng loạt</button><span class="muted" id="mailSt" style="font-size:12px"></span></div>`)}</div>`;
  const hd = (t, ok) => `<span>${t}${ok ? '' : `<button type="button" class="ev-off" onclick="cfgGo('tg','ch')">Chưa nối</button>`}</span>`;
  const row = ([l, k, c, no]) => `<div class="ev-r">${c ? `<button type="button" class="ev-n" onclick="CP.mailTpl(CP.mailEv['${c}'])"><span>${l}</span>${ic('mail', 14)}</button>` : `<span>${l}</span>`}${sw(k, 'tg.ev.' + k, !tgReady)}${sw(k, 'tg.mail.oev.' + k, !(mlReady && (M.owner || /^team/.test(k))))}${sw(c, 'tg.mail.ev.' + c, !mlReady)}${sw(k, 'ops.webEv.' + k)}${sw(no === 'pop' ? null : k, 'ops.popEv.' + k, !getK(DR, 'ops.webEv.' + k))}</div>`;
  const tbl = `<div class="ev-t"><div class="ev-r ev-h"><span>Sự kiện</span>${hd('Telegram', tgReady)}${hd('Email tôi', mlReady)}${hd('Email khách', mlReady)}<span>Chuông</span><span>Pop-up</span></div>${G.map(([t, l]) => `<div class="ev-g">${t}</div>${l.map(row).join('')}`).join('')}</div>
    <div class="ev-snd"><div class="ev-o"><b>Nhắc việc nhóm</b><div class="ev-vol">${F('Báo trước giờ', '<div class="c-dd left" id="ddTmB"></div>')}</div></div><div class="ev-o"><b>Âm thanh</b><div class="ev-vol">${F('Âm lượng (0 đến 100)', IN('ops.nVol', { t: 'n', type: 'number' }))}<button class="btn btn-ghost btn-sm" style="width:auto" onclick="nfTest()">${ic('bell', 13)}Nghe thử</button><div class="ev-sw">${SW('ops.nSound', 'Kêu khi có pop-up', 'bell')}</div></div></div></div>`;
  return SEC('send', 'Kênh gửi', cards) + SEC('send', 'Sự kiện và nơi nhận', tbl, `<button type="button" class="bz-q" data-help="Bật ô nào thì gửi qua kênh đó. Dòng có hình phong thư: bấm vào để sửa mẫu thư gửi khách. HĐQT: ai có email hoặc Telegram riêng thì nhận thẳng phần của mình, khai ở Kinh doanh, HĐQT." aria-label="Giải thích">${ic('circle-question-mark', 13)}</button>`);
}
function paneOps() {
  const o = DR.ops, qb = t => `<button type="button" class="bz-q" data-help="${esc(t)}" aria-label="Giải thích">${ic('circle-question-mark', 13)}</button>`;
  const SHORT = { wait: 'Vẫn nhận đơn, khách thấy Đang chuẩn bị hàng kèm giờ hẹn. Bạn nhận thông báo cần nạp bao nhiêu vào nguồn nào. Nạp xong, hoặc nhập tài khoản có sẵn, là giao đủ một lần. Quá giờ hẹn thì tự hoàn đủ tiền.', reject: 'Chặn trước khi trừ ví khách và báo số tối đa. Khách mua lại số nhỏ hơn, không có đơn lỗi.', };
  return SEC('shield', 'Khi khách mua quá khả năng của ví nhập hàng', `<div class="c-dd left" id="ddShort" style="width:100%"></div>
      ${o.short === 'wait' ? F('Thời gian chờ tối đa', IN('ops.holdMin', { t: 'n', type: 'number', sfx: 'phút' })) : ''}
      ${o.short !== 'reject' ? '' : F('Thông báo khi chặn', `<input class="inp no-ico" data-k="ops.shortMsg" data-t="s" maxlength="200" value="${esc(o.shortMsg)}">`)}`, qb(SHORT[o.short] + ' Khách chỉ thấy các câu thông báo này, không bao giờ thấy chữ nguồn hàng, API hay ví nhập hàng. Nguồn lỗi giữa chừng thì tự chuyển nguồn khác, không còn nguồn nào thì hoàn đủ tiền.')) +
    SEC('key', 'Hiển thị tài khoản giao cho khách', `<div class="row2">${F('Ký tự tách tài khoản và mật khẩu', '<div class="c-dd full left" id="ddAcSep"></div>')}</div><div class="row2">${F('Tên cột thứ nhất', IN('acct.c1', { maxlength: 30 }))}${F('Tên cột thứ hai', IN('acct.c2', { maxlength: 30 }))}</div>${SW('acct.link', 'Dòng là liên kết thì hiện nút Mở', 'link')}<div class="muted" style="font-size:12px">Xem trước, đúng như khách thấy</div><div id="acctPrev" class="acct-prev"></div>`, qb('Tự nhận biết: tách theo dấu | hoặc theo email:mật khẩu. Chọn một ký tự cụ thể nếu nguồn hàng trả định dạng khác. Dòng bắt đầu bằng http hoặc https luôn là liên kết.')) +
    SEC('bell', 'Khách hết hàng', SW('ops.waitOn', 'Nút Báo khi có hàng', 'bell'), qb('Khách nhận một email khi hàng đủ số họ chờ. Bật hoặc tắt email này ở tab Thông báo.'));
}
function paneAudit() { return `<div class="sec bk-row"><div class="sec-h"><span>${ic('box', 15)}Sao lưu dữ liệu</span><span class="bk-act"><button class="btn btn-ghost btn-sm" style="width:auto" onclick="backupOpen()">Danh sách</button><button class="btn btn-ghost btn-sm" style="width:auto" onclick="backupNow(this)">${ic('plus', 13)}Sao lưu ngay</button></span></div></div><div class="sec sec-fill"><div class="sec-h"><span>${ic('file', 15)}Nhật ký thao tác</span></div><div id="auditBody"><div class="empty">Đang tải</div></div></div>`; }
function backupOpen() {
  if (!$('#modalBackup')) document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalBackup" onclick="if(event.target===this)closeModal('modalBackup')"><div class="modal" style="max-width:960px"><div class="modal-hdr"><span>${ic('box', 15)}Sao lưu dữ liệu</span>${kit.close("closeModal('modalBackup')")}</div><div class="modal-body"><div id="bkList"><div class="muted">Đang tải</div></div></div></div></div>`);
  openModal('modalBackup'); backupLoad();
}
window.AUDIT_NAME = k => AUDIT_T[k] || 'Việc khác';
const AUDIT_T = { 'room.share': 'Chia sẻ màn hình máy chủ', 'room.cast': 'Chia sẻ màn hình', 'room.control': 'Quyền điều khiển máy chủ', 'bug.add': 'Báo lỗi', 'bug.del': 'Xóa báo lỗi', 'team.task': 'Thêm công việc', 'team.join': 'Thêm người vào nhóm', 'admin.add': 'Thêm quản trị', 'share.start': 'Đổi ngày bắt đầu đợt', 'team.event': 'Xếp lịch nhóm', 'team.event_del': 'Xóa lịch nhóm', 'book.in': 'Góp tiền chung', 'book.out': 'Chi tiền chung', 'book.del': 'Xóa khoản góp, chi', 'book.pic': 'Thêm ảnh minh chứng', 'book.pic_del': 'Xóa ảnh minh chứng', 'fund.save': 'Ghi quỹ thử nguồn', 'fund.cover': 'Bù lỗ thử nguồn', 'fund.del': 'Xóa dòng quỹ', 'product.bulk.qty': 'Đổi số lượng hiển thị', 'product.bulk.route': 'Đổi cách chọn nguồn', 'trial.create': 'Tạo dữ liệu thử', 'trial.remove': 'Xóa dữ liệu thử', 'trial.fail': 'Lỗi tạo dữ liệu thử', 'warranty.close': 'Đóng yêu cầu', 'warranty.reject': 'Từ chối bảo hành', 'warranty.replace': 'Đổi mới', 'warranty.refund': 'Hoàn tiền bảo hành', 'warranty.partial': 'Hoàn một phần', 'warranty.solved': 'Đóng yêu cầu, đã xử lý', 'risk.war_off': 'Tạm dừng bảo hành', 'supplier.topup': 'Ghi lần nạp', 'supplier.topup_del': 'Xóa lần nạp', 'trial.big': 'Nạp dữ liệu lớn', 'sample.remove': 'Xóa dữ liệu mẫu', 'commercial.reset': 'Về mặc định', 'share.close': 'Chia tiền chung', 'share.reopen': 'Mở lại lần chia', 'share.cost': 'Thêm chi phí', 'share.cost_del': 'Xóa chi phí', 'order.release': 'Đóng đơn, hoàn tiền', 'order.deliver': 'Giao đơn bằng tay', 'api.key': 'Tạo khóa API', 'api.revoke': 'Xóa khóa API', 'guide.add': 'Thêm hướng dẫn', 'guide.edit': 'Sửa hướng dẫn', 'guide.del': 'Xóa hướng dẫn', 'contacts.update': 'Đổi kênh liên hệ', 'settings.update': 'Đổi cấu hình', 'audit.keep': 'Đổi hạn lưu nhật ký', 'backup.create': 'Sao lưu', 'bank.ignore': 'Bỏ qua giao dịch', 'bank.del': 'Xóa giao dịch', 'origin.mark': 'Chưa ghi được khách đến từ đâu', 'supplier.only': 'Chỉ giữ một nguồn', 'mailbox.log_sent': 'Ghi thư đã gửi vào Hộp thư', 'bank.match': 'Ghép giao dịch', 'cat.attach': 'Gắn nguồn', 'cat.detach': 'Gỡ nguồn', 'cat.local_del': 'Xóa tài khoản kho', 'item.map': 'Gắn mã hàng', 'item.use': 'Đổi mã hàng', 'item.use.bulk': 'Đổi nhiều mã hàng', 'js.error': 'Lỗi giao diện', 'mail.bulk': 'Gửi thư hàng loạt', 'mail.fail': 'Gửi thư lỗi', 'mail.test': 'Gửi thư thử', 'order.refund': 'Hoàn tiền đơn', 'order.retry': 'Mua lại đơn', 'pricing.rule': 'Sửa quy tắc giá', 'pricing.rule_del': 'Xóa quy tắc giá', 'product.create': 'Thêm sản phẩm', 'product.update': 'Sửa sản phẩm', 'product.delete': 'Xóa sản phẩm', 'product.merge': 'Gộp sản phẩm', 'product.split': 'Tách sản phẩm', 'product.stock': 'Nhập tài khoản', 'product.approve': 'Duyệt sản phẩm', 'product.bulk.show': 'Bật bán nhiều', 'product.bulk.hide': 'Tắt bán nhiều', 'product.bulk.delete': 'Xóa nhiều sản phẩm', 'product.bulk.rule': 'Gán quy tắc giá', 'product.bulk.pct': 'Đổi lãi nhiều sản phẩm', 'risk.hide': 'Tự ẩn sản phẩm', 'supplier.create': 'Thêm nguồn', 'supplier.update': 'Sửa nguồn', 'supplier.delete': 'Xóa nguồn', 'supplier.local_add': 'Nhập kho riêng', 'supplier.local_del': 'Xóa kho riêng', 'user.create': 'Thêm khách', 'user.update': 'Sửa khách', 'user.reset_password': 'Đặt lại mật khẩu', 'user.impersonate': 'Vào tài khoản khách', 'wallet.adjust': 'Chỉnh ví', 'warranty.open': 'Mở bảo hành', 'warranty.say': 'Phản hồi hỗ trợ', 'webhook.unparsed': 'Webhook lạ', 'login': 'Đăng nhập' };
const AUDIT_S = { risk: 'An toàn', pricing: 'Giá bán', shop: 'Cửa hàng', bank: 'Thanh toán', wallet: 'Ví', ops: 'Bán hàng', telegram: 'Telegram', mail: 'Email', splash: 'Màn hình chào', acct: 'Giao tài khoản', stk: 'Sticker', google: 'Google', agent: 'API', promo: 'Khuyến mãi' };
const auditDt = a => /^product\.update/.test(a.action) || /^[a-z_]+(,[a-z_]+)+$/.test(a.detail || '') ? '' : a.detail;
async function loadAudit() {
  try { const d = await API.get('/api/admin/audit'); if (!$('#auditBody')) return; const KEEP = [[7, '7 ngày'], [10, '10 ngày'], [30, '30 ngày'], [90, '90 ngày'], [180, '6 tháng'], [365, '1 năm'], [0, 'Mãi mãi']], bkBar = `<div class="toolbar audit-bar"><span class="muted">Lưu nhật ký</span><div class="c-dd left" id="auKeep" style="width:130px"></div><span class="muted tnum" style="margin-left:auto">${d.total ?? d.items.length} dòng</span></div>`; $('#auditBody').innerHTML = bkBar + `<div class="tbl-wrap audit-tbl"><table><thead><tr><th>Thời gian</th><th>Người làm</th><th>Hành động</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead><tbody>${d.items.map(a => `<tr><td class="tnum muted nowrap">${dt(ms(a.created_at || a.at))}</td><td>${esc(a.actor)}</td><td>${esc(AUDIT_T[a.action] || a.action)}</td><td class="tnum">${esc(a.action === 'settings.update' ? String(a.target || a.detail || '').split(',').map(x => AUDIT_S[x] || x).join(', ') : a.target)}</td><td class="muted">${esc(a.action === 'settings.update' ? '' : auditDt(a))}</td></tr>`).join('') || '<tr><td colspan="5"><div class="empty">Chưa có</div></td></tr>'}</tbody></table></div>`;
    ddInit('auKeep', KEEP.map(([value, label]) => ({ value: String(value), label })), String(d.keep_days), async v => { try { await API.put('/api/admin/audit/config', { keep_days: +v }); toast('Đã lưu'); loadAudit(); } catch (e) { toast(e.message, 1); } }); DD.auKeep.filter = false; ddRender('auKeep'); }
  catch (e) { if ($('#auditBody')) $('#auditBody').innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
}
PANES = { sup: paneSup, bank: paneBank, wallet: paneWallet, shop: paneShop, ops: paneOps, tg: paneTg, audit: paneAudit };

renderCfg = function () {
  const wr = $('.cfg-wrap'); if (wr) wr.classList.toggle('in-pane', !!S.cfgIn);
  const sc = $('#cfgMain').scrollTop; $('#cfgMain').innerHTML = CFG_TABS.map(([k, l]) => `<div class="cfg-pane ${S.cfgTab === k ? 'on' : ''}" id="pane-${k}" ${S.cfgTab === k ? '' : 'data-lazy="1"'}><div class="cfg-top"><button type="button" class="bkb cfg-back" onclick="cfgBack()" aria-label="Về danh sách cấu hình">${ic('arrow-left', 18)}</button><b>${l}</b></div>${S.cfgTab === k ? PANES[k]() : ''}</div>`).join(''); $('#cfgMain').scrollTop = sc;
  if ($('#cfg_onCost')) ddInit('cfg_onCost', [{ value: 'auto', label: 'Tự cập nhật giá bán' }, { value: 'review', label: 'Chờ duyệt' }, { value: 'keep', label: 'Giữ giá cũ' }], DR.pricing.onCost, v => { DR.pricing.onCost = v; cfgChanged(); });
  if ($('#cfg_pcat')) ddInit('cfg_pcat', [{ value: '', label: 'Tất cả danh mục' }, ...catList().map(c => ({ value: c, label: c }))], DR.shop.promo.cat || '', v => { DR.shop.promo.cat = v; cfgChanged('shop'); });
  if ($('#cfg_ptone')) ddInit('cfg_ptone', [{ value: 'green', label: 'Xanh lá' }, { value: 'coral', label: 'Cam đỏ' }, { value: 'blue', label: 'Xanh dương' }, { value: 'violet', label: 'Tím' }], DR.shop.promo.tone || 'green', v => { DR.shop.promo.tone = v; cfgChanged('shop'); });
  if ($('#cfg_route')) ddInit('cfg_route', [{ value: 'priority', label: 'Theo ưu tiên' }, { value: 'cheapest', label: 'Rẻ nhất' }, { value: 'trusted', label: 'Uy tín nhất' }], DR.pricing.routing, v => { DR.pricing.routing = v; cfgChanged('pricing'); });
  ddInit('cfg_step', [100, 500, 1000, 2000, 5000, 10000].map(v => ({ value: String(v), label: fmt(v) })), String(DR.pricing.step), v => { DR.pricing.step = +v; cfgChanged('pricing'); });
  if ($('#ddTmB')) { ddInit('ddTmB', [[5, '5 phút'], [10, '10 phút'], [15, '15 phút'], [30, '30 phút'], [60, '1 giờ'], [120, '2 giờ'], [1440, '1 ngày']].map(([v, l]) => ({ value: String(v), label: l })), String(DR.ops.tmBefore), v => { DR.ops.tmBefore = +v; cfgChanged('ops'); }); DD.ddTmB.filter = false; ddRender('ddTmB'); }
  if ($('#ddShort')) { ddInit('ddShort', [{ value: 'wait', label: 'Nhận đơn, chờ nạp ví rồi giao đủ' }, { value: 'reject', label: 'Chặn và báo số tối đa' }], DR.ops.short, v => { DR.ops.short = v; cfgChanged('ops'); renderCfgKeep(); }); DD.ddShort.filter = false; ddRender('ddShort'); }
  if ($('#tryCat')) ddInit('tryCat', [{ value: '', label: 'Mặc định' }, ...catList().map(k => ({ value: k, label: k }))], tryCat, v => { tryCat = v; updateTry(); });
  ddInit('cfg_bank', BANKS.map(b => ({ value: b, label: b })), DR.bank.bank, v => { DR.bank.bank = v; cfgChanged('bank'); });
  ['cfg_onCost', 'cfg_step', 'tryCat', 'cfg_bank', 'cfg_pcat', 'cfg_ptone'].forEach(i => { if (DD[i]) { DD[i].filter = false; ddRender(i); } });
  if ($('#ddAcSep')) { ddInit('ddAcSep', [['auto', 'Tự nhận biết'], ['|', 'Dấu gạch đứng |'], [':', 'Dấu hai chấm :'], ['-', 'Gạch ngang -'], ['space', 'Khoảng trắng']].map(([v, l]) => ({ value: v, label: l })), DR.acct.sep, v => { DR.acct.sep = v; acctPrev(); cfgChanged('acct'); }); DD.ddAcSep.filter = false; ddRender('ddAcSep'); acctPrev(); }
  updateTry(); updateImpact(); tierPrev(); bankPreview(); cfgDirty(); if (S.cfgTab === 'audit') { loadAudit(); backupLoad(); }
};
function renderCfgKeep() { if (S.tab === 'admin' && S.adm === 'cfg') { const el = $('#cfgMain'), sc = el.scrollTop; renderCfg(); el.scrollTop = sc; } }
cfgGo = function (k) { if (k === 'price') { openRules(); return; } S.cfgTab = k; S.cfgIn = true; const wr = $('.cfg-wrap'); if (wr) wr.classList.add('in-pane'); $$('#cfgNav button').forEach(b => b.classList.toggle('on', b.dataset.k === k)); $$('.cfg-pane').forEach(p => p.classList.toggle('on', p.id === 'pane-' + k)); const tp = $('#pane-' + k); if (tp && tp.dataset.lazy) { renderCfg(); } $('#cfgMain').scrollTop = 0; if (k === 'audit') loadAudit(); };
cfgChanged = function (scope) {
  const k = scope || ''; if (!k || k.startsWith('pricing') || k.startsWith('shop')) { updateTry(); updateImpact(); }
  if (!k || k.startsWith('wallet')) tierPrev();
  if (k === 'tg.on' || k === 'tg.mail.on') { clearTimeout(renderCfgKeep._t); renderCfgKeep._t = setTimeout(renderCfgKeep, 200); }
  if (k.startsWith('bank')) { const e = $('#bpBank'); if (e) { e.textContent = DR.bank.bank; $('#bpStk').textContent = DR.bank.stk; $('#bpOwner').textContent = DR.bank.owner; clearTimeout(bpT); bpT = setTimeout(bankPreview, 400); } }
  cfgDirty();
};
var bpT = null;
cfgDirty = function () {
  let any = false; $$('#cfgNav button').forEach(b => { const s = b.dataset.s, d = !!s && (JSON.stringify(DR[s]) !== JSON.stringify(CFG[s]) || (s === 'shop' && (JSON.stringify(DR.splash) !== JSON.stringify(CFG.splash) || JSON.stringify(DR.acct) !== JSON.stringify(CFG.acct)))); b.classList.toggle('dirty', d); any = any || d; });
  $('#saveBar').classList.remove('show'); if (any) cfgAutoSoon();
};
cfgSave = async function () {
  const keys = ['shop', 'pricing', 'bank', 'wallet', 'tg', 'ops', 'sup'].filter(k => JSON.stringify(DR[k]) !== JSON.stringify(CFG[k]) || (k === 'shop' && (JSON.stringify(DR.splash) !== JSON.stringify(CFG.splash) || JSON.stringify(DR.acct) !== JSON.stringify(CFG.acct))));
  const only = [...new Set(keys.map(k => k === 'sup' ? 'pricing' : k))]; if (!only.length) return;
  const changed = diffs().length; const b = { disabled: false };
  try {
    await API.put('/api/admin/settings', cfgToServer(DR, only));
    if (only.includes('shop') && DR.splash) try { const q = DR.splash; localStorage.setItem('rs_splash', JSON.stringify({ on: !!q.on, ms: Math.max(300, Math.min(8000, Math.round((+q.sec || 2) * 1000))), effect: q.effect || 'pop', boot: !!q.boot, login: !!q.login, admin: !!q.admin })); } catch (e) { }
    { CFG = clone(DR); CATS = CFG.shop.categories; cfgDirty(); }
    const bg = []; if (only.includes('pricing') || only.includes('ops')) bg.push(loadProducts().then(() => { if (S.tab === 'admin' && S.adm === 'products' && typeof drawProducts === 'function') drawProducts(); }));
    bg.push(loadPublic().then(() => { applyShop(); loadShop(); })); Promise.all(bg).catch(() => { });
    toast(changed ? `Đã áp dụng, ${changed} sản phẩm đổi giá` : 'Đã áp dụng');
  } catch (e) { toast(e.message, 1); } finally { b.disabled = false; }
};
cfgReset = function () { DR = clone(CFG); renderCfg(); 0; };

updateTry = function () {
  const e = $('#priceEx'); if (!e) return; const c = DR.pricing, cost = 3000, s = calcSteps(cost, +c.pct, { ...c, mode: 'up', minProfit: 0 }, 'retail');
  e.innerHTML = `Ví dụ: vốn ${fmt(cost)}, cộng ${fmtPct(+c.pct)} là ${fmt(Math.round(s.raw))}, làm tròn lên <b>${fmt(s.price)}</b>.`;
};
diffs = function () {
  const A = CFG.pricing, B = DR.pricing, out = [];
  PRODUCTS.filter(p => !p.gone && !p.isNew && !p.archived && p.cost).forEach(p => { const a = priceFor(p, A, 'retail'), b = priceFor(p, B, 'retail'); if (a !== b) out.push({ p, a, b }); });
  return out;
};
updateImpact = function () { if (!$('#impTxt')) return; const d = diffs(); $('#impTxt').innerHTML = d.length ? `<span class="tnum">${d.length}</span>&nbsp;sản phẩm đổi giá khi lưu` : 'Không sản phẩm nào đổi giá'; $('#impBtn').style.display = d.length ? '' : 'none'; };
showDiff = function () {
  const d = diffs(); $('#dfTitle').textContent = d.length + ' sản phẩm đổi giá';
  $('#dfBody').innerHTML = d.map(x => `<div class="diff-row"><div class="pcell">${pmark(x.p, 26)}<div style="min-width:0"><div class="pname ellip">${esc(x.p.name)}</div><div class="psub tnum">Vốn ${fmt(x.p.cost)}</div></div></div><div class="tnum muted" style="text-decoration:line-through">${fmt(x.a)}</div><div class="tnum" style="font-weight:500;min-width:96px;text-align:right">${fmt(x.b)} <span class="delta ${x.b > x.a ? 'up' : 'down'}">${x.b > x.a ? '+' : '−'}${short(Math.abs(x.b - x.a))}</span></div></div>`).join('') + `<div style="display:flex;justify-content:flex-end;gap:8px;margin-top:12px"><button class="btn btn-ghost btn-sm" onclick="closeModal('modalDiff')">Đóng</button><button class="btn btn-primary btn-sm" style="width:auto" onclick="closeModal('modalDiff');cfgSave()">${ic('check', 13)}Lưu</button></div>`;
  openModal('modalDiff');
};
tierPrev = function () { const e = $('#tierPrev'); if (!e) return; const a = 500000, t = [...DR.wallet.tiers].sort((x, y) => y.from - x.from).find(x => a >= x.from), p = t ? t.pct : DR.wallet.bonusDef; e.textContent = `Nạp ${short(a)}, nhận ${fmt(a + Math.round(a * p / 100))}`; };
async function testCall(b, what) { const h = b.innerHTML; b.innerHTML = spin() + 'Đang thử'; b.disabled = true; try { const d = await API.post('/api/admin/test/' + what); toast(d.ok ? 'Kết nối ổn' : (d.error || 'Không kết nối được'), !d.ok); return d.ok; } catch (e) { toast(e.message, 1); } finally { b.innerHTML = h; b.disabled = false; } }
testBank = async function (b) { if (JSON.stringify(DR.bank) !== JSON.stringify(CFG.bank)) { toast('Lưu thay đổi trước khi kiểm tra', 1); return; } await testCall(b, 'vcb'); };
function testTg(b) { if (JSON.stringify(DR.tg) !== JSON.stringify(CFG.tg)) { toast('Lưu thay đổi trước khi gửi thử', 1); return; } testCall(b, 'telegram'); }

async function backupLoad() {
  const e = $('#bkList'); if (!e) return;
  try { const d = await API.get('/api/admin/backups'); const l = d.items || []; e.innerHTML = l.length ? `<table class="tbl-mini"><thead><tr><th>Tệp</th><th class="num">Dung lượng</th><th>Thời gian</th></tr></thead><tbody>${l.slice(0, 8).map(b => `<tr><td class="tnum">${esc(b.name)}</td><td class="num tnum">${(b.size / 1048576).toFixed(1).replace('.', ',')} MB</td><td class="tnum">${dt(b.at * 1000)}</td></tr>`).join('')}</tbody></table>` : '<div class="muted">Chưa có bản sao lưu</div>'; }
  catch (x) { e.innerHTML = '<div class="muted">Không tải được danh sách</div>'; }
}
async function backupNow(b) { b.disabled = true; try { await API.post('/api/admin/backups'); toast('Đã sao lưu'); await backupLoad(); } catch (e) { toast(e.message, 1); } b.disabled = false; }

function acctPrev() { const e = $('#acctPrev'); if (!e || !DR.acct) return; const sp = { auto: '|', '|': '|', ':': ':', '-': ' - ', space: ' ' }[DR.acct.sep] || '|'; e.innerHTML = accTbl(['demo01@mail.com' + sp + 'Matkhau123', 'demo02@mail.com' + sp + 'Matkhau456', 'https://example.com/activate?key=abc123'], DR.acct); }

function cfgBack() { S.cfgIn = false; const wr = $('.cfg-wrap'); if (wr) wr.classList.remove('in-pane'); const m = $('#cfgMain'); if (m) m.scrollTop = 0; }
function cfgSum(k) {
  try {
    if (k === 'sup') { const SV = SUPS.filter(x => x.kind !== 'local'), n = SV.length, e = SV.filter(x => x.status === 'err').length, off = SV.filter(x => !x.enabled).length; return n + ' nguồn' + (e ? ', ' + e + ' lỗi' : '') + (off ? ', ' + off + ' tắt' : ''); }
    if (k === 'bank') { const b = DR.bank; return b.bank ? b.bank + (b.stk ? ', đuôi ' + String(b.stk).slice(-4) : '') : 'Chưa cài'; }
    if (k === 'wallet') return DR.wallet.tiers.length + ' bậc thưởng, khách lớn từ ' + short(DR.wallet.custBig);
    if (k === 'shop') return catList().length + ' danh mục, ' + (DR.shop.promo && DR.shop.promo.on ? 'đang có khuyến mãi' : 'không khuyến mãi');
    if (k === 'ops') return DR.ops.show === 'exact' ? 'Hiện đúng tồn kho' : 'Hiện theo ví nhập hàng';
    if (k === 'tg') return 'Telegram ' + (DR.tg.on ? 'bật' : 'tắt') + ', thư ' + (DR.tg.mail && DR.tg.mail.on ? 'bật' : 'tắt');
    if (k === 'audit') return 'Sao lưu và lịch sử thao tác';
  } catch (e) { }
  return '';
}
(function () { const g = go; go = function (tab, adm) { if (tab === 'admin' && adm === 'cfg' && S.adm !== 'cfg') S.cfgIn = false; return g.apply(this, arguments); }; })();

var cfgAutoT = 0, cfgAutoBusy = false;
function cfgAutoSoon() { clearTimeout(cfgAutoT); cfgAutoT = setTimeout(cfgAutoRun, 700); }
async function cfgAutoRun() {
  if (cfgAutoBusy) { cfgAutoSoon(); return; }
  const a = document.activeElement; if (a && a.matches && a.matches('#cfgMain input[type=text],#cfgMain input[type=password],#cfgMain textarea,#cfgMain input:not([type])') && a.dataset.live !== '0') { cfgAutoT = setTimeout(cfgAutoRun, 900); return; }
  cfgAutoBusy = true; try { await cfgSave(); } finally { cfgAutoBusy = false; }
}
