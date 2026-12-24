'use strict';
(function () {
  const O = { code: 'DH8K2M', status: 'completed', product_name: 'CapCut Pro 30 ngày', qty: 1, total: 10000, accounts: ['taikhoan@mail.com|matkhau'] };
  const EP = [
    ['balance', 'Số dư', 'GET', '/balance', 'Xem số tiền còn trong ví.', [], null, { ok: true, balance: 1250000 }],
    ['products', 'Sản phẩm', 'GET', '/products', 'Danh sách sản phẩm đang bán, kèm giá và số lượng còn.', [], null, { ok: true, products: [{ id: 3, name: 'CapCut Pro 30 ngày', price: 10000, stock: 64 }] }],
    ['order', 'Mua hàng', 'POST', '/orders', 'Trừ tiền trong ví và trả tài khoản ngay.', [['product_id', 'Mã sản phẩm'], ['qty', 'Số lượng'], ['ref', 'Mã riêng của bạn. Gửi lại cùng mã sẽ nhận đơn cũ, không trừ tiền hai lần']], { product_id: 3, qty: 1, ref: 'don-1001' }, { ok: true, balance: 1240000, order: O }],
    ['get', 'Xem đơn', 'GET', '/orders/DH8K2M', 'Dùng khi đơn trả về processing. Gọi lại sau vài giây cho đến khi có kết quả.', [['processing', 'Đang lấy hàng'], ['completed', 'Đã giao, có tài khoản'], ['failed', 'Không giao được, tiền đã hoàn vào ví']], null, { ok: true, order: O }]
  ];
  const IC = { start: 'plug', balance: 'wallet', products: 'package', order: 'shopping-cart', get: 'receipt' };
  const PG = [['start', 'Kết nối'], ...EP.map(e => [e[0], e[1], e[2]])];
  let cur = 'start', keys = null, fresh = '';
  const base = () => ((PUB && PUB.public_url) || location.origin).replace(/\/$/, '') + '/api/v1', J = o => JSON.stringify(o, null, 2);
  const hl = s => esc(s).replace(/(&quot;[^&\n]*?&quot;)(\s*:)?/g, (m, a, c) => c ? `<i class="k">${a}</i>${c}` : `<i class="s">${a}</i>`);
  const box = txt => `<div class="ad-c"><pre tabindex="0">${hl(txt)}</pre><button type="button" onclick="apiCopy(this)" aria-label="Sao chép" data-tip="Sao chép">${ic('copy', 15)}</button></div>`;
  const list = l => `<dl class="ad-p">${l.map(x => `<div><dt><code>${x[0]}</code></dt><dd>${x[1]}</dd></div>`).join('')}</dl>`;
  const tag = m => `<em class="ad-mt ${m === 'GET' ? 'g' : 'p'}">${m}</em>`, note = t => `<p class="ad-n">${t}</p>`;
  const NOTE = { products: 'Giá trả về là giá theo hạng thành viên của bạn.', get: 'Gọi lại mỗi 5 giây là đủ.' };
  function page(k) {
    const head = (t, d) => `<header class="ad-hd"><h1>${t}</h1><p>${d}</p></header>`;
    if (k === 'start') return `${head('Kết nối', 'Bán hàng tự động trên web hoặc bot của bạn.')}<div class="ad-g"><section><div id="apKeys">${keyBox()}</div></section>
      <section><h2>Gọi thử</h2>${box(`curl ${base()}/balance \\\n  -H "Authorization: Bearer ${fresh || 'KHOA_API'}"`)}${note('Có lỗi thì <code>ok</code> là <code>false</code>, lý do nằm ở <code>error</code>.')}</section></div>`;
    const e = EP.find(x => x[0] === k), url = `<div class="ad-u">${tag(e[2])}<code>/api/v1${esc(e[3])}</code><button type="button" onclick="copyTxt('${esc(base() + e[3])}')" aria-label="Sao chép địa chỉ" data-tip="Sao chép">${ic('copy', 15)}</button></div>`;
    const l = `${e[5].length ? `<h2>${k === 'get' ? 'Trạng thái đơn' : 'Dữ liệu gửi'}</h2>${list(e[5])}` : ''}${NOTE[k] ? note(NOTE[k]) : ''}`, r = `${e[6] ? `<h2>Gửi</h2>${box(J(e[6]))}` : ''}<h2>Nhận</h2>${box(J(e[7]))}`;
    return `${head(e[1], e[4])}${url}${e[5].length ? `<div class="ad-g"><section>${l}</section><section>${r}</section></div>` : `<section class="ad-1">${r}${l}</section>`}`;
  }

  function keyBox() {
    const top = b => `<div class="ad-kh"><h2>Khóa của bạn</h2>${b}</div>`;
    if (!ME) return top(`<button type="button" class="btn btn-primary btn-sm" onclick="openAuth('login')">${ic('login', 14)}Đăng nhập để tạo khóa</button>`);
    if (!keys) return top('') + '<p class="ad-n">Đang tải khóa</p>';
    return `${top(`<button type="button" class="btn ${fresh ? 'btn-ghost' : 'btn-primary'} btn-sm" id="akGo" onclick="apiNew()">${ic('plus', 14)}Tạo khóa</button>`)}${fresh ? `<div class="ap-new"><div class="ap-key"><code id="akVal">${esc(fresh)}</code><button type="button" class="btn btn-primary btn-sm" onclick="copyTxt(document.getElementById('akVal').textContent)">${ic('copy', 14)}Sao chép</button></div><small>Cất khóa ngay, rời trang là không xem lại được.</small></div>` : ''}${keys.length ? `<div class="ap-kl">${keys.map(k => `<div class="ap-kr"><code>${esc(k.hint)}</code><small class="tnum">${k.last_at ? 'Dùng ' + dt(k.last_at * 1000) : 'Chưa dùng'}</small><button type="button" class="icon-btn" onclick="apiDel(${k.id})" aria-label="Xóa khóa ${esc(k.hint)}" data-tip="Xóa khóa">${ic('trash-2', 15)}</button></div>`).join('')}</div>` : ''}`;
  }
  const keyDraw = () => { const b = document.getElementById('apKeys'); if (b) b.innerHTML = keyBox(); };
  window.apiDraw = async function () {
    const h = document.getElementById('apBody'); if (!h) return;
    const nb = p => `<button type="button" data-to="${p[0]}" onclick="apiTo('${p[0]}')">${ic(IC[p[0]], 16)}<span>${p[1]}</span>${p[2] ? tag(p[2]) : ''}</button>`;
    if (!document.getElementById('adMain')) h.innerHTML = `<nav class="ad-nav" id="adNav" aria-label="Tài liệu API">${PG.map(nb).join('')}</nav><article class="ad-m" id="adMain"></article>`;
    draw(); if (ME) { try { keys = (await API.get('/api/me/keys')).keys; keyDraw(); } catch (e) { toast(e.message, 1); } }
  };
  function draw() { const m = document.getElementById('adMain'); if (!m) return; m.innerHTML = `<div>${page(cur)}</div>`; document.querySelectorAll('#adNav button').forEach(b => { const on = b.dataset.to === cur; b.classList.toggle('on', on); on ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); }); }
  window.apiTo = k => { if (!PG.some(p => p[0] === k) || k === cur) return; cur = k; fresh = ''; draw(); const m = document.getElementById('adMain'); m.scrollTop = 0; m.firstChild.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 140, easing: 'ease-out' }); };
  window.apiCopy = b => copyTxt(b.closest('.ad-c').querySelector('pre').textContent);
  let busy = false;
  window.apiNew = async () => {
    if (busy) return; busy = true; const go = document.getElementById('akGo'); if (go) go.disabled = true;
    try { const d = await API.post('/api/me/keys', {}); keys = d.keys; fresh = d.key; draw(); } catch (e) { toast(e.message, 1); }
    busy = false; keyDraw();
  };
  window.apiDel = id => { const k = keys.find(x => x.id === id); confirmBox({ title: 'Xóa khóa này?', body: `Web hoặc bot đang dùng khóa ${k.hint} sẽ ngừng kết nối ngay.`, ok: 'Xóa', danger: true, onOk: async () => { try { keys = (await API.del('/api/me/keys/' + id)).keys; fresh = ''; draw(); toast('Đã xóa khóa'); } catch (e) { toast(e.message, 1); } } }); };
})();
