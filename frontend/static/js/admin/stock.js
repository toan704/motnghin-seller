function stockOpen(id) {
  const p = pOf(id); if (!p) return; pgNote('stock:' + id, () => stockOpen(id));
  const S0 = p.sources || [], usable = S0.filter(s => s.usable), api = S0.reduce((a, s) => a + Math.max(0, s.stock || 0), 0);
  const cell = (l, v, hint) => `<div><small>${l}</small><b class="tnum">${v}</b>${hint ? `<span class="muted">${hint}</span>` : ''}</div>`;
  const row = s => {
    const ok = s.usable, why = !s.sup_enabled ? 'Nguồn đang tắt' : !s.present ? 'Nguồn không còn mã này' : !s.enabled ? 'Đã tắt cho sản phẩm' : s.sup_status === 'err' ? 'Nguồn đang lỗi' : '';
    return `<tr class="${ok ? '' : 'off'}"><td><span class="src-c">${kit.src(s.supplier_id, 18)}<span>${esc(s.sup_name)}</span></span><div class="muted" style="font-size:12px">${esc(s.code)}</div></td><td class="num tnum">${fmt(s.cost)}</td><td class="num tnum">${s.stock}</td><td class="num tnum">${ok ? Math.max(0, s.stock) : 0}</td><td class="num tnum">${s.priority}</td><td>${ok ? `<span class="stk-ok">${ic('circle-check', 14)}Đang bán</span>` : `<span class="stk-no" data-tip="${esc(why)}">${ic('circle-alert', 14)}${esc(why || 'Tạm dừng')}</span>`}</td></tr>`;
  };
  const html = dwHdr(`${pmark(p)}<span>${esc(p.name)}</span>`) + `<div class="dw-body pp-col"><div class="pg-k sm">${cell('Khách đang thấy', p.stock, 'Chỉ tính nguồn đang bán')}${cell('API báo tổng', api, S0.length + ' nguồn')}${cell('Đã bán', p.sold, 'Tính từ trước đến nay')}</div>
  <div class="dw-sec"><h4>Tồn theo nguồn <button type="button" class="bz-q" data-help="Mua theo thứ tự ưu tiên, số nhỏ được mua trước. Cột API báo là số nguồn trả về. Cột Khách thấy chỉ cộng nguồn đang bật, còn mã và không lỗi." aria-label="Giải thích">${ic('circle-question-mark', 12)}</button></h4>
  ${S0.length ? `<table class="tbl-mini stk-t stk-src"><thead><tr><th>Nguồn</th><th class="num">Giá nhập</th><th class="num">API báo</th><th class="num">Khách thấy</th><th class="num">Ưu tiên</th><th>Trạng thái</th></tr></thead><tbody>${S0.slice().sort((a, b) => a.priority - b.priority).map(row).join('')}<tr class="stk-sum"><td>Tổng</td><td></td><td class="num tnum">${api}</td><td class="num tnum">${p.stock}</td><td></td><td></td></tr></tbody></table>` : '<div class="muted">Chưa gắn nguồn nào</div>'}</div>
  <div class="dw-sec pp-fill"><h4>Đã bán gần đây</h4><div class="pp-t" id="stkSold">${dsk(4)}</div></div></div>`;
  openDrawer(html); document.getElementById('drawer').classList.add('pp-w');
  API.get('/api/admin/orders?product=' + id + '&from=0&to=' + Math.floor(Date.now() / 1000 + 60) + '&size=30').then(d => {
    const e = $('#stkSold'); if (!e) return; const l = (d.rows || []).map(aOrd);
    e.innerHTML = l.length ? `<table class="tbl-mini stk-t stk-sold"><thead><tr><th>Thời gian</th><th>Mã đơn</th><th>Khách</th><th class="num">SL</th><th class="num">Thu</th><th>Trạng thái</th></tr></thead><tbody>${l.map(o => `<tr class="clickable" onclick="openOrder('${esc(o.id)}')"><td class="tnum">${dt(o.ts)}</td><td class="tnum">${esc(o.id)}</td><td>${esc(o.user)}</td><td class="num tnum">${o.qty}</td><td class="num tnum">${fmt(o.total - (o.refund || 0))}</td><td>${stTxt(...(DLV[o.st] || ['st-ok', '']))}</td></tr>`).join('')}</tbody></table>${d.total > l.length ? `<div class="muted" style="margin-top:8px;font-size:12px">Hiện ${l.length} / ${d.total} đơn mới nhất. Xem đủ trong tab Đơn hàng.</div>` : ''}` : '<div class="muted">Chưa có đơn nào</div>';
  window.pgLabel && pgLabel();
  }).catch(() => { const e = $('#stkSold'); if (e) e.innerHTML = '<div class="muted">Không tải được danh sách đơn</div>'; });
}

async function supLocal(sid) {
  const s = SUPS.find(x => x.id === sid); if (!s) return;
  const html = dwHdr(`<span class="sup-ic">${ic('box', 16)}</span><span>${esc(s.name)}</span>`) + `<div class="dw-body" style="display:block">
  <div class="dw-sec"><h4>Nhập hàng <button type="button" class="bz-q" data-help="Mỗi dòng là một tài khoản giao cho khách, ví dụ email|mật khẩu. Dòng trùng bị bỏ. Nhập thêm vào mã đã có thì cộng dồn vào tồn. Sau khi nhập, vào Sản phẩm để gán nguồn này và chọn ưu tiên so với nguồn API."><span>?</span></button></h4>
    <div class="row2"><div class="fg"><label>Tên sản phẩm</label><input id="lcTitle" class="inp no-ico" maxlength="120" placeholder="Ví dụ: Canva Pro 1 tháng"></div><div class="fg"><label>Giá nhập mỗi tài khoản</label><input id="lcCost" class="inp no-ico tnum" inputmode="numeric" placeholder="0"></div></div>
    <div class="fg"><label>Danh sách tài khoản</label><textarea id="lcLines" class="inp no-ico tnum" rows="6" style="height:auto;font-family:var(--mono,monospace);font-size:12px" placeholder="email1|matkhau1&#10;email2|matkhau2"></textarea></div>
    <div style="display:flex;justify-content:space-between;align-items:center"><span class="muted" id="lcCnt" style="font-size:12px">0 dòng</span><button class="btn btn-brand btn-sm" style="width:auto" id="lcAdd">${ic('plus', 13)}Thêm vào kho</button></div></div>
  <div class="dw-sec"><h4>Trong kho</h4><div id="lcList">${dsk(4)}</div></div></div>`;
  openDrawer(html); document.getElementById('drawer').classList.add('dw-wide', 'stk-pop');
  const load = async (pre) => {
    const e = $('#lcList'); if (!e) return;
    try {
      const d = await API.get('/api/admin/suppliers/' + sid + '/local');
      e.innerHTML = d.items.length ? `<table class="tbl-mini stk-t"><thead><tr><th>Sản phẩm</th><th class="num">Giá nhập</th><th class="num">Còn</th><th class="num">Đã bán</th><th></th></tr></thead><tbody>${d.items.map(i => `<tr><td><b>${esc(i.title)}</b><div class="muted" style="font-size:12px">${esc(i.code)}</div></td><td class="num tnum">${fmt(i.cost)}</td><td class="num tnum">${i.remain}</td><td class="num tnum">${i.sold}</td><td class="num"><button class="icon-btn" data-tip="Nhập thêm" onclick="lcFill('${esc(i.code)}','${esc(i.title).replace(/'/g, '')}',${i.cost})" aria-label="Nhập thêm">${ic('plus', 14)}</button><button class="icon-btn" data-tip="Xóa phần còn lại" onclick="lcDel(${sid},'${esc(i.code)}')" aria-label="Xóa">${ic('trash-2', 14)}</button></td></tr>`).join('')}</tbody></table>` : '<div class="muted">Chưa có hàng</div>';
    } catch (x) { e.innerHTML = '<div class="muted">Không tải được kho</div>'; }
  };
  window.lcReload = load; window.lcSid = sid; window.lcCode = '';
  $('#lcLines').addEventListener('input', e => { const n = e.target.value.split('\n').filter(x => x.trim()).length; $('#lcCnt').textContent = n + ' dòng'; });
  $('#lcCost').addEventListener('input', e => { const v = parseN(e.target.value); e.target.value = v ? fmtN(v) : ''; });
  $('#lcAdd').onclick = async () => {
    const title = $('#lcTitle').value.trim(), lines = $('#lcLines').value;
    if (!title) { toast('Nhập tên sản phẩm', 1); return; } if (!lines.trim()) { toast('Nhập danh sách tài khoản', 1); return; }
    try { const d = await API.post('/api/admin/suppliers/' + sid + '/local', { code: window.lcCode, title, cost: parseN($('#lcCost').value), lines }); toast(`Đã thêm ${d.added}` + (d.skipped ? `, bỏ ${d.skipped} dòng trùng` : '')); $('#lcLines').value = ''; $('#lcCnt').textContent = '0 dòng'; window.lcCode = ''; await loadSuppliers(); renderCfgKeep(); load(); }
    catch (x) { toast(x.message, 1); }
  };
  load();
}
function lcFill(code, title, cost) { window.lcCode = code; $('#lcTitle').value = title; $('#lcCost').value = fmtN(cost); $('#lcLines').focus(); }
function lcDel(sid, code) { confirmBox({ title: 'Xóa phần còn lại', body: 'Chỉ xóa tài khoản chưa bán. Hàng đã bán giữ nguyên trong lịch sử.', ok: 'Xóa', danger: 1, onOk: async () => { try { await API.del('/api/admin/suppliers/' + sid + '/local/' + encodeURIComponent(code)); await loadSuppliers(); renderCfgKeep(); window.lcReload && window.lcReload(); toast('Đã xóa'); } catch (e) { toast(e.message, 1); } } }); }
