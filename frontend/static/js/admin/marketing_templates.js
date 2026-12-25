'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, MK = window.MK, A = MK.A, $id = i => document.getElementById(i), copy = x => JSON.parse(JSON.stringify(x));
  const HUE = [['#e04f0a', 'Cam'], ['#1d4ed8', 'Xanh dương'], ['#15803d', 'Xanh lá'], ['#7c3aed', 'Tím'], ['#be123c', 'Đỏ'], ['#1f2937', 'Đen']];
  const NEW = {
    title: ['heading', 'Tựa', () => ({ t: 'title', text: 'Tựa thư', logo: '' })], text: ['type', 'Chữ', () => ({ t: 'text', text: 'Viết lời nhắn ở đây.' })], image: ['image', 'Ảnh', () => ({ t: 'image', src: '', url: '' })],
    items: ['tag', 'Bảng giá', () => ({ t: 'items', rows: [{ pid: 0, icon: 'tag', name: 'Tên gói', price: '10.000đ', old: '' }] })], button: ['link', 'Mời xem', () => ({ t: 'button', kind: 'link', text: 'Xem chi tiết và tham khảo thêm tại', url: '' })],
    note: ['info', 'Ghi chú', () => ({ t: 'note', text: 'Ghi chú nhỏ.' })], social: ['message-circle', 'Liên hệ', () => ({ t: 'social', text: '', off: [] })], line: ['minus', 'Vạch', () => ({ t: 'line' })], head: ['store', 'Đầu thư', () => ({ t: 'head', avatar: '', name: '', sub: '' })], html: ['code', 'Mã HTML', null],
  };
  const BLANK = () => ({ name: '', subject: '', data: { color: HUE[0][0], blocks: [NEW.head[2](), NEW.title[2](), NEW.text[2](), NEW.items[2](), NEW.button[2](), NEW.social[2]()] } });
  let ed = false, L = null, id = 0, E = null, was = '', prods = null, seq = 0, sel = -1, line = -1, root = null;
  const B = () => E.data.blocks, dirty = () => !!E && JSON.stringify(E) !== was, page = () => B().length === 1 && B()[0].t === 'html' && /<(html|body)\b/i.test(B()[0].code);
  const open = t => { id = t ? t.id : 0; E = t ? copy({ name: t.name, subject: t.subject, data: t.data }) : BLANK(); was = JSON.stringify(E); sel = line = -1; };
  const pic = t => { const b = t.data.blocks.find(x => x.t === 'title' && x.logo) || t.data.blocks.find(x => x.t === 'image' && x.src); return b ? `<img src="${esc(b.logo || b.src)}" alt="" loading="lazy">` : ic('file-text', 20); };
  const tr = t => `<tr class="clickable" data-i="${t.id}" tabindex="0"><td class="mk-nm"><div class="mk-tn0"><span class="mk-pi">${pic(t)}</span><span><b data-noi18n>${esc(t.name)}</b><small data-noi18n>${esc(t.subject)}</small></span></div></td><td class="num tnum">${CP.num(t.sent)}</td><td class="num tnum ${t.replied ? '' : 'mu'}">${CP.num(t.replied)}</td><td class="num tnum h">${t.used_at ? MK.dt(t.used_at) : '—'}</td><td class="mk-ac">${MK.acts([['go', 'send', 'Gửi bằng mẫu này', 'go'], ['ed', 'pen-line', 'Sửa'], ['copy', 'copy', 'Nhân bản'], ['rm', 'trash-2', 'Xóa']])}</td></tr>`;
  function table() { ed = false; E = null; const m = $id('mkMain'); m.classList.remove('ed'); $id('mkTools').innerHTML = MK.V.mau.tools(); m.innerHTML = L.length ? `<div class="mk-sc"><table class="bz-tb"><thead><tr><th>Mẫu thư</th><th class="num">Đã gửi</th><th class="num">Phản hồi</th><th class="num h">Gửi lần cuối</th><th></th></tr></thead><tbody>${L.map(tr).join('')}</tbody></table></div>` : CP.empty('Chưa có mẫu thư', 'Soạn một mẫu để bắt đầu gửi.', MK.btn('new', 'plus', 'Mẫu mới')); }
  function editor(t, from) {
    ed = true; open(t); if (from) { E = { ...from, name: from.name + ' (bản sao)' }; } root = null; const m = $id('mkMain'); m.classList.add('ed'); m.scrollTop = 0; $id('mkTools').innerHTML = '';
    m.innerHTML = '<div class="mk-tp"><section class="mk-pv" id="mtP" aria-label="Thư, bấm vào để sửa"><header class="mk-tb"><button type="button" class="sp-ib" data-k="back" aria-label="Về danh sách mẫu thư">' + ic('arrow-left', 18) + '</button><div id="mtB" role="toolbar" aria-label="Sửa khối"></div></header><div class="mk-cv"><div id="mtC"></div><div id="mtR" class="mk-lt" hidden></div></div></section><section class="mk-tf" id="mtF"></section></div>'; all();
  }
  const sync = () => { const b = $id('mtS'); if (b) b.disabled = !dirty(); }, warn = l => kit.put($id('mtW'), l.map(x => `<li class="wa">${ic('circle-alert', 15)}<span>${esc(x)}</span></li>`).join(''));

  async function paint() {
    const n = ++seq, sent = JSON.stringify(E.data); try {
      const r = await A('POST', '/templates/preview', { subject: E.subject, data: E.data, edit: true }); if (n !== seq || !$id('mtC')) return; if (JSON.stringify(E.data) !== sent) { paint(); return; }
      const clean = JSON.stringify(E) === was; E.data = r.data; if (clean) was = JSON.stringify(E); warn(r.warn); show(r.html); mark(); sync();
    } catch (e) { if (n === seq && !e.net) CP.fail(e); }
  }
  const check = CP.debounce(async () => { const n = seq; try { const r = await A('POST', '/templates/preview', { subject: E.subject, data: E.data, edit: true }); if (n === seq && $id('mtC')) warn(r.warn); } catch (e) { } }, 500);
  function show(html) {
    const host = $id('mtC'); if (page()) { host.hidden = true; $id('mtR').hidden = false; MK.frame($id('mtR'), html); return; }
    host.hidden = false; $id('mtR').hidden = true; const d = new DOMParser().parseFromString(html, 'text/html');
    d.querySelectorAll('script,iframe,object,embed,link,meta,base').forEach(x => x.remove()); d.querySelectorAll('*').forEach(x => [...x.attributes].forEach(a => { if (/^on/i.test(a.name) || /^\s*javascript:/i.test(a.value)) x.removeAttribute(a.name); }));
    if (!root) { root = host.shadowRoot || host.attachShadow({ mode: 'open' }); bind(); }
    root.innerHTML = `<style>:host{display:block}*{box-sizing:border-box}a{cursor:default}[data-b]{position:relative;cursor:pointer;border-radius:6px;outline:1px solid transparent;outline-offset:1px}@media (hover:hover){[data-b]:hover{outline-color:#cbd5e1}}[data-b].on{outline:0;background:color-mix(in srgb,${esc(E.data.color)} 9%,transparent);box-shadow:0 0 0 6px color-mix(in srgb,${esc(E.data.color)} 9%,transparent)}[data-r].on td{background:#f8fafc}[data-f]{outline:0;cursor:text;min-width:24px}[data-f]:empty::before{content:attr(data-ph);color:#98a2b3;font-weight:400;text-decoration:none}[data-r]:not(.on) [data-f=old]:empty{display:none}</style><div style="${esc(d.body.getAttribute('style') || '')}">${d.body.innerHTML}</div>`;
  }
  const cellOf = f => { const r = f.closest('[data-r]'), b = B()[+f.closest('[data-b]').dataset.b]; return r ? b.rows[+r.dataset.r] : b; };
  function bind() {
    root.addEventListener('click', e => {
      if (e.target.closest('a')) e.preventDefault(); const b = e.target.closest('[data-b]'); if (!b) { sel = line = -1; mark(); return; }
      const r = e.target.closest('[data-r]'); sel = +b.dataset.b; line = r ? +r.dataset.r : -1; mark();
      const pc = e.target.closest('[data-pic]'), ci = e.target.closest('[data-ic]'); if (pc) avatar(pc); else if (e.target.closest('[data-logo]')) plogo(e.target); else if (ci) icons(ci); else if (B()[sel].t === 'image' && !B()[sel].src) image(e.target);
    });
    root.addEventListener('focusin', e => { const f = e.target.closest('[data-f]'); if (!f) return; const r = f.closest('[data-r]'); sel = +f.closest('[data-b]').dataset.b; line = r ? +r.dataset.r : -1; mark(); });
    root.addEventListener('input', e => { const f = e.target.closest('[data-f]'); if (!f) return; let v = f.innerText.replace(/\u00a0/g, ' '); if (v === '\n') { v = ''; f.textContent = ''; } cellOf(f)[f.dataset.f] = v.replace(/\n$/, ''); sync(); check(); });
    root.addEventListener('keydown', e => { const f = e.target.closest('[data-f]'); if (!f) return; if (e.key === 'Escape') { f.blur(); return; } e.stopPropagation(); if (e.key === 'Enter' && !['text'].includes(B()[+f.closest('[data-b]').dataset.b].t)) { e.preventDefault(); f.blur(); } });
    root.addEventListener('paste', e => { const f = e.target.closest('[data-f]'); if (!f) return; const t = (e.clipboardData || window.clipboardData).getData('text'); e.preventDefault(); document.execCommand('insertText', false, B()[+f.closest('[data-b]').dataset.b].t === 'text' ? t : t.replace(/\s+/g, ' ')); });
  }
  function mark() {
    if (!root) return; root.querySelectorAll('.on').forEach(x => x.classList.remove('on')); const bar = $id('mtB'), el = sel >= 0 && root.querySelector(`[data-b="${sel}"]`); if (!bar) return; if (!el || page()) { kit.put(bar, `<span class="mu">${page() ? 'Mẫu này là mã HTML nguyên trang.' : 'Bấm vào chữ, ảnh hay dòng giá trên thư để sửa.'}</span>`); return; }
    el.classList.add('on'); const r = line >= 0 && el.querySelector(`[data-r="${line}"]`); if (r) r.classList.add('on'); else line = -1; const b = B()[sel], t = b.t, al = b.align === 'center', row = line >= 0 && b.rows && b.rows[line], x = [];
    if (t === 'head') x.push(['avatar', 'image', 'Ảnh đại diện']); if (t === 'title') x.push(['logo', 'image', 'Logo sản phẩm']); if (t === 'button') x.push(['kind', b.kind === 'btn' ? 'type' : 'send', b.kind === 'btn' ? 'Đổi sang dòng chữ' : 'Đổi sang nút']); if (t === 'social') x.push(['chan', 'sliders-horizontal', 'Bật tắt kênh liên hệ']); if (t === 'image') x.push(['img', 'image', 'Đổi ảnh'], ['url', 'link', 'Ảnh mở tới']); if (t === 'button') x.push(['url', 'link', 'Mở tới']); if (t === 'html') x.push(['code', 'code', 'Sửa mã HTML']);
    if (['title', 'text', 'note', 'button'].includes(t)) x.push(['align', al ? 'align-left' : 'align-center', al ? 'Canh trái' : 'Canh giữa']);
    if (t === 'items') { x.push(['prod', 'store', 'Thêm sản phẩm'], ['row', 'plus', 'Thêm dòng']); if (row) x.push(['icon', 'image', 'Ảnh hoặc icon của dòng'], ['cut', 'x', 'Bỏ dòng này']); }
    kit.put(bar, x.map(([k, i, l]) => MK.act(k, i, l)).join('') + (x.length ? '<i></i>' : '') + MK.act('up', 'arrow-up', row ? 'Đưa dòng lên' : 'Đưa lên') + MK.act('down', 'arrow-down', row ? 'Đưa dòng xuống' : 'Đưa xuống') + MK.act('dup', 'copy', 'Nhân bản khối') + MK.act('kill', 'trash-2', 'Xóa khối', 'bad'));
  }
  const load = u => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = u; });
  async function logo(p, w, h) {
    const t = document.createElement('div'); t.innerHTML = p.icon ? ic(p.icon, 24) : pfLogo(pfOf(p), 24); const v = t.querySelector('svg'), im = t.querySelector('img'), c = document.createElement('canvas'), g = c.getContext('2d'); c.width = w; c.height = h; g.fillStyle = w === h ? '#fff' : '#f3f5f8'; g.fillRect(0, 0, w, h); if (!v && !im) return '';
    const z = Math.round(h * (w === h ? .84 : .46)); let src; if (im) src = await load(im.src); else { const col = p.icon ? (p.accent || HUE[0][0]) : (v.style.color || '#475467'); v.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); v.setAttribute('width', z); v.setAttribute('height', z); src = await load('data:image/svg+xml,' + encodeURIComponent(v.outerHTML.replace(/currentColor/g, col).replace(/var\([^)]*\)/g, col))); }
    const k = Math.min(z / src.width, z / src.height), a = src.width * k, b = src.height * k; g.drawImage(src, (w - a) / 2, (h - b) / 2, a, b); return (await API.post('/api/admin/upload', { data: c.toDataURL('image/png') })).url;
  }
  const choose = async (at, use) => { if (!prods) { const r = await CP.act(() => A('GET', '/templates/products')); if (!r) return; prods = r.items; } if (!prods.length) { CP.toast('Chưa có sản phẩm nào đang bán', true); return; } CP.comboPop(at, { id: 'pd', items: prods.map(p => [p.id, p.name, p.price]) }, '', v => use(prods.find(x => x.id === +v))); };
  const image = at => { const i = sel; CP.menuPop(at, [{ a: 'up', t: 'Tải ảnh lên', i: 'upload' }, { a: 'pd', t: 'Ảnh của sản phẩm', i: 'store' }], a => { if (a === 'up') upload(u => { B()[i].src = u; }); else setTimeout(() => choose(at.isConnected ? at : $id('mtB'), async p => { const u = p.image || await CP.act(() => logo(p, 880, 420)); if (!u) return; const b = B()[i]; b.src = u; if (!b.url) b.url = SITE() + '/#shop/' + p.id; paint(); }), 160); }); };
  function upload(use) {
    const f = document.createElement('input'); f.type = 'file'; f.accept = 'image/png,image/jpeg,image/webp'; f.onchange = async () => {
      const x = f.files[0]; if (!x) return; try {
        const im = await createImageBitmap(x), k = Math.min(1, 880 / im.width), c = document.createElement('canvas'); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); const g = c.getContext('2d'), png = x.type === 'image/png' && x.size < 400000; if (!png) { g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); } g.drawImage(im, 0, 0, c.width, c.height);
        let u = png ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', .85); if (u.length > 1900000) u = c.toDataURL('image/jpeg', .7); const r = await API.post('/api/admin/upload', { data: u }); use(r.url); paint();
      } catch (e) { CP.toast(e.message && e.status ? e.message : 'Không đọc được ảnh này', true); }
    }; f.click();
  }
  const plogo = at => { const i = sel; CP.menuPop(at, [{ a: 'pd', t: 'Logo của sản phẩm', i: 'store' }, { a: 'up', t: 'Tải ảnh lên', i: 'upload' }, { a: 'none', t: 'Không dùng logo', i: 'ban', on: !B()[i].logo }], a => { if (a === 'up') upload(u => { B()[i].logo = u; }); else if (a === 'none') { B()[i].logo = ''; paint(); } else setTimeout(() => choose(at.isConnected ? at : $id('mtB'), async p => { const u = p.image || await CP.act(() => logo(p, 144, 144)); if (u) { B()[i].logo = u; paint(); } }), 160); }); };
  const avatar = at => { const i = sel; CP.menuPop(at, [{ a: 'up', t: 'Tải ảnh lên', i: 'upload' }, { a: 'logo', t: 'Dùng logo shop', i: 'store', on: !B()[i].avatar }, { a: 'none', t: 'Không dùng ảnh', i: 'ban', on: B()[i].avatar === 'none' }], a => { if (a === 'up') upload(u => { B()[i].avatar = u; }); else { B()[i].avatar = a === 'logo' ? '' : 'none'; paint(); } }); };
  const icons = at => { const i = sel, j = line, x = B()[i].rows[j], el = CP.pop(at, `<div class="mk-ics"><button type="button" class="mk-iw" data-up>${ic('upload', 16)}<span>Tải ảnh lên</span></button>${x.pid ? `<button type="button" class="mk-iw" data-pd>${ic('store', 16)}<span>Ảnh sản phẩm</span></button>` : ''}<button type="button" class="${x.icon ? '' : 'on'}" data-n="" aria-label="Không dùng icon">${ic('ban', 18)}</button>${(MK.icons || []).map(n => `<button type="button" class="${x.icon === n ? 'on' : ''}" data-n="${n}" aria-label="Icon ${n}"><img src="/static/img/mail/i-${n}.png" width="18" height="18" alt=""></button>`).join('')}</div>`, 'cp-menu-pop'); if (el) el.addEventListener('click', async e => { const b = e.target.closest('button'), y = B()[i].rows[j]; if (!b) return; CP.closePop(); if ('up' in b.dataset) { upload(u => { B()[i].rows[j].pic = u; }); return; } if ('pd' in b.dataset) { await shot(y); paint(); return; } y.icon = b.dataset.n; y.pic = y.icon ? '' : 'none'; paint(); }); };
  function chan(at) {
    const i = sel, C = MK.contacts || []; if (!C.length) { CP.toast('Chưa có kênh liên hệ nào, thêm ở Cấu hình', true); return; }
    const on = c => !B()[i].off.includes(c.href), el = CP.pop(at, `<div class="mk-chn">${C.map((c, n) => `<label><img src="/static/img/mail/s-${esc(c.kind)}.png" width="22" height="22" alt=""><span data-noi18n>${esc(c.label)}</span><input type="checkbox" class="cb" data-n="${n}" ${on(c) ? 'checked' : ''}></label>`).join('')}</div>`, 'cp-menu-pop');
    if (el) el.addEventListener('change', e => { const c = C[+e.target.dataset.n], b = B()[i]; b.off = e.target.checked ? b.off.filter(h => h !== c.href) : [...b.off, c.href]; paint(); });
  }
  function link(b) {
    const m = MK.modal(b.t === 'image' ? 'Ảnh mở tới' : 'Mở tới', `<div class="ed-f"><label for="mtU">Liên kết</label><input class="ed-in" id="mtU" value="${esc(b.url || '')}" placeholder="https://" autocomplete="off" spellcheck="false"></div><p class="mk-h">Để trống thì tự mở đúng sản phẩm trong bảng giá, không có sản phẩm thì mở cửa hàng.</p>`, MK.foot('mtOk', 'check', 'Xong'));
    const i = B().indexOf(b); m.q('#mtOk').onclick = () => { const v = m.q('#mtU').value.trim(); if (v && !/^(https?:\/\/|tel:|mailto:)/i.test(v)) { CP.toast('Liên kết phải bắt đầu bằng https://', true); return; } B()[i].url = v; m.close(true); paint(); };
  }
  function code(b) {
    const m = MK.modal('Mã HTML', `<div class="ed-f"><label for="mtH">Dán mã HTML của bạn</label><textarea class="ed-in mk-code" id="mtH" spellcheck="false">${esc(b ? b.code : '')}</textarea></div><p class="mk-h">Dán cả trang HTML thì thư dùng nguyên trang đó. Dán một đoạn thì đoạn đó thành một khối trong thư. Dòng hủy nhận thư luôn tự có.</p>`, MK.foot('mtOk', 'check', 'Dùng mã này'));
    m.q('#mtOk').onclick = () => { const v = m.q('#mtH').value.trim(); if (!v) { CP.toast('Chưa có mã HTML', true); return; } if (/<(html|body)\b/i.test(v)) { E.data.blocks = [{ t: 'html', code: v }]; sel = -1; } else if (b) b.code = v; else { if (page()) E.data.blocks = [NEW.head[2]()]; put({ t: 'html', code: v }); } m.close(true); paint(); };
  }
  function put(b) { const l = B(); if (l.length >= 30) { CP.toast('Tối đa 30 khối', true); return; } let at = sel >= 0 ? sel + 1 : l.findIndex(x => x.t === 'button'); if (at < 0) at = l.length; if (b.t === 'head') at = 0; l.splice(at, 0, b); sel = at; line = -1; }
  async function shot(y) { const p = (prods || []).find(q => q.id === y.pid); y.icon = ''; y.pic = p && !p.image ? await CP.act(() => logo(p, 108, 108)) || '' : ''; }
  async function product(at) {
    const i = sel; choose(at, async p => { if (B()[i].rows.some(x => x.pid === p.id)) { CP.toast('Sản phẩm này đã có trong bảng giá', true); return; } if (full(B()[i])) return; const y = { pid: p.id, icon: '', pic: '', name: p.name, price: p.price, old: p.old }; await shot(y); B()[i].rows.push(y); line = B()[i].rows.length - 1; paint(); });
  }
  const full = b => { if (b.rows.length < 12) return false; CP.toast('Tối đa 12 dòng', true); return true; }, move = (l, i, d) => { const j = i + d; if (j < 0 || j >= l.length) return i; [l[i], l[j]] = [l[j], l[i]]; return j; };
  function tool(a, k) {
    const b = B()[sel], x = b && line >= 0 && b.rows ? b.rows[line] : null; if (!b) return;
    if (a === 'chan') return chan(k); if (a === 'avatar') return avatar(k); if (a === 'logo') return plogo(k); if (a === 'img') return image(k); if (a === 'url') return link(b); if (a === 'code') return code(b); if (a === 'prod') return product(k); if (a === 'icon') return icons(k);
    if (a === 'kind') b.kind = b.kind === 'btn' ? 'link' : 'btn'; else if (a === 'align') b.align = b.align === 'center' ? 'left' : 'center'; else if (a === 'row') { if (full(b)) return; const at = line >= 0 ? line + 1 : b.rows.length; b.rows.splice(at, 0, { pid: 0, icon: (b.rows[at - 1] || {}).icon || '', name: 'Nội dung mới', price: 'Giá', old: '' }); line = at; }
    else if (a === 'cut') { b.rows.splice(line, 1); line = -1; } else if (a === 'up' || a === 'down') { const d = a === 'up' ? -1 : 1; if (x) line = move(b.rows, line, d); else sel = move(B(), sel, d); }
    else if (a === 'dup') put(copy(b)); else if (a === 'kill') { B().splice(sel, 1); sel = line = -1; } paint();
  }

  const side = () => {
    $id('mtF').innerHTML = `<div class="mk-fs"><div class="ed-f"><label for="mt_name">Tên mẫu</label><input class="ed-in" id="mt_name" data-f="name" maxlength="80" value="${esc(E.name)}" placeholder="Canva Pro 7 ngày" autocomplete="off"></div><div class="ed-f"><label for="mt_subject">Tiêu đề thư</label><input class="ed-in" id="mt_subject" data-f="subject" maxlength="200" value="${esc(E.subject)}" placeholder="Canva Pro 7 ngày chỉ 5.000đ" autocomplete="off"></div>
      <div class="ed-f"><label>Thêm vào thư</label><div class="mk-add">${Object.entries(NEW).map(([k, v]) => `<button type="button" data-add="${k}">${ic(v[0], 16)}<span>${v[1]}</span></button>`).join('')}</div></div>
      <div class="ed-f"><label>Màu nhấn</label><div class="mk-hue" role="group">${HUE.map(([c, n]) => `<button type="button" data-hue="${c}" class="${E.data.color === c ? 'on' : ''}" style="--c:${c}" aria-label="Màu ${n}" data-tip="${n}">${ic('check', 14)}</button>`).join('')}</div></div>
      <ul class="mk-wl" id="mtW"></ul></div>
      <footer class="mk-ft">${MK.btn('test', 'send', 'Gửi thử')}<span class="cp-fill"></span>${MK.btn('save', 'check', 'Lưu mẫu', 'btn-primary').replace('data-k', 'id="mtS" data-k')}</footer>`; sync();
  };
  const all = () => { side(); mark(); paint(); };
  const swap = t => { const go = () => editor(t); if (dirty()) CP.askDrop(go); else go(); }, out = () => { if (dirty()) CP.askDrop(table); else table(); };
  const save = async () => { const r = await CP.act(() => A(id ? 'PUT' : 'POST', '/templates' + (id ? '/' + id : ''), E), 'Đã lưu mẫu'); if (!r) return; const i = L.findIndex(x => x.id === r.item.id); if (i < 0) L.push({ sent: 0, replied: 0, used_at: 0, ...r.item }); else L[i] = { ...L[i], ...r.item }; MK.setTemplates(L); const s = sel, l = line; open(r.item); sel = s; line = l; if (MK.on('mau')) all(); };

  MK.V.mau = {
    dirty, tools: () => ed ? '' : MK.btn('new', 'plus', 'Mẫu mới', 'btn-primary'),
    async show() {
      const m = $id('mkMain'), w = MK.pick; MK.pick = 0; ed = false; root = null; E = null; m.classList.remove('ed'); if (L) table(); else m.innerHTML = CP.skel(6); try { L = await MK.templates(true); } catch (e) { CP.fail(e); return; } if (!MK.on('mau') || ed) return;
      const t = w && L.find(x => x.id === w); if (t) editor(t); else table();
    },
    key(e) { if (e.key === 'Enter' && e.target.matches('tr[data-i]')) editor(L.find(t => t.id === +e.target.dataset.i)); },
    input(e) { const t = e.target; if (t.dataset.f) { E[t.dataset.f] = t.value; sync(); if (t.dataset.f === 'subject') check(); } },
    async click(e) {
      const i = e.target.closest('[data-i]'), k = e.target.closest('[data-k]'), ad = e.target.closest('[data-add]'), h = e.target.closest('[data-hue]'); if (i) { const t = L.find(x => x.id === +i.dataset.i); if (k && k.dataset.k === 'more') MK.more(k, a => rowAct(a, t)); else rowAct(k ? k.dataset.k : 'ed', t); return; }
      if (h) { E.data.color = h.dataset.hue; $id('mtF').querySelectorAll('[data-hue]').forEach(b => b.classList.toggle('on', b === h)); paint(); return; }
      if (ad) { const t = ad.dataset.add; if (t === 'html') { code(page() ? B()[0] : null); return; } if (page()) { CP.askDrop(() => { E.data.blocks = [NEW.head[2]()]; put(NEW[t][2]()); paint(); }); return; } if (t === 'head' && B().some(b => b.t === 'head')) { sel = B().findIndex(b => b.t === 'head'); mark(); return; } put(NEW[t][2]()); paint().then(() => { if (t === 'image') image($id('mtB').querySelector('[data-k=img]') || $id('mtB')); }); return; }
      if (!k) return; const a = k.dataset.k; if (k.closest('#mtB')) { tool(a, k); return; }
      if (a === 'back') out(); else if (a === 'new') swap(null); else if (a === 'save') MK.busy(k, save).then(sync); else if (a === 'test') test();
    },
  };

  function rowAct(a, t) {
    if (a === 'go') { MK.useT(t.id); MK.go('send'); } else if (a === 'ed') editor(t); else if (a === 'copy') editor(null, copy({ name: t.name, subject: t.subject, data: t.data }));
    else if (a === 'rm') confirmBox({ title: 'Xóa mẫu này?', body: t.name, ok: 'Xóa', danger: true, onOk: async () => { if (!await CP.act(() => A('DELETE', '/templates/' + t.id), 'Đã xóa')) return; L = L.filter(x => x.id !== t.id); MK.setTemplates(L); if (MK.on('mau') && !ed) table(); } });
  }
  function test() {
    let last = ''; try { last = localStorage.getItem('mk_test') || ''; } catch (e) { }
    const m = MK.modal('Gửi thử', `<div class="ed-f"><label for="tsE">Gửi tới</label><input class="ed-in" id="tsE" value="${esc(last)}" autocomplete="off" placeholder="email của bạn"></div><p class="mk-h">Gửi đúng nội dung đang soạn, chưa cần lưu. Tính vào hạn mức hôm nay.</p>`, MK.foot('tsOk', 'send', 'Gửi thử')), b = m.q('#tsOk');
    b.onclick = () => MK.busy(b, async () => { const to = m.q('#tsE').value.trim(); if (await CP.act(() => A('POST', '/templates/test', { ...E, to }), 'Đã gửi thử, mở hộp thư để xem')) { try { localStorage.setItem('mk_test', to); } catch (e) { } m.close(true); } });
    m.q('#tsE').onkeydown = e => { if (e.key === 'Enter') b.click(); };
  }
})();
