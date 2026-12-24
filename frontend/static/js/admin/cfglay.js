'use strict';
(function () {
  const TREE = [
    ['shop', 'Cửa hàng', 'bag', 'shop', [['home', 'Trang khách', ['Banner đầu trang', 'Thông báo trang chủ']], ['look', 'Giao diện', ['Gương mờ']], ['contact', 'Liên hệ', []], ['plat', 'Nền tảng', ['Nền tảng']], ['stk', 'Sticker', ['Sticker bảo hành']], ['open', 'Đăng nhập, bảo trì', ['Bảo trì', 'Đăng nhập bằng Google']]]],
    ['bank', 'Thanh toán', 'bank', 'bank', []],
    ['wallet', 'Ví và thưởng', 'gift', 'wallet', []],
    ['ops', 'Bán hàng', 'shopping-cart', 'ops', [['qty', 'Số lượng', ['Số lượng hiển thị', 'Khi khách mua quá khả năng của ví nhập hàng', 'Khách hết hàng']], ['give', 'Giao tài khoản', ['Hiển thị tài khoản giao cho khách']], ['api', 'API', []]]],
    ['buy', 'Giá và nguồn', 'truck', '', [['sell', 'Giá bán', null], ['guard', 'Mua hàng', null]]],
    ['tg', 'Thông báo', 'bell', 'tg', [['ch', 'Kênh gửi', ['Kênh gửi']], ['ev', 'Sự kiện', ['Sự kiện và nơi nhận']], ['mail', 'Mẫu thư', []], ['cost', 'Giá nhập', ['Cảnh báo giá nhập']]]],
    ['audit', 'Nhật ký', 'history', '', [['log', 'Thao tác', ['Nhật ký thao tác']], ['bak', 'Sao lưu', ['Sao lưu dữ liệu']], ['trial', 'Dữ liệu thử', []]]]
  ];
  CFG_TABS = TREE.map(t => t.slice(0, 4));
  const kids = k => (TREE.find(t => t[0] === k) || [])[4] || [], subs = {};
  const cur = k => { const l = kids(k); return l.find(s => s[0] === subs[k]) || l[0]; };
  PANES.buy = () => '<div class="cfg-live" id="cfgLive"></div>';
  let flush = null, liveK = '';
  async function live() {
    const h = document.getElementById('cfgLive'), s = cur('buy'); if (!h || S.cfgTab !== 'buy') return; if (h.dataset.k === s[0]) return; h.dataset.k = s[0]; h.className = 'cfg-live gd-b';
    if (s[0] === 'sell') CP.rulesPanel(h, () => CP.syncAll(true)); else { liveK = s[0]; flush = await CP.guardPanel(h, { saved: () => { toast('Đã áp dụng'); CP.syncAll(true); } }); }
  }
  function nav() {
    const n = document.getElementById('cfgNav'); if (!n) return;
    if (!n.querySelector('.cf-t')) n.innerHTML = `<div class="adm-tabs cf-t" role="tablist" aria-label="Mục cấu hình">${TREE.map(([k, l, i, sct]) => `<button type="button" role="tab" class="adm-tab" data-k="${k}" data-s="${sct}" onclick="cfgGo('${k}')">${ic(i, 17)}<span>${l}</span></button>`).join('')}</div><div class="cf-s" role="tablist" aria-label="Mục con"></div>`;
    n.querySelectorAll('.cf-t .adm-tab').forEach(b => { const on = b.dataset.k === S.cfgTab; if (on !== b.classList.contains('active')) { b.classList.toggle('active', on); if (on) b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); } b.setAttribute('aria-selected', on); });
    const s = n.querySelector('.cf-s'), ch = kids(S.cfgTab), c = cur(S.cfgTab);
    if (s.dataset.k !== S.cfgTab) { s.dataset.k = S.cfgTab; s.hidden = ch.length < 2; s.innerHTML = ch.map(x => `<button type="button" role="tab" data-sub="${x[0]}" onclick="cfgGo('${S.cfgTab}','${x[0]}')">${x[1]}</button>`).join(''); }
    s.querySelectorAll('button').forEach(b => { const on = !!c && b.dataset.sub === c[0]; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
  }
  function pick() {
    const pn = document.getElementById('pane-' + S.cfgTab); if (!pn) return; const s = cur(S.cfgTab), t = pn.querySelector('.cfg-top b'); if (t) t.textContent = s ? s[1] : (TREE.find(x => x[0] === S.cfgTab) || [])[1];
    pn.dataset.sub = s ? s[0] : ''; if (s && s[2]) pn.querySelectorAll('.sec').forEach(x => { const h = x.querySelector('.sec-h > span'); x.hidden = !(h && s[2].includes(viText(h).trim())); });
    const ml = S.cfgTab === 'tg' && s[0] === 'mail', h = document.getElementById('mlLive'); if (ml && !h) { pn.insertAdjacentHTML('beforeend', '<div class="cfg-live gd-b" id="mlLive"></div>'); CP.mailPanel(document.getElementById('mlLive')); } else if (h) h.hidden = !ml;
    const cn = S.cfgTab === 'shop' && s[0] === 'contact', ch = document.getElementById('ctLive'); if (cn && !ch) { pn.insertAdjacentHTML('beforeend', '<div class="cfg-live gd-b" id="ctLive"></div>'); CP.contactPanel(document.getElementById('ctLive')); } else if (ch) ch.hidden = !cn;
    const tr = S.cfgTab === 'audit' && s[0] === 'trial', th = document.getElementById('trLive'); if (tr && !th) { pn.insertAdjacentHTML('beforeend', '<div class="cfg-live gd-b" id="trLive"></div>'); CP.trialPanel(document.getElementById('trLive')); } else if (th) th.hidden = !tr;
    const ap = S.cfgTab === 'ops' && s[0] === 'api', ah = document.getElementById('apLive'); if (ap && !ah) { pn.insertAdjacentHTML('beforeend', '<div class="cfg-live gd-b" id="apLive"></div>'); CP.apiPanel(document.getElementById('apLive')); } else if (ah) ah.hidden = !ap;
    live();
  }
  window.cfgPick = pick;
  function head() {
    const c = document.querySelector('#adm-cfg > .card'); if (!c || c.querySelector('.card-hdr')) return;
    c.insertAdjacentHTML('afterbegin', `<div class="card-hdr"><h2>Cấu hình</h2><div class="cp-search cfg-q">${ic('search', 16)}<input type="text" id="cfgQ" placeholder="Tìm cài đặt" aria-label="Tìm cài đặt" autocomplete="off"><div class="cfg-res" id="cfgRes" hidden></div></div></div>`);
    const q = c.querySelector('#cfgQ'); q.addEventListener('input', () => find(q.value)); q.addEventListener('keydown', e => { if (e.key === 'Escape') { q.value = ''; find(''); } if (e.key === 'Enter') { const b = document.querySelector('#cfgRes [data-hit]'); b && b.click(); } }); document.addEventListener('mousedown', e => { if (!e.target.closest('.cfg-q')) document.getElementById('cfgRes').hidden = true; }); q.addEventListener('focus', () => { if (q.value) find(q.value); });
  }
  let IDX = null;
  function index() {
    if (IDX) return IDX; IDX = []; const box = document.createElement('template');
    TREE.forEach(([k, l, , , ch]) => {
      if (k === 'tg') ['Mẫu thư gửi khách', 'Lời chào trong thư', 'Dòng cuối thư', 'Icon Zalo trong thư', 'Địa chỉ web trong thư', 'Mẫu thư nạp tiền', 'Mẫu thư đơn hàng'].forEach(t => IDX.push({ k, s: 'mail', t, g: 'Mẫu thư' }));
      if (k === 'audit') ['Dữ liệu thử', 'Dữ liệu mẫu', 'Xóa dữ liệu thử'].forEach(t => IDX.push({ k, s: 'trial', t, g: 'Dữ liệu thử' }));
      if (k === 'ops') ['API', 'Khóa API', 'Giới hạn lượt gọi API'].forEach(t => IDX.push({ k, s: 'api', t, g: 'API' }));
      if (k === 'shop') ['Kênh liên hệ', 'Zalo', 'Nhóm Zalo', 'Telegram', 'Facebook', 'Messenger', 'Nút liên hệ góc phải'].forEach(t => IDX.push({ k, s: 'contact', t, g: 'Liên hệ' }));
      if (k === 'buy') { [['Quy tắc giá bán', 'sell'], ['Làm tròn giá bán', 'sell'], ['Lãi tối thiểu', 'sell'], ['Mua từ nguồn nào trước', 'guard'], ['Khi nguồn vượt giới hạn', 'guard'], ['Giá nhập tăng quá', 'guard']].forEach(([t, s]) => IDX.push({ k, s, t, g: l })); return; }
      try { box.innerHTML = PANES[k](); } catch (e) { return; }
      box.content.querySelectorAll('.sec').forEach(sc => { const h = ((sc.querySelector('.sec-h > span') || {}).textContent || '').trim(), s = (ch.find(c => c[2] && c[2].includes(h)) || [])[0]; if (h) IDX.push({ k, s, t: h, g: l }); sc.querySelectorAll('.fg > label, .ol, .ev-r > span:first-child, .ch-t').forEach(x => { const t = x.textContent.trim(); if (t && t !== 'Sự kiện') IDX.push({ k, s, t, g: h || l }); }); });
    });
    return IDX;
  }
  function find(v) {
    const ws = CP.words(v), n = document.getElementById('cfgRes'); n.hidden = !ws.length; if (!ws.length) return; const seen = new Set(), l = index().filter(x => CP.hit(CP.norm(x.t + ' ' + x.g), ws) && !seen.has(x.k + x.t) && seen.add(x.k + x.t)).slice(0, 10);
    n.innerHTML = l.length ? l.map((x, i) => `<button type="button" class="ct-h" data-hit="${i}"><span>${CP.hl(x.t, ws)}</span><small>${esc(x.g)}</small></button>`).join('') : '<div class="cb0">Không có kết quả</div>';
    n.querySelectorAll('[data-hit]').forEach(b => b.onclick = () => { const x = l[+b.dataset.hit]; document.getElementById('cfgQ').value = ''; n.hidden = true; cfgGo(x.k, x.s); setTimeout(() => { const e = [...document.querySelectorAll('#pane-' + x.k + ' label, #pane-' + x.k + ' .ol, #pane-' + x.k + ' h3, #pane-' + x.k + ' .sec-h > span, #pane-' + x.k + ' .ev-r > span')].find(z => viText(z).trim() === x.t); if (e) { e.scrollIntoView({ block: 'center' }); e.classList.add('cfg-hit'); setTimeout(() => e.classList.remove('cfg-hit'), 1600); } }, 260); });
  }
  const _r = renderCfg; renderCfg = window.renderCfg = function () { if (!TREE.some(t => t[0] === S.cfgTab)) S.cfgTab = 'shop'; head(); _r.apply(this, arguments); nav(); pick(); IDX = null; };
  const _g = cfgGo;
  window.cfgGo = cfgGo = function (k, s) {
    if (k === 'price') { k = 'buy'; s = 'sell'; } if (k === 'sup') { go('admin', 'products'); CP.setView && CP.setView('sources'); return; }
    if (flush && liveK) { flush(); flush = null; liveK = ''; } if (s) subs[k] = s; _g(k); nav(); pick(); if (typeof cfgDirty === 'function') cfgDirty(); const m = document.getElementById('cfgMain'); if (m) m.scrollTop = 0;
  };
  S.cfgTab = 'shop';
})();
