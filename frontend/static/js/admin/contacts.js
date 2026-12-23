'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  const HINT = { zalo: '0912 345 678', zalo_group: 'https://zalo.me/g/...', telegram: '@tenban', facebook: 'facebook.com/tentrang', messenger: 'tên trang Facebook', instagram: '@tenban', tiktok: '@tenban', youtube: '@tenkenh', discord: 'https://discord.gg/...', phone: '0912 345 678', email: 'ban@gmail.com', link: 'https://' };
  CP.contactPanel = async host => {
    let L = [], K = {}, H = { on: true, text: '' }, tm = 0; host.innerHTML = CP.skel(4); try { const d = await CP.api('GET', '/api/admin/contacts'); L = d.items; K = d.kinds; H = d.help; } catch (e) { CP.fail(e); return; }
    const save = async msg => { clearTimeout(tm); const r = await CP.act(() => CP.api('PUT', '/api/admin/contacts', { items: L }), msg); if (r && window.PUB) { PUB.contacts = r.pub; ctDraw(); } return r; };
    const saveH = async () => { const r = await CP.act(() => CP.api('PUT', '/api/admin/contacts', { help: H }), 'Đã lưu'); if (r) { H = r.help; if (window.PUB) { PUB.help = H; ctDraw(); } } };
    const row = (c, i) => `<div class="ct-r" data-k="${i}"><button type="button" class="ed-grip" data-cg aria-label="Kéo để đổi thứ tự">${ic('grip-vertical', 15)}</button>${ctIcon(c.kind, 18)}<div class="ct-f2"><label>${K[c.kind]}</label><input class="ed-in" data-cv value="${esc(c.value)}" placeholder="${HINT[c.kind]}" aria-label="Địa chỉ ${K[c.kind]}" autocomplete="off"></div><div class="ct-f2 nm"><label>Tên hiện</label><input class="ed-in" data-cl value="${esc(c.label)}" maxlength="40" placeholder="${K[c.kind]}" aria-label="Tên hiện của ${K[c.kind]}" autocomplete="off"></div><button type="button" class="switch ${c.on ? 'on' : ''}" data-co role="switch" aria-checked="${!!c.on}" aria-label="Hiện ${K[c.kind]}"></button><button type="button" class="cp-act" data-cd aria-label="Xóa ${K[c.kind]}">${ic('trash-2', 16)}</button></div>`;
    const draw = () => { host.innerHTML = `<div class="ct-h2"><h3>Kênh liên hệ</h3><span class="cp-fill"></span><button type="button" class="btn ed-add" data-ca aria-haspopup="menu">${ic('plus', 16)}<span>Thêm kênh</span></button></div><p class="ct-n">Dành cho hợp tác và việc ngoài đơn hàng. Bật kênh nào thì hiện kênh đó.</p>${L.length ? `<div class="ct-t">${L.map(row).join('')}</div>` : CP.empty('Chưa có kênh nào', 'Bấm Thêm kênh để chọn Zalo, Telegram, Facebook...')}
      <div class="ct-hc"><img src="/static/img/stk/help.webp" alt="" width="56"><div class="ct-f2"><label for="ctHt">Lời nhắn của nút hỗ trợ đơn hàng</label><input class="ed-in" id="ctHt" maxlength="120" value="${esc(H.text)}" placeholder="Bấm vào đây, chúng tôi hướng dẫn bạn gửi yêu cầu." autocomplete="off"></div><button type="button" class="switch ${H.on ? 'on' : ''}" data-ho role="switch" aria-checked="${H.on}" aria-label="Hiện nút hỗ trợ đơn hàng"></button></div>`; };
    const at = e => +e.closest('[data-k]').dataset.k;
    host.addEventListener('click', e => {
      const t = e.target, a = t.closest('[data-ca]'); if (a) { CP.menuPop(a, Object.keys(K).map(k => ({ a: k, t: K[k] })), k => { L.push({ kind: k, label: '', value: '', on: true }); draw(); const i = host.querySelectorAll('[data-cv]'); i[i.length - 1].focus(); }); return; }
      const ho = t.closest('[data-ho]'); if (ho) { H.on = !H.on; ho.classList.toggle('on', H.on); ho.setAttribute('aria-checked', H.on); saveH(); return; }
      if (t.closest('[data-co]')) { const c = L[at(t)]; c.on = !c.on; const b = t.closest('[data-co]'); b.classList.toggle('on', c.on); b.setAttribute('aria-checked', c.on); save('Đã lưu'); return; }
      if (t.closest('[data-cd]')) { const i = at(t), c = L[i]; if (!c.value) { L.splice(i, 1); draw(); save(); return; } confirmBox({ title: 'Xóa kênh này?', body: K[c.kind] + ' ' + c.value, ok: 'Xóa', danger: true, onOk: () => { L.splice(i, 1); draw(); save('Đã xóa'); } }); }
    });
    host.addEventListener('input', e => { const t = e.target; if (t.matches('[data-cv]')) L[at(t)].value = t.value; else if (t.matches('[data-cl]')) L[at(t)].label = t.value; });
    host.addEventListener('change', e => { if (e.target.id === 'ctHt') { H.text = e.target.value; saveH(); return; } if (e.target.matches('[data-cv], [data-cl]')) save('Đã lưu'); });
    host.addEventListener('pointerdown', e => { const h = e.target.closest('[data-cg]'); if (!h || e.button || L.length < 2) return; e.preventDefault(); MOTION.drag(h.closest('.ct-r'), e, (i, j) => { if (i === j) return; L.splice(j, 0, L.splice(i, 1)[0]); draw(); save('Đã lưu'); }); });
    draw();
  };
})();
