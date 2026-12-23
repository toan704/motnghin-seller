'use strict';
(function () {
  const O = { code: 'DH8K2M', status: 'completed', product_name: 'CapCut Pro 30 ngày', qty: 1, total: 10000, accounts: ['taikhoan@mail.com|matkhau'] };
  const EP = [
    ['balance', 'Số dư', 'GET', '/balance', 'Xem số tiền còn trong ví.', [], null, { ok: true, balance: 1250000 }],
    ['products', 'Sản phẩm', 'GET', '/products', 'Danh sách sản phẩm đang bán, kèm giá và số lượng còn.', [], null, { ok: true, products: [{ id: 3, name: 'CapCut Pro 30 ngày', price: 10000, stock: 64 }] }],
    ['order', 'Mua hàng', 'POST', '/orders', 'Trừ tiền trong ví và trả tài khoản ngay.', [['product_id', 'Mã sản phẩm'], ['qty', 'Số lượng'], ['ref', 'Mã riêng của bạn. Gửi lại cùng mã sẽ nhận đơn cũ, không trừ tiền hai lần']], { product_id: 3, qty: 1, ref: 'don-1001' }, { ok: true, balance: 1240000, order: O }],
    ['get', 'Xem đơn', 'GET', '/orders/DH8K2M', 'Dùng khi đơn trả về processing. Gọi lại sau vài giây cho đến khi có kết quả.', [['processing', 'Đang lấy hàng'], ['completed', 'Đã giao, có tài khoản'], ['failed', 'Không giao được, tiền đã hoàn vào ví']], null, { ok: true, order: O }]
  ];
  const PG = [['start', 'Kết nối'], ...EP.map(e => [e[0], e[1]])];
  let cur = 'start', keys = null;
  const base = () => ((PUB && PUB.public_url) || location.origin).replace(/\/$/, '') + '/api/v1', J = o => JSON.stringify(o, null, 2);
  const hl = s => esc(s).replace(/(&quot;[^&\n]*?&quot;)(\s*:)?/g, (m, a, c) => c ? `<i class="k">${a}</i>${c}` : `<i class="s">${a}</i>`);
  const box = (t, txt) => `<div class="ad-c"><div class="ad-ch"><span>${t}</span><button type="button" onclick="apiCopy(this)">${ic('copy', 13)}Sao chép</button></div><pre tabindex="0">${hl(txt)}</pre></div>`;
  const list = l => `<dl class="ad-p">${l.map(x => `<div><dt><code>${x[0]}</code></dt><dd>${x[1]}</dd></div>`).join('')}</dl>`;
  function page(k) {
    if (k === 'start') return `<h1>Kết nối</h1><p>Mua hàng tự động từ web hoặc bot của bạn. Tạo khóa, rồi gửi kèm khóa ở mỗi lượt gọi.</p><div id="apKeys">${keyBox()}</div>${box('Địa chỉ', base())}${box('Tiêu đề gửi kèm', 'Authorization: Bearer KHOA_API')}<p class="ad-n">Khi có lỗi, kết quả là <code>ok: false</code> kèm <code>error</code> nói rõ lý do. Không đặt khóa trong trang web hoặc ứng dụng của khách.</p>`;
    const e = EP.find(x => x[0] === k);
    return `<h1>${e[1]}</h1><p>${e[4]}</p><div class="ad-u"><b class="${e[2] === 'GET' ? 'g' : 'p'}">${e[2]}</b><code>${esc(base() + e[3])}</code><button type="button" onclick="copyTxt(this.previousElementSibling.textContent)" aria-label="Sao chép địa chỉ" data-tip="Sao chép">${ic('copy', 14)}</button></div>${e[5].length ? list(e[5]) : ''}${e[6] ? `<div class="ad-2">${box('Gửi', J(e[6]))}${box('Nhận', J(e[7]))}</div>` : box('Nhận', J(e[7]))}`;
  }

  function keyBox() {
    if (!ME) return `<div class="ap-k0"><span>Đăng nhập để tạo khóa API.</span><button type="button" class="btn btn-primary btn-sm" onclick="openAuth('login')">${ic('login', 14)}Đăng nhập</button></div>`;
    if (!keys) return kit.skel ? '<div class="ap-k0"><span>Đang tải khóa</span></div>' : '';
    return `<div class="ap-kh"><span class="muted">${keys.length ? keys.length + ' khóa đang dùng' : 'Chưa có khóa nào'}</span><button type="button" class="btn btn-primary btn-sm" onclick="apiNew()">${ic('plus', 14)}Tạo khóa</button></div>${keys.length ? `<div class="ap-kl">${keys.map(k => `<div class="ap-kr"><span class="i">${ic('key-round', 17)}</span><div class="n"><b>${esc(k.name)}</b><small>${esc(k.hint)}</small></div><div class="m"><span>${k.buy ? 'Xem, mua và nạp' : 'Chỉ xem'}</span><small>${k.ips ? k.ips.split(',').length + ' địa chỉ IP' : 'Mọi địa chỉ IP'}</small></div><div class="m"><span>${k.last_at ? dt(k.last_at * 1000) : 'Chưa dùng'}</span><small>${k.last_ip ? 'Từ ' + esc(k.last_ip) : 'Lần gọi gần nhất'}</small></div><button type="button" class="icon-btn" onclick="apiDel(${k.id})" aria-label="Xóa khóa ${esc(k.name)}" data-tip="Xóa khóa">${ic('trash-2', 15)}</button></div>`).join('')}</div>` : ''}`;
  }
  const keyDraw = () => { const b = document.getElementById('apKeys'); if (b) b.innerHTML = keyBox(); };
  window.apiDraw = async function () {
    const h = document.getElementById('apBody'); if (!h) return;
    if (!document.getElementById('adMain')) h.innerHTML = `<nav class="ad-nav" id="adNav" aria-label="Tài liệu API"><h2>API đại lý</h2>${PG.map(p => `<button type="button" data-to="${p[0]}" onclick="apiTo('${p[0]}')">${p[1]}</button>`).join('')}</nav><article class="ad-m" id="adMain"></article>`;
    draw(); if (ME) { try { keys = (await API.get('/api/me/keys')).keys; keyDraw(); } catch (e) { toast(e.message, 1); } }
  };
  function draw() { const m = document.getElementById('adMain'); if (!m) return; m.innerHTML = `<div>${page(cur)}</div>`; document.querySelectorAll('#adNav button').forEach(b => { const on = b.dataset.to === cur; b.classList.toggle('on', on); on ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); }); }
  window.apiTo = k => { if (!PG.some(p => p[0] === k) || k === cur) return; cur = k; draw(); const m = document.getElementById('adMain'); m.scrollTop = 0; m.firstChild.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 140, easing: 'ease-out' }); };
  window.apiCopy = b => copyTxt(b.closest('.ad-c').querySelector('pre').textContent);
  function modal(html) {
    let m = document.getElementById('modalApi'); if (!m) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalApi"><div class="modal ap-md"><div class="modal-hdr"><span id="apMt"></span>${kit.close("closeModal('modalApi')")}</div><div class="modal-body" id="apMb"></div></div></div>`); m = document.getElementById('modalApi'); }
    document.getElementById('apMt').textContent = html[0]; document.getElementById('apMb').innerHTML = html[1]; openModal('modalApi');
  }
  let buyOk = true;
  window.apiNew = () => { buyOk = true; modal(['Tạo khóa API', `<div class="ap-f"><div class="fg"><label for="akName">Tên khóa</label><input id="akName" class="inp no-ico" maxlength="40" placeholder="Ví dụ: Bot Telegram" autocomplete="off"></div>
    <div class="ap-sw"><span>Cho phép mua và nạp tiền<small>Tắt nếu chỉ cần xem giá, số dư</small></span><button type="button" class="switch on" id="akBuy" role="switch" aria-checked="true" aria-label="Cho phép mua và nạp tiền" onclick="apiBuy(this)"></button></div>
    <div class="fg"><label for="akIps">Chỉ cho phép từ địa chỉ IP</label><input id="akIps" class="inp no-ico" placeholder="Để trống là mọi nơi, cách nhau bằng dấu phẩy" autocomplete="off"></div><div class="inline-err" id="akErr"></div><div class="btn-row"><button type="button" class="btn btn-ghost no" onclick="closeModal('modalApi')">Hủy</button><button type="button" class="btn btn-primary" id="akGo" onclick="apiMake()">${ic('key-round', 14)}Tạo khóa</button></div></div>`]); };
  window.apiBuy = b => { buyOk = !buyOk; b.classList.toggle('on', buyOk); b.setAttribute('aria-checked', buyOk); };
  window.apiMake = async () => {
    const er = document.getElementById('akErr'), go = document.getElementById('akGo'); er.classList.remove('show'); go.disabled = true;
    try {
      const d = await API.post('/api/me/keys', { name: document.getElementById('akName').value, buy: buyOk, ips: document.getElementById('akIps').value }); keys = d.keys; keyDraw();
      modal(['Khóa đã sẵn sàng', `<div class="ap-f"><p class="ap-n">Sao chép và cất ngay. Khóa chỉ hiện một lần, ai có khóa đều dùng được tiền trong ví của bạn.</p><div class="ap-key"><code id="akVal">${esc(d.key)}</code><button type="button" class="btn btn-ghost btn-sm" onclick="copyTxt(document.getElementById('akVal').textContent)">${ic('copy', 14)}Sao chép</button></div><div class="btn-row"><button type="button" class="btn btn-primary" onclick="closeModal('modalApi');document.getElementById('apMb').innerHTML=''">Đã cất khóa</button></div></div>`]);
    } catch (e) { er.textContent = e.message; er.classList.add('show'); go.disabled = false; }
  };
  window.apiDel = id => { const k = keys.find(x => x.id === id); confirmBox({ title: 'Xóa khóa này?', body: `Web hoặc bot đang dùng khóa ${k.name} sẽ ngừng kết nối ngay.`, ok: 'Xóa', danger: true, onOk: async () => { try { keys = (await API.del('/api/me/keys/' + id)).keys; keyDraw(); toast('Đã xóa khóa'); } catch (e) { toast(e.message, 1); } } }); };
})();
