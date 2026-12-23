'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  const WHO = [['tatca', 'Đủ mọi loại đơn, nạp tiền và yêu cầu hỗ trợ'], ['khachlon', 'Khách lớn, nhiều đơn'], ['nhieudon', 'Vài trăm đơn, để xem bảng dài (chỉ có trong bộ dữ liệu lớn)'], ['baohanh', 'Yêu cầu hỗ trợ dài, nhiều ảnh'], ['daily', 'Đại lý mua qua API'], ['moi', 'Chưa mua lần nào'], ['hetvi', 'Hết tiền trong ví'], ['lauroi', 'Hơn 30 ngày chưa quay lại'], ['bikhoa', 'Bị khóa, không đăng nhập được'], ['ten_rat_dai_de_thu_giao_dien', 'Tên rất dài']];
  const BUY = [['ChatGPT Plus 1 tháng', 'Giao đủ ngay'], ['Netflix Premium 1 tháng', 'Mua từ 2: giao một nửa, hoàn phần thiếu'], ['Spotify Premium 1 tháng', 'Nguồn từ chối, hoàn tiền ngay'], ['YouTube Premium 1 tháng', 'Đang xử lý khoảng 2 phút rồi xong'], ['Canva Pro 1 năm', 'Nguồn không phản hồi, tự thử lại sau 30 giây'], ['Gemini Advanced 1 tháng', 'Hết hàng, báo khi có hàng']];
  CP.trialPanel = async host => {
    let D = null, busy = false; host.innerHTML = CP.skel(5); try { D = await CP.api('GET', '/api/admin/sample'); } catch (e) { CP.fail(e); return; }
    const row = (a, b, x) => `<div class="tr-r"><b>${a}</b><span>${b}</span>${x || ''}</div>`;
    const draw = () => {
      host.innerHTML = `<div class="ct-h2"><h3>Dữ liệu thử</h3><span class="cp-fill"></span>${D.exists ? `<button type="button" class="btn ed-add tr-x" data-tx>${ic('trash-2', 16)}<span>Xóa dữ liệu thử</span></button>` : ''}</div>
      <p class="ct-n">Khách thật không thấy hàng thử. Tài khoản thử chỉ mua được hàng thử nên không tốn tiền ví nguồn thật.</p>
      ${D.exists ? `<div class="tr-k">${[['Khách', D.users], ['Sản phẩm', D.products], ['Đơn hàng', D.orders], ['Yêu cầu hỗ trợ', D.claims], ['Lần nạp', D.topups]].map(x => `<div><small>${x[0]}</small><b class="tnum">${fmtN(x[1])}</b></div>`).join('')}</div>
      <div class="tr-l"><h4>Đăng nhập để xem, mật khẩu chung ${esc(D.password)}</h4>${WHO.map(w => row('thu_' + w[0], w[1], `<button type="button" class="cp-act" data-tc="thu_${w[0]}" aria-label="Sao chép thu_${w[0]}">${ic('copy', 15)}</button>`)).join('')}</div>
      <div class="tr-l"><h4>Mua thử để thấy từng tình huống</h4>${BUY.map(w => row(w[0], w[1])).join('')}</div>` : `<div><button type="button" class="btn btn-primary btn-sm" data-tn>${ic('plus', 14)}Tạo dữ liệu thử</button></div>`}`;
    };
    const again = async () => { D = await CP.api('GET', '/api/admin/sample'); draw(); CP.syncAll && CP.syncAll(true); if (window.refreshAdmin) refreshAdmin(); };
    host.addEventListener('click', async e => {
      const c = e.target.closest('[data-tc]'); if (c) { copyTxt(c.dataset.tc); return; }
      const n = e.target.closest('[data-tn]'); if (n && !busy) { busy = true; n.disabled = true; const r = await CP.act(() => CP.api('POST', '/api/admin/sample'), 'Đã tạo dữ liệu thử'); busy = false; if (r) await again(); else n.disabled = false; return; }
      if (e.target.closest('[data-tx]')) confirmBox({ title: 'Xóa toàn bộ dữ liệu thử?', body: 'Xóa khách, sản phẩm, đơn, nạp tiền và yêu cầu hỗ trợ thử. Hệ thống sao lưu trước khi xóa, dữ liệu thật giữ nguyên.', ok: 'Xóa', danger: true, onOk: async () => { const r = await CP.act(() => CP.api('DELETE', '/api/admin/sample'), 'Đã xóa dữ liệu thử'); if (r) await again(); } });
    });
    draw();
  };
})();
