'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  CP.apiPanel = async host => {
    let D = null; host.innerHTML = CP.skel(4); try { D = await CP.api('GET', '/api/admin/api'); } catch (e) { CP.fail(e); return; }
    const draw = () => {
      host.innerHTML = `<div class="ct-h2"><h3>API đại lý</h3><span class="cp-fill"></span><button type="button" class="btn ed-add" data-ad>${ic('code', 16)}<span>Xem tài liệu</span></button></div>
      <div class="ap-sw"><span>Cho khách kết nối bằng API<small>Mua, nạp tiền, xem giá và số dư từ web hoặc bot riêng</small></span><button type="button" class="switch ${D.on ? 'on' : ''}" data-ao role="switch" aria-checked="${D.on}" aria-label="Cho khách kết nối bằng API"></button></div>
      <div class="ap-sw"><label for="apRate">Lượt gọi mỗi phút<small>Tính cho từng khách, từ 10 đến 600</small></label><input class="ed-in tnum" id="apRate" inputmode="numeric" value="${D.rate}"></div>
      <h3 class="ap-h3">Đại lý đang kết nối</h3>${D.agents.length ? `<div class="bz-tw ap-tw"><table class="bz-tb"><thead><tr><th>Khách</th><th>Khóa</th><th class="h">Gọi gần nhất</th><th class="num">Đơn 30 ngày</th><th class="num">Tiền mua</th><th class="num"></th></tr></thead><tbody>${D.agents.map(a => a.keys.map((k, i) => `<tr><td>${i ? '' : esc(a.username)}</td><td>${esc(k.name)}<small>${esc(k.hint)}${k.buy ? '' : ', chỉ xem'}</small></td><td class="h">${k.last_at ? dt(k.last_at * 1000) + `<small>${esc(k.last_ip)}</small>` : 'Chưa dùng'}</td><td class="num tnum">${i ? '' : a.orders}</td><td class="num tnum">${i ? '' : fmt(a.rev)}</td><td class="num"><button type="button" class="cp-act" data-ax="${k.id}" aria-label="Thu hồi khóa ${esc(k.name)} của ${esc(a.username)}">${ic('trash-2', 16)}</button></td></tr>`).join('')).join('')}</tbody></table></div>` : CP.empty('Chưa có đại lý nào', 'Khách tạo khóa ở mục API đại lý trong menu của họ')}`;
    };
    const put = async (b, m) => { const r = await CP.act(() => CP.api('PUT', '/api/admin/api', b), m); if (r) { D = r; PUB.api = D.on; draw(); renderRail(); } };
    host.addEventListener('click', e => {
      const t = e.target; if (t.closest('[data-ad]')) { go('api'); return; } if (t.closest('[data-ao]')) { put({ on: !D.on }, D.on ? 'Đã tắt API' : 'Đã bật API'); return; }
      const x = t.closest('[data-ax]'); if (x) confirmBox({ title: 'Thu hồi khóa này?', body: 'Đại lý sẽ mất kết nối ngay. Tiền trong ví của họ không đổi.', ok: 'Thu hồi', danger: true, onOk: async () => { const r = await CP.act(() => CP.api('DELETE', '/api/admin/api/keys/' + x.dataset.ax), 'Đã thu hồi'); if (r) { D = r; draw(); } } });
    });
    host.addEventListener('change', e => { if (e.target.id === 'apRate') put({ rate: +e.target.value || 120 }, 'Đã lưu'); });
    draw();
  };
})();
