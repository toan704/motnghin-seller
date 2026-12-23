(function () {
  const G = n => `/static/img/guide/${n}.webp`;
  const DEF_FAQ = [
    { q: 'Đăng ký tài khoản thế nào?', steps: [
      ['Bấm Đăng nhập ở góc trên bên phải.', 'v2-login'],
      ['Chọn Đăng ký, nhập Gmail và mật khẩu bạn muốn dùng. Hoặc bấm Tiếp tục với Google để vào ngay.', 'v2-register']] },
    { q: 'Mua hàng như thế nào?', steps: [
      ['Chọn sản phẩm ở Cửa hàng.', 'v2-product'],
      ['Chọn số lượng rồi bấm Mua ngay. Tiền được trừ từ ví.', 'v2-buy'],
      ['Đơn xong, tài khoản hiện ngay trên màn hình. Bạn xem lại bất cứ lúc nào ở Lịch sử.', 'v2-history']] },
    { q: 'Nạp tiền vào ví thế nào?', steps: [
      ['Mở Nạp tiền trên thanh menu, chọn số tiền rồi bấm Chuyển khoản ngân hàng.', 'v2-topup'],
      ['Quét mã QR bằng ứng dụng ngân hàng và giữ nguyên nội dung chuyển khoản.', 'v2-qr'],
      ['Tiền vào ví tự động sau vài giây, không cần gửi biên lai.']] },
    { q: 'Sản phẩm có bảo hành không?', a: 'Có, thời hạn ghi ở từng sản phẩm. Trong Lịch sử, mỗi đơn hiện số ngày bảo hành còn lại. Trong thời hạn đó, nếu tài khoản lỗi bạn gửi yêu cầu ở mục Hỗ trợ để đổi sản phẩm mới hoặc hoàn tiền vào ví.' },
    { q: 'Gửi yêu cầu hỗ trợ như thế nào?', steps: [
      ['Mở Hỗ trợ trên thanh menu, bấm Gửi yêu cầu.', 'v2-support'],
      ['Chọn đơn đang lỗi, chọn đổi sản phẩm mới hoặc hoàn tiền, mô tả ngắn rồi bấm Gửi yêu cầu. Bạn có thể kèm ảnh.', 'v2-request'],
      ['Theo dõi và phản hồi tiếp ngay trong yêu cầu đó.', 'v2-chat']] },
    { q: 'Làm sao biết yêu cầu đã được phản hồi?', a: 'Mục Hỗ trợ và biểu tượng chuông hiện số, kèm thông báo và âm báo nếu bạn đang mở trang. Bấm vào thông báo để mở đúng yêu cầu.' },
    { q: 'Hoàn tiền được trả vào đâu?', a: 'Tiền hoàn cộng thẳng vào ví và dùng được ngay. Đơn không giao được cũng tự hoàn đủ vào ví.' },
    { q: 'Bao lâu nhận được hàng?', a: 'Hầu hết đơn giao trong vài giây. Một số sản phẩm cần kích hoạt trên email của bạn nên lâu hơn, trạng thái tự cập nhật trong Lịch sử.' }
  ];
  const POL = {
    warranty: 'Mỗi sản phẩm có thời hạn bảo hành riêng, ghi ở trang sản phẩm và trong chi tiết đơn.\nTrong thời hạn, nếu tài khoản không dùng được do lỗi từ phía hệ thống, bạn mở mục Hỗ trợ, bấm Gửi yêu cầu, chọn đơn rồi mô tả lỗi.\nBạn chọn một trong hai cách: hoàn tiền vào ví hoặc đổi sản phẩm mới tương đương. Chúng tôi kiểm tra và phản hồi trong giờ hỗ trợ. Mỗi đơn chỉ gửi được một yêu cầu hỗ trợ.\nKhông hỗ trợ khi tài khoản bị đổi mật khẩu, vi phạm điều khoản của dịch vụ gốc hoặc quá thời hạn.',
    refund: 'Đơn không giao được sẽ tự hoàn đủ tiền vào ví.\nYêu cầu bảo hành chọn hoàn tiền được cộng vào ví theo đúng giá đã mua của số lượng lỗi.\nTiền hoàn nằm trong ví để mua tiếp. Liên hệ chúng tôi nếu cần xử lý trường hợp đặc biệt.',
    terms: 'Dùng sản phẩm đúng mục đích và theo điều khoản của dịch vụ gốc.\nBạn tự bảo quản thông tin đăng nhập của mình. Chúng tôi có quyền khoá tài khoản khi phát hiện gian lận hoặc lạm dụng bảo hành.\nGiá và tồn kho thay đổi theo nguồn cung, giá hiển thị tại thời điểm mua là giá áp dụng.',
    privacy: 'Chúng tôi chỉ lưu thông tin cần thiết để vận hành tài khoản: tên đăng nhập, số điện thoại, lịch sử đơn và giao dịch ví.\nThông tin không bán và không chia sẻ cho bên thứ ba ngoài việc xử lý đơn hàng.\nBạn có thể yêu cầu xoá tài khoản bằng cách liên hệ cửa hàng.'
  };
  const POLT = { warranty: 'Chính sách bảo hành và đổi trả', refund: 'Chính sách hoàn tiền', terms: 'Điều khoản sử dụng', privacy: 'Chính sách bảo mật' };
  const L = () => (PUB && PUB.shop) || {};
  const faqList = () => { const f = (L().faq || []).filter(x => x.q); return f.length ? f : DEF_FAQ; };

  let SEO_T = '';
  function seo() {
    const s = L(); if (!s.name) return;
    const t = s.slogan ? `${s.name} - ${s.slogan}` : s.name, d = s.slogan || s.name;
    document.title = t; SEO_T = t;
    if (!window.__seoObs) { window.__seoObs = new MutationObserver(() => { if (SEO_T && document.title !== SEO_T) document.title = SEO_T; }); window.__seoObs.observe(document.querySelector('title'), { childList: true, characterData: true, subtree: true }); }
    const set = (sel, attr, key, val) => { let m = document.head.querySelector(sel); if (!m) { m = document.createElement('meta'); m.setAttribute(attr, key); document.head.appendChild(m); } m.setAttribute('content', val); };
    set('meta[name="description"]', 'name', 'description', d);
    set('meta[property="og:title"]', 'property', 'og:title', t);
    set('meta[property="og:description"]', 'property', 'og:description', d);
    set('meta[property="og:type"]', 'property', 'og:type', 'website');
    set('meta[property="og:image"]', 'property', 'og:image', location.origin + '/static/logo.png?v=48');
    set('meta[name="twitter:card"]', 'name', 'twitter:card', 'summary');
  }

  const contactRows = () => { const s = L(), o = [];
    if (s.email) o.push(['Email', s.email, 'mailto:' + s.email]);
    return o; };
  const shopRows = () => { const s = L(), o = [];
    if (s.address) o.push(['Địa chỉ', s.address]);
    if (s.hours) o.push(['Giờ hỗ trợ', s.hours]);
    return o; };
  const stepsHtml = f => `<ol class="g-steps">${f.steps.map((s, i) => `<li><span class="g-n">${i + 1}</span><div><p>${esc(s[0])}</p>${s[1] ? `<img src="${G(s[1])}" alt="" loading="lazy" onerror="this.remove()">` : ''}</div></li>`).join('')}</ol>`;
  function helpHtml() {
    const sys = `<button type="button" class="btn btn-primary" onclick="gSupport()">${ic('headset', 17)}<span>Gửi yêu cầu hỗ trợ</span></button>`;
    return `<aside class="g-help" aria-label="Hỗ trợ"><h3>Cần hỗ trợ?</h3><p>Chọn đơn hàng, mô tả vấn đề. Phản hồi hiện ngay trong mục Hỗ trợ.</p><div class="g-help-l">${sys}</div></aside>`;
  }
  window.gSupport = () => { if (ME) go('support'); else openAuth('login'); };
  function faqHtml() {
    const help = helpHtml();
    return `<section class="g-faq ${help ? 'has-help' : ''}" id="gFaq" aria-label="Câu hỏi thường gặp"><div class="g-faq-side"><div class="g-h"><h2>Câu hỏi thường gặp</h2><p>Hướng dẫn nhanh từng bước cho khách mới</p></div>${help}</div><div class="g-faq-list">${faqList().map(f => `<div class="faq-i"><button type="button" class="faq-q" aria-expanded="false" onclick="faqTog(this)"><span>${esc(f.q)}</span>${ic('chevD', 16)}</button><div class="faq-a"><div>${f.steps ? stepsHtml(f) : `<p>${esc(f.a)}</p>`}</div></div></div>`).join('')}</div></section>`;
  }
  function footHtml() {
    const s = L(), r = shopRows().concat(contactRows()), nm = esc(s.company || s.name || 'motnghin');
    return `<footer class="g-foot"><div class="g-foot-top">
      ${r.length ? `<div class="g-col"><h3>Cửa hàng</h3><dl class="g-dl">${r.map(x => `<div><dt>${esc(x[0])}</dt><dd>${x[2] ? `<a href="${esc(x[2])}" target="_blank" rel="noopener">${esc(x[1])}</a>` : esc(x[1])}</dd></div>`).join('')}</dl></div>` : ''}
      <div class="g-col"><h3>Chính sách</h3><ul class="g-ul">${Object.keys(POLT).map(k => `<li><button type="button" onclick="gPolicy('${k}')">${POLT[k]}</button></li>`).join('')}</ul></div>
      <div class="g-col"><h3>Hướng dẫn</h3><ul class="g-ul"><li><button type="button" onclick="gGuide(1)">Mua hàng</button></li><li><button type="button" onclick="gGuide(2)">Nạp tiền</button></li><li><button type="button" onclick="gGuide(4)">Yêu cầu hỗ trợ</button></li><li><button type="button" onclick="gGuide(-1)">Câu hỏi thường gặp</button></li>${PUB.api ? `<li><button type="button" onclick="go('api')">API đại lý</button></li>` : ''}</ul></div>
    </div><div class="g-foot-bot"><div class="g-about"><div class="g-logo"><img src="/static/logo.png?v=48" alt="" width="28" height="28"><b>${esc(s.name || 'motnghin')}</b></div><p>${esc(s.about || s.slogan || 'Tài khoản số giao tự động, thanh toán bằng ví.')}</p></div><div class="g-copy"><span>© ${new Date().getFullYear()} ${nm}. Bảo lưu mọi quyền.</span>${s.tax_id ? `<span>Mã số thuế ${esc(s.tax_id)}</span>` : ''}</div></div></footer>`;
  }
  const infoHtml = () => faqHtml() + footHtml();
  let IO = null;
  function dockWatch() {
    const el = document.getElementById('shopInfo'), dock = document.getElementById('socialDock'); if (!el || !dock || !('IntersectionObserver' in window)) return;
    if (IO) IO.disconnect();
    IO = new IntersectionObserver(es => { dock.classList.toggle('dock-off', es.some(e => e.isIntersecting)); }, { threshold: 0.12 });
    IO.observe(el);
  }
  window.faqTog = b => { const i = b.closest('.faq-i'), on = !i.classList.contains('open'); i.classList.toggle('open', on); b.setAttribute('aria-expanded', on); };
  window.gGuide = n => { const f = document.getElementById('gFaq'); if (!f) return; const items = f.querySelectorAll('.faq-i'); f.scrollIntoView({ behavior: 'smooth', block: 'start' }); if (n >= 0 && items[n]) { items.forEach(i => i.classList.remove('open')); const b = items[n].querySelector('.faq-q'); setTimeout(() => faqTog(b), 250); } };
  window.gPolicy = k => { const s = L(), txt = ((s.policy || {})[k] || '').trim() || POL[k]; let m = document.getElementById('modalPolicy'); if (!m) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalPolicy" onclick="if(event.target===this)closeModal('modalPolicy')"><div class="modal"><div class="modal-hdr"><span id="polT"></span>${kit.close("closeModal('modalPolicy')")}</div><div class="modal-body" id="polB" style="padding-top:6px"></div></div></div>`); } $('#polT').textContent = POLT[k]; $('#polB').innerHTML = txt.split(/\n+/).map(x => `<p class="pol-p">${esc(x)}</p>`).join(''); openModal('modalPolicy'); };

  function mount() {
    const main = document.querySelector('#view-shop .shop-main'); if (!main) return;
    let el = document.getElementById('shopInfo');
    if (!el) { el = document.createElement('div'); el.id = 'shopInfo'; el.className = 'g-info'; main.appendChild(el); }
    const h = infoHtml(); if (el.dataset.h !== h) { el.innerHTML = h; el.dataset.h = h; dockWatch(); } else if (!IO) dockWatch();
  }

  const _rs = renderShop;
  renderShop = function () {
    const g = $('#shopGrid');
    if (g && !SHOP.length) {
      const q = ($('#shopQ') || {}).value;
      if (!window.__shopLoaded) { g.innerHTML = Array.from({ length: 8 }, () => '<div class="ptile sk" aria-hidden="true"><i></i><i></i><i></i></div>').join(''); const n = $('#shopCnt'); if (n) n.textContent = ''; mount(); return; }
      if (!q) { g.innerHTML = `<div class="empty" style="grid-column:1/-1"><span class="ei">${ic('bag', 18)}</span>Sản phẩm sắp có${ME ? '' : `<button class="btn btn-primary btn-sm" style="width:auto;margin-top:8px" onclick="openAuth('register')">${ic('user', 13)}Đăng ký</button>`}</div>`; const n = $('#shopCnt'); if (n) n.textContent = 0; mount(); return; }
    }
    _rs(); mount();
  };
  const _ls = loadShop;
  loadShop = function () { return _ls.apply(this, arguments).then(r => { window.__shopLoaded = true; return r; }, e => { window.__shopLoaded = true; throw e; }); };
  const _me = applyMe; applyMe = function () { _me(); mount(); };
  const _lp = loadPublic; loadPublic = async function () { const r = await _lp.apply(this, arguments); seo(); mount(); return r; };
  setTimeout(() => { if (!window.__shopLoaded && $('#shopGrid') && !$('#shopGrid').children.length) { try { renderShop(); } catch (e) { } } }, 0);
  window.seoRefresh = seo;
})();
