'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK, A = MK.A, $id = i => document.getElementById(i);
  let L = null, ed = false, id = 0, E = null, was = '', q0 = '', R = null, H = null, last = 'body';
  const price = s => { const k = s.toUpperCase(), p = (MK.prices || []).find(x => x.sku.toUpperCase() === k); return p || (MK.alias || {})[k] || null; };
  const val = () => ({ name: $id('mt_name').value.trim(), subject: H.val(), data: { style: 'letter', group: E.data.group, html: R.html(), files: R.files } }), dirty = () => !!(ed && R && JSON.stringify(val()) !== was);
  const ORD = ['Có hình', 'Thân mật', 'Sinh viên', 'Ngắn gọn', 'Có ích trước', 'Khách cũ', 'Của bạn', 'Mẫu cũ'], G = () => [...new Set(L.map(t => t.group))].sort((a, b) => (ORD.indexOf(a) + 1 || 6.5) - (ORD.indexOf(b) + 1 || 6.5)); let cur = 0, gr = '';
  const ICN = { 'Có hình': ['image', 'bl'], 'Thân mật': ['message-circle', 'ok'], 'Sinh viên': ['graduation-cap', 'vi'], 'Ngắn gọn': ['zap', 'wa'], 'Có ích trước': ['lightbulb', 'te'], 'Khách cũ': ['heart', 'pk'] };
  const pic = t => { const m = /\/static\/img\/mail\/p-[\w.-]+/.exec(t.data.html), k = ICN[t.group] || ['file-text', 'mu'], x = /capcut/i.test(t.data.html), y = /canva/i.test(t.data.html); return m || x !== y ? `<span class="mt-i0"><img src="${m ? m[0] : `/static/img/mail/p-${x ? 'capcut' : 'canva'}.png`}" alt="" loading="lazy"></span>` : `<span class="mt-i0 ${k[1]}">${ic(k[0], 19)}</span>`; };
  const row = t => `<button type="button" class="mt-r ${t.id === cur ? 'on' : ''}" data-i="${t.id}" aria-pressed="${t.id === cur}">${pic(t)}<span class="mt-x"><b data-noi18n>${esc(t.name)}</b><small data-noi18n>${esc(t.show)}</small></span>${t.sent ? `<i class="tnum" data-tip="Đã gửi">${num(t.sent)}</i>` : ''}</button>`;
  const hits = () => { const W = CP.words(q0); return L.filter(t => (!gr || t.group === gr) && (!W.length || CP.hit(CP.norm(t.name + ' ' + t.show), W))).sort((a, b) => (ORD.indexOf(a.group) + 1 || 6.5) - (ORD.indexOf(b.group) + 1 || 6.5) || a.id - b.id); };
  function table() {
    ed = false; R = null; const m = $id('mkMain'); m.classList.remove('ed'); $id('mkTools').innerHTML = MK.V.mau.tools(); if (!L.length) { m.innerHTML = CP.empty('Chưa có mẫu thư', '', MK.btn('new', 'plus', 'Mẫu mới')); return; }
    if (gr && !L.some(t => t.group === gr)) gr = ''; const l = hits(); if (!l.some(t => t.id === cur)) cur = (l[0] || L[0]).id;
    m.innerHTML = `<div class="mt-2"><nav class="mt-n1" aria-label="Các mẫu thư"><div class="bz-ch mt-g" role="tablist">${['', ...G()].map(g => `<button type="button" role="tab" aria-selected="${gr === g}" class="${gr === g ? 'on' : ''}" data-g="${esc(g)}">${g ? esc(g) : 'Tất cả'}</button>`).join('')}</div><div class="mt-l">${l.map(row).join('') || '<p class="tm-0">Không có mẫu nào khớp.</p>'}</div></nav><section class="mt-pv" id="mtV"></section></div>`; view();
    const o = m.querySelector('.mt-g .on'), g = o && o.parentNode; if (g) g.scrollLeft = o.offsetLeft - (g.clientWidth - o.offsetWidth) / 2;
  }
  function view() {
    const t = L.find(x => x.id === cur), v = $id('mtV'); if (!v || !t) return;
    v.innerHTML = `<header><h3 data-noi18n>${esc(t.show)}</h3><span class="cp-fill"></span>${MK.act('copy', 'copy', 'Nhân bản', 'bl')}${MK.act('rm', 'trash-2', 'Xóa', 'bad')}${MK.btn('ed', 'pen-line', 'Sửa')}${MK.btn('go', 'send', 'Dùng mẫu này', 'btn-primary')}</header><div class="mt-w"><article class="mt-m"><div class="mt-f">${gav('/static/logo.png', 36, MK.me || 'm')}<span><b data-noi18n>${esc(MK.me || '')}</b><small>tới người nhận</small></span>${t.sent || t.replied ? `<em class="tnum">${t.sent ? `<span>${ic('send', 14)}${num(t.sent)}</span>` : ''}${t.replied ? `<span class="vi">${ic('reply', 14)}${num(t.replied)}</span>` : ''}</em>` : ''}</div><div class="mk-lt"></div>${t.data.files.length ? `<div class="mt-a">${t.data.files.map(f => `<span class="rt-a" ${pv(f.src ? f : Object.assign(f, { src: '/api/admin/marketing/templates/files/' + f.id }))}>${ic('paperclip', 14)}<b data-noi18n>${esc(f.name)}</b></span>`).join('')}</div>` : ''}</article></div>`;
    MK.frame(v.querySelector('.mk-lt'), t.html);
  }
  const sync = () => { const b = $id('mtS'); if (b) b.disabled = !dirty() || R.busy(); };
  const check = CP.debounce(async () => { if (!ed || !R) return; try { const v = val(), r = await A('POST', '/templates/preview', { subject: v.subject, data: v.data }); if ($id('mtW')) kit.put($id('mtW'), r.warn.map(x => `<li class="wa">${ic('circle-alert', 15)}<span>${esc(x)}</span></li>`).join('')); } catch (e) { } }, 600);
  function editor(t, copy) {
    ed = true; id = t && !copy ? t.id : 0; E = { name: t ? t.name + (copy ? ' (bản sao)' : '') : '', subject: t ? t.subject : '', data: t ? t.data : { group: '', html: '<p>Chào {{ten}},</p><p><br></p><p>{{nguoi_gui}}</p>', files: [] } };
    const m = $id('mkMain'), o = { price, web: MK.web, change: () => { sync(); check(); } }; m.classList.add('ed'); m.scrollTop = 0; $id('mkTools').innerHTML = '';
    m.innerHTML = `<div class="mt-e"><header class="mt-h"><button type="button" class="sp-ib" data-k="back" aria-label="Về danh sách mẫu thư">${ic('arrow-left', 18)}</button><input class="mt-n" id="mt_name" maxlength="80" value="${esc(E.name)}" placeholder="Tên mẫu" aria-label="Tên mẫu" autocomplete="off"><span class="cp-fill"></span>${MK.btn('test', 'send', 'Gửi thử')}${MK.btn('save', 'check', 'Lưu mẫu', 'btn-primary').replace('data-k', 'id="mtS" data-k')}</header>
      <div class="mt-b"><section class="mt-p"><div class="mt-s"><label id="mtHl">Tiêu đề</label><div id="mtH" class="rt-1" contenteditable="true" role="textbox" aria-labelledby="mtHl" data-ph="Tiêu đề thư" spellcheck="false" data-noi18n></div></div><div id="mtR"></div></section>
      <aside class="mt-i"><h4>Chèn vào thư</h4><div class="mt-v">${[['ten', 'user-round', 'Tên người nhận'], ['nguoi_gui', 'pen-line', 'Tên người gửi'], ['web', 'globe', 'Địa chỉ web']].map(x => `<button type="button" data-v="${x[0]}">${ic(x[1], 15)}<span>${x[2]}</span></button>`).join('')}</div>${(MK.prices || []).length ? `<h4>Giá đang bán</h4><div class="mt-v">${MK.prices.map(p => `<button type="button" data-v="gia:${esc(p.sku)}">${ic('tag', 15)}<span data-noi18n>${esc(p.name)}</span><small class="tnum">${p.price || 'chưa có'}</small></button>`).join('')}</div>` : ''}<ul class="mk-wl" id="mtW"></ul></aside></div></div>`;
    H = RTline($id('mtH'), E.subject, o); R = RT($id('mtR'), { ...o, html: E.data.html, files: E.data.files, ph: 'Viết như đang trò chuyện với bạn bè', upload: async f => (await A('POST', '/templates/files', { name: f.name, data: await MK.b64(f) })).file });
    was = JSON.stringify(val()); sync(); check(); $id('mtH').addEventListener('focus', () => { last = 'head'; }); R.el.addEventListener('focus', () => { last = 'body'; }); last = 'body';
  }
  const out = () => { if (dirty()) CP.askDrop(table); else table(); };
  const save = async () => { const v = val(), r = await CP.act(() => A(id ? 'PUT' : 'POST', '/templates' + (id ? '/' + id : ''), v), 'Đã lưu mẫu'); if (!r) return; const i = L.findIndex(x => x.id === r.item.id); if (i < 0) L.push({ sent: 0, replied: 0, used_at: 0, ...r.item }); else L[i] = { ...L[i], ...r.item }; MK.setTemplates(L); id = cur = r.item.id; if (R) was = JSON.stringify(v); if (!$id('mt_name').value) $id('mt_name').value = r.item.name; };
  MK.V.mau = {
    dirty, tools: () => ed ? '' : `<input class="inp-mini" id="mtQ" type="text" placeholder="Tìm mẫu" aria-label="Tìm mẫu thư" autocomplete="off" value="${esc(q0)}">` + MK.btn('new', 'plus', 'Mẫu mới', 'btn-primary'),
    async show() { const m = $id('mkMain'), w = MK.pick; MK.pick = 0; ed = false; R = null; m.classList.remove('ed'); if (L && !w) table(); else m.innerHTML = CP.skel(6); try { L = await MK.templates(true); } catch (e) { CP.fail(e); return; } if (!MK.on('mau') || ed) return; const t = w && L.find(x => x.id === w); if (t) { cur = t.id; editor(t); } else table(); },
    key() { },
    input(e) { if (e.target.id === 'mt_name') sync(); else if (e.target.id === 'mtQ') { q0 = e.target.value; const p = e.target.selectionStart; table(); const n = $id('mtQ'); n.focus(); n.setSelectionRange(p, p); } },
    click(e) {
      const q = s => e.target.closest(s), i = q('[data-i]'), k = q('[data-k]'), v = q('.mt-i [data-v]'), g = q('.mt-g [data-g]'); if (g) { gr = g.dataset.g; table(); return; }
      if (v) { (last === 'head' ? H : R).insert(v.dataset.v); sync(); return; }
      if (i) { cur = +i.dataset.i; if (innerWidth <= 767) { editor(L.find(x => x.id === cur)); return; } $id('mkMain').querySelectorAll('.mt-r').forEach(b => { const on = +b.dataset.i === cur; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); view(); return; } if (!k || k.closest('.rt')) return;
      if (k.closest('.mt-pv')) { act(k.dataset.k, L.find(x => x.id === cur)); return; }
      const a = k.dataset.k; if (a === 'back') out(); else if (a === 'new') editor(null); else if (a === 'save') MK.busy(k, save).then(sync); else if (a === 'test') test();
    },
  };
  function act(a, t) {
    if (a === 'go') { MK.useT(t.id); MK.go('send'); } else if (a === 'ed') editor(t); else if (a === 'copy') editor(t, true);
    else if (a === 'rm') confirmBox({ title: 'Xóa mẫu này?', body: t.name, ok: 'Xóa', danger: true, onOk: async () => { if (!await CP.act(() => A('DELETE', '/templates/' + t.id), 'Đã xóa')) return; L = L.filter(x => x.id !== t.id); MK.setTemplates(L); if (MK.on('mau') && !ed) table(); } });
  }
  function test() {
    let to = ''; try { to = localStorage.getItem('mk_test') || ''; } catch (e) { }
    const m = MK.modal('Gửi thử', `<div class="ed-f"><label for="tsE">Gửi tới</label><input class="ed-in" id="tsE" value="${esc(to)}" autocomplete="off" placeholder="email của bạn"></div>`, MK.foot('tsOk', 'send', 'Gửi thử')), b = m.q('#tsOk');
    b.onclick = () => MK.busy(b, async () => { const x = m.q('#tsE').value.trim(); if (await CP.act(() => A('POST', '/templates/test', { ...val(), to: x }), 'Đã gửi thử, mở hộp thư để xem')) { try { localStorage.setItem('mk_test', x); } catch (e) { } m.close(true); } }); m.q('#tsE').onkeydown = e => { if (e.key === 'Enter') b.click(); };
  }
})();
