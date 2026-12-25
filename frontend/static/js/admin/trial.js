'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  const WHO = [['tatca', 'Đủ mọi loại đơn, nạp tiền và yêu cầu hỗ trợ'], ['khachlon', 'Khách Kim cương, nhiều đơn'], ['nhieudon', 'Vài trăm đơn, để xem bảng dài (chỉ có trong bộ dữ liệu lớn)'], ['baohanh', 'Yêu cầu hỗ trợ dài, nhiều ảnh'], ['daily', 'Mua qua API'], ['moi', 'Chưa mua lần nào'], ['hetvi', 'Hết tiền trong ví'], ['lauroi', 'Hơn 30 ngày chưa quay lại'], ['bikhoa', 'Bị khóa, không đăng nhập được'], ['ten_rat_dai_de_thu_giao_dien', 'Tên rất dài']];
  const BUY = [['CapCut Pro 1 tháng', 'Giao đủ ngay'], ['Canva Pro 1 tháng', 'Mua từ 2: giao một nửa, hoàn phần thiếu'], ['Canva Pro 14 ngày', 'Nguồn từ chối, hoàn tiền ngay'], ['Canva Pro 1 năm, dùng email của bạn', 'Đang xử lý khoảng 2 phút rồi xong'], ['CapCut Pro 1 năm', 'Nguồn không phản hồi, tự thử lại sau 30 giây'], ['Canva Pro 7 ngày', 'Hết hàng, báo khi có hàng']];
  const GO = { acc: () => go('account'), products: () => goCat('products'), sup: () => goCat('sources'), bank: () => cfgGo('bank'), tg: () => cfgGo('tg'), open: () => cfgGo('shop', 'open'), contact: () => cfgGo('shop', 'contact'), dom: () => cfgGo('shop', 'dom') };
  const goCat = v => { go('admin', 'products'); CP.setView(v); };
  const day = t => new Date(t * 1000).toLocaleDateString('vi-VN');
  CP.trialPanel = async host => {
    let D = null, C = null, busy = false; const keep = new Set(); host.innerHTML = CP.skel(5);
    const load = async () => { [C, D] = await Promise.all([CP.api('GET', '/api/admin/commercial'), CP.api('GET', '/api/admin/sample')]); };
    try { await load(); } catch (e) { CP.fail(e); return; }
    const row = (a, b, x) => `<div class="tr-r"><b>${a}</b><span>${b}</span>${x || ''}</div>`;
    const dirty = () => C.users + C.orders + C.topups + C.claims + C.products + C.suppliers > 0;
    const stat = l => `<div class="tr-k">${l.map(x => `<div><small>${x[0]}</small><b class="tnum">${fmtN(x[1])}</b></div>`).join('')}</div>`;
    const wipe = () => C.live || !dirty() ? '' : `<section class="tr-s"><div class="ct-h2"><h3>Dọn dữ liệu để bán thật</h3><span class="cp-fill"></span><button type="button" class="btn ed-add tr-x" data-tz>${ic('trash-2', 16)}<span>Xóa để bán thật</span></button></div>
      <p class="ct-n">Giữ lại quản trị <span data-noi18n>${esc(C.admins.join(', '))}</span>, cấu hình, Gmail, Zalo, nguồn hàng và sản phẩm. Tự lưu một bản trước khi xóa.</p>
      ${stat([['Khách', C.users - keep.size], ['Đơn hàng', C.orders], ['Lần nạp', C.topups], ['Yêu cầu hỗ trợ', C.claims], ['Hàng thử', C.products]])}
      ${C.others.length ? `<div class="tr-l"><h4>Khách không thuộc bộ thử, tích vào ai thì giữ người đó</h4>${C.others.map(u => `<label class="tr-u" data-tap-ok><input type="checkbox" class="cb" data-ku="${u.id}" ${keep.has(u.id) ? 'checked' : ''} aria-label="Giữ ${esc(u.username)}">${gav(u.picture || '', 26, u.full_name || u.username)}<span class="tr-n" data-noi18n>${esc(u.username)}</span><span class="tr-v">Đăng ký ${day(u.created_at)}</span><span class="tr-v tnum">${u.paid ? 'Đã nạp ' + fmtN(u.paid) + 'đ' : 'Chưa nạp'}</span></label>`).join('')}</div>` : ''}</section>`;
    const check = () => `<section class="tr-s"><div class="ct-h2"><h3>Rà trước khi bán</h3><span class="cp-fill"></span><button type="button" class="btn ed-add" data-tq>${ic('refresh-cw', 16)}<span>Rà lại</span></button></div>
      ${C.checks.length ? C.checks.map((c, i) => `<button type="button" class="tr-c ${c.lv}" data-tg="${i}">${ic(c.lv === 'bad' ? 'circle-alert' : 'info', 17)}<span><b>${esc(c.t)}</b><small>${esc(c.d)}</small></span>${ic('chevron-right', 16)}</button>`).join('') : `<p class="ct-n tr-ok">${ic('circle-check', 17)}Cấu hình và sản phẩm đã đủ để bán.</p>`}</section>`;
    const trial = () => `<section class="tr-s"><div class="ct-h2"><h3>Dữ liệu thử</h3><span class="cp-fill"></span>${D.exists && !D.big ? `<button type="button" class="btn ed-add" data-tb>${ic('database', 16)}<span>Nạp dữ liệu lớn</span></button>` : ''}${D.exists ? '' : `<button type="button" class="btn ed-add" data-tn>${ic('plus', 16)}<span>Tạo dữ liệu thử</span></button>`}${D.exists && C.live ? `<button type="button" class="btn ed-add tr-x" data-tx>${ic('trash-2', 16)}<span>Xóa dữ liệu thử</span></button>` : ''}</div>
      <p class="ct-n">Khách thật không thấy hàng thử. Tài khoản thử chỉ mua được hàng thử nên không tốn tiền ví nguồn thật.</p>
      ${D.exists ? `<div class="tr-l"><h4>Đăng nhập để xem, mật khẩu chung ${esc(D.password)}</h4>${WHO.map(w => row('thu_' + w[0], w[1], `<button type="button" class="cp-act" data-tc="thu_${w[0]}" aria-label="Sao chép thu_${w[0]}">${ic('copy', 15)}</button>`)).join('')}</div>
      <div class="tr-l"><h4>Mua thử để thấy từng tình huống</h4>${row('CapCut Pro 1 tháng, tài khoản riêng', 'Mua từ 2: đơn chờ vì ví nguồn thiếu. Nạp thử để thấy tự giao đủ', `<button type="button" class="cp-act" data-tw data-tip="Nạp thử ví nguồn D" aria-label="Nạp thử ví nguồn D">${ic('wallet', 15)}</button>`)}${BUY.map(w => row(w[0], w[1])).join('')}</div>` : ''}</section>`;
    const draw = () => { host.innerHTML = wipe() + check() + trial(); };
    const again = async () => { await load(); draw(); CP.syncAll && CP.syncAll(true); if (window.refreshAdmin) refreshAdmin(); };
    const job = async (b, fn, msg) => { if (busy) return; busy = true; b.disabled = true; const r = await CP.act(fn, msg); busy = false; if (r) await again(); else b.disabled = false; };
    host.addEventListener('change', e => { const k = e.target.dataset.ku; if (!k) return; if (e.target.checked) keep.add(+k); else keep.delete(+k); host.querySelector('.tr-k b').textContent = fmtN(C.users - keep.size); });
    host.addEventListener('click', async e => {
      const at = q => e.target.closest(q), c = at('[data-tc]'); if (c) { copyTxt(c.dataset.tc); return; }
      const g = at('[data-tg]'); if (g) { const k = C.checks[+g.dataset.tg].go; if (k.startsWith('p:')) { goCat('products'); CP.editProduct(+k.slice(2)); } else (GO[k] || (() => {}))(); return; }
      const q = at('[data-tq]'); if (q) { await job(q, async () => ({ ok: 1 }), ''); return; }
      const n = at('[data-tn]'); if (n) { await job(n, () => CP.api('POST', '/api/admin/sample'), 'Đã tạo dữ liệu thử'); return; }
      const b = at('[data-tb]'); if (b) { await job(b, () => CP.api('POST', '/api/admin/sample/big'), 'Đã nạp dữ liệu lớn'); return; }
      if (at('[data-tw]')) { await CP.act(() => CP.api('POST', '/api/admin/sample/topup'), 'Đã nạp thử 1.000.000đ, đơn đang chờ được giao'); return; }
      const x = at('[data-tx]'); if (x) { confirmBox({ title: 'Xóa toàn bộ dữ liệu thử?', body: 'Dữ liệu thật giữ nguyên.', ok: 'Xóa', danger: true, onOk: () => job(x, () => CP.api('DELETE', '/api/admin/sample'), 'Đã xóa dữ liệu thử') }); return; }
      const z = at('[data-tz]'); if (z) confirmBox({ title: `Xóa ${fmtN(C.users - keep.size)} khách và ${fmtN(C.orders)} đơn hàng?`, body: `Xóa cả ${fmtN(C.topups)} lần nạp, ${fmtN(C.claims)} yêu cầu hỗ trợ và nhật ký.${keep.size ? ` Giữ ${keep.size} khách đã tích.` : ''} Bản lưu nằm trong thư mục data, backup.`, ok: 'Xóa', danger: true, onOk: () => job(z, async () => { const r = await CP.api('POST', '/api/admin/commercial', { confirm: true, keep: [...keep] }); setTimeout(() => location.reload(), 1200); return r; }, 'Đã dọn xong, sẵn sàng bán thật') });
    });
    draw();
  };
})();
