'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, ADD = [['text', 'book-open', 'Bài viết'], ['image', 'image', 'Ảnh', 'image/png,image/jpeg,image/webp,image/gif'], ['video', 'circle-play', 'Video', 'video/mp4,video/webm,video/quicktime'], ['file', 'paperclip', 'Tệp', '.pdf,.docx,.xlsx,.pptx,.txt,.csv,.zip'], ['link', 'link', 'Liên kết']];
  CP.edGuide = (host, pid) => {
    let L = [], MB = 100, up = [];
    const row = g => `<div class="gv-er" data-k="${g.id}"><button type="button" class="ed-grip" data-gg aria-label="Kéo để đổi thứ tự">${ic('grip-vertical', 15)}</button><button type="button" class="gv-en" data-ge>${ic(GD_IC[g.kind][0], 17)}<span class="ellip">${esc(g.title)}</span></button><small>${g.buyers ? 'Người đã mua' : ''}</small><button type="button" class="cp-act" data-gm aria-label="Thao tác với ${esc(g.title)}" aria-haspopup="menu">${ic('ellipsis', 16)}</button></div>`;
    const draw = () => { host.innerHTML = `<div class="gv-eh"><span>Hướng dẫn</span><span class="gv-add">${ADD.map(a => `<button type="button" class="cp-act" data-ga="${a[0]}" aria-label="Thêm ${a[2].toLowerCase()}" data-tip="Thêm ${a[2].toLowerCase()}">${ic(a[1], 17)}</button>`).join('')}</span></div>${L.length || up.length ? `<div class="gv-el">${L.map(row).join('')}${up.map(u => `<div class="gv-er up"><span></span><span class="gv-en">${ic('upload', 17)}<span class="ellip">${esc(u.n)}</span></span><small class="tnum">${u.p}</small><span></span></div>`).join('')}</div>` : '<p class="gv-e0">Thêm video, ảnh, tệp hoặc bài viết. Khách thấy ngay trong sản phẩm và đơn đã mua.</p>'}`; };
    const load = async () => { try { const d = await CP.api('GET', '/api/admin/products/' + pid + '/guides'); L = d.guides; MB = d.max_mb; draw(); } catch (e) { CP.fail(e); } };
    const sent = () => window.gdDrop && gdDrop(pid);
    const send = f => new Promise(res => {
      if (f.size > MB * 1048576) { CP.toast(`Tệp tối đa ${MB} MB. Video dài thì dán liên kết YouTube.`, true); return res(); }
      const u = { n: f.name, p: 'Đang tải' }, x = new XMLHttpRequest(); up.push(u); draw(); x.open('POST', '/api/admin/products/' + pid + '/guides/file'); x.setRequestHeader('content-type', 'application/octet-stream'); x.setRequestHeader('x-filename', encodeURIComponent(f.name));
      x.upload.onprogress = e => { const n = host.querySelector('.gv-er.up small'); u.p = gdSize(e.loaded) + ' / ' + gdSize(e.total); if (n) n.textContent = u.p; };
      x.onloadend = () => { up = up.filter(y => y !== u); let d = {}; try { d = JSON.parse(x.responseText); } catch (e) { } if (d.ok) { L.push(d.guide); sent(); } else CP.toast(d.error || 'Không tải lên được', true); draw(); res(); }; x.send(f);
    });
    const files = async fs => { for (const f of fs) await send(f); };
    const edit = (g, kind) => {
      const isL = kind === 'link' || (g && g.url), m = CP.modal('gv-ed', CP.mhdr(g ? 'Sửa hướng dẫn' : isL ? 'Thêm liên kết' : 'Viết hướng dẫn') + `<div class="cp-mb2"><div class="ed-f"><label for="gdT">Tiêu đề</label><input id="gdT" class="ed-in" maxlength="120" value="${esc(g ? g.title : '')}" placeholder="${isL ? 'Ví dụ: Video cách đăng nhập' : 'Ví dụ: Cách đăng nhập'}" autocomplete="off"></div>${isL ? `<div class="ed-f"><label for="gdU">Liên kết</label><input id="gdU" class="ed-in" value="${esc(g ? g.url : '')}" placeholder="https://" inputmode="url" autocomplete="off"></div>` : ''}<div class="ed-f"><label for="gdB">${isL || (g && g.kind !== 'text') ? 'Ghi chú' : 'Nội dung'}</label><textarea id="gdB" class="ed-in" rows="${g && g.kind === 'text' || !isL && !g ? 11 : 4}" placeholder="${isL ? 'Không bắt buộc' : 'Mỗi dòng bắt đầu bằng 1. 2. 3. sẽ thành các bước'}">${esc(g ? g.body : '')}</textarea></div><button type="button" class="ed-onp ${g && g.buyers ? 'on' : ''}" id="gdL" role="switch" aria-checked="${!!(g && g.buyers)}"><span class="switch ${g && g.buyers ? 'on' : ''}" aria-hidden="true"></span><span>Chỉ người đã mua xem được</span></button></div><div class="cp-mf"><span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="gdS">${ic('check', 16)}<span>Lưu</span></button></div>`);
      let lk = g ? !!g.buyers : false; const v = i => { const e = m.q('#' + i); return e ? e.value.trim() : ''; }; m.q('#gdL').onclick = () => { lk = !lk; const b = m.q('#gdL'); b.setAttribute('aria-checked', lk); b.querySelector('.switch').classList.toggle('on', lk); };
      m.q('#gdS').onclick = async () => { const b = { title: v('gdT'), body: v('gdB'), url: v('gdU'), buyers: lk }, r = await CP.act(() => g ? CP.api('PUT', '/api/admin/guides/' + g.id, b) : CP.api('POST', '/api/admin/products/' + pid + '/guides', b), 'Đã lưu'); if (!r) return; if (g) L = L.map(x => x.id === g.id ? r.guide : x); else L.push(r.guide); sent(); draw(); m.close(true); };
    };
    const one = e => L.find(g => g.id === +e.closest('[data-k]').dataset.k);
    host.addEventListener('click', async e => {
      const a = e.target.closest('[data-ga]'); if (a) { const t = ADD.find(x => x[0] === a.dataset.ga); if (!t[3]) { edit(null, t[0]); return; } const i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.accept = t[3]; i.onchange = () => files([...i.files]); i.click(); return; }
      if (e.target.closest('[data-ge]')) { gdShow(one(e.target)); return; }
      const b = e.target.closest('[data-gm]'); if (!b) return; const g = one(b);
      CP.menuPop(b, [{ a: 'see', i: 'eye', t: 'Xem như khách' }, { a: 'edit', i: 'pencil', t: 'Sửa' }, { a: 'lock', i: g.buyers ? 'lock-open' : 'lock', t: g.buyers ? 'Cho mọi người xem' : 'Chỉ người đã mua' }, '-', { a: 'del', i: 'trash-2', t: 'Xóa', danger: true }], async x => {
        if (x === 'see') gdShow(g); else if (x === 'edit') edit(g);
        else if (x === 'lock') { const r = await CP.act(() => CP.api('PUT', '/api/admin/guides/' + g.id, { buyers: !g.buyers }), 'Đã lưu'); if (r) { L = L.map(y => y.id === g.id ? r.guide : y); sent(); draw(); } }
        else confirmBox({ title: 'Xóa hướng dẫn?', body: g.title, ok: 'Xóa', danger: true, onOk: async () => { if (await CP.act(() => CP.api('DELETE', '/api/admin/guides/' + g.id), 'Đã xóa')) { L = L.filter(y => y.id !== g.id); sent(); draw(); } } });
      });
    });
    host.addEventListener('pointerdown', e => { const h = e.target.closest('[data-gg]'); if (!h || e.button || L.length < 2 || up.length) return; e.preventDefault(); e.stopPropagation(); MOTION.drag(h.closest('.gv-er'), e, async (i, j) => { if (i === j) return; L.splice(j, 0, L.splice(i, 1)[0]); draw(); await CP.act(() => CP.api('PUT', '/api/admin/products/' + pid + '/guides/order', { ids: L.map(g => g.id) })); sent(); }); });
    ['dragover', 'dragleave', 'drop'].forEach(t => host.addEventListener(t, e => { if (![...(e.dataTransfer || {}).types || []].includes('Files')) return; e.preventDefault(); e.stopPropagation(); host.classList.toggle('over', t === 'dragover'); if (t === 'drop') files([...e.dataTransfer.files]); }));
    draw(); load();
  };
})();
