'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;
  const IC = { welcome: ['user-plus', 't-violet'], order: ['shopping-cart', 't-green'], order_fail: ['circle-alert', 't-amber'], topup: ['wallet', 't-green'], restock: ['package', 't-blue'], w_reply: ['headset', 't-blue'], w_done: ['circle-check', 't-green'], w_replace: ['refresh-cw', 't-violet'], w_refund: ['banknote', 't-green'], w_reject: ['shield', 't-grey'], bulk: ['send', 't-amber'] };
  const WHEN = { welcome: 'Khách tạo tài khoản hoặc đăng nhập Google lần đầu', order: 'Đơn giao xong', order_fail: 'Hết hàng, đã hoàn tiền vào ví', topup: 'Tiền vào ví', restock: 'Khách bấm Báo khi có hàng', w_reply: 'Bạn phản hồi yêu cầu hỗ trợ', w_done: 'Đóng yêu cầu, đã xử lý', w_replace: 'Đổi tài khoản mới', w_refund: 'Hoàn toàn bộ hoặc một phần', w_reject: 'Từ chối bảo hành', bulk: 'Bạn gửi từ mục Kênh gửi' };
  const VAR = { ten: 'Tên khách', shop: 'Tên cửa hàng', taikhoan: 'Tài khoản', ma: 'Mã đơn', sanpham: 'Sản phẩm', soluong: 'Số lượng', tien: 'Số tiền', thuong: 'Tiền thưởng', sodu: 'Số dư ví', madoi: 'Đơn mới', ghichu: 'Phản hồi của bạn' };
  const EV = { order: ['order', 'order_fail'], warranty: ['w_reply', 'w_done', 'w_replace', 'w_refund', 'w_reject'], topup: ['topup'], welcome: ['welcome'], restock: ['restock'] };
  const load = () => CP.api('GET', '/api/admin/mail/tpl'); CP.mailEv = EV;

  CP.mailPanel = async host => {
    let D; host.innerHTML = CP.skel(6); try { D = await load(); } catch (e) { CP.fail(e); return; }
    const siteTx = () => D.site.ok ? (D.site.url ? 'Đang dùng địa chỉ bạn nhập' : 'Tự nhận từ địa chỉ bạn đang mở: ' + esc(D.site.now)) : 'Chưa có địa chỉ thật, khách bấm nút sẽ không mở được';
    const paint = () => {
      host.innerHTML = `<section><div class="ed-rh"><h3>Mẫu thư gửi khách</h3><span class="ed-cnt">${D.items.length}</span><span class="cp-fill"></span>${D.ready ? '' : CP.tag('Chưa bật Gmail ở Kênh gửi', 'warn')}</div><div class="ml-g">${D.items.map(x => `<button type="button" class="ml-c ${x.on ? '' : 'off'}" data-ml="${x.kind}"><span class="ci ${IC[x.kind][1]}">${ic(IC[x.kind][0], 16)}</span><span class="ed-tx"><span class="t">${esc(x.name)}${x.edited ? ' ' + CP.tag('Đã sửa', 'ok') : ''}${x.on ? '' : ' ' + CP.tag('Đang tắt')}</span><span class="t2">${WHEN[x.kind]}</span></span>${ic('chevron-right', 16)}</button>`).join('')}</div></section>
<section class="rl-2"><div><h3>Phần chung của mọi thư</h3><div class="ml-f"><div class="ed-f"><label for="mcW">Địa chỉ web khi bấm nút trong thư</label><input class="ed-in" id="mcW" inputmode="url" placeholder="${esc(D.site.ok ? D.site.now : 'https://tencuahang.vn')}" value="${esc(D.site.url)}" autocomplete="off"><span class="ed-hint ${D.site.ok ? '' : 'cp-neg'}" id="mcWh">${siteTx()}</span></div><div class="ed-f"><label for="mcH">Lời chào</label><input class="ed-in" id="mcH" data-c="hello" maxlength="80" value="${esc(D.common.hello)}"></div><div class="ed-f"><label for="mcA">Dòng cuối thư</label><input class="ed-in" placeholder="Không bắt buộc" id="mcA" data-c="about" maxlength="200" value="${esc(D.common.about)}"></div></div></div>
<div><h3>Hiển thị</h3><div class="opt-row line" data-t="contact"><span class="ol">Thêm Zalo, Telegram, Gọi${D.contacts ? '' : ', chưa nhập liên hệ'}</span>${CP.sw(D.common.contact, '', 'Hiện nút liên hệ')}</div><div class="opt-row line" data-t="sticker"><span class="ol">Hình con lười ở đầu thư</span>${CP.sw(D.common.sticker, '', 'Hiện hình con lười')}</div></div></section>`;
    };
    paint(); let tm = 0; const save = c => { clearTimeout(tm); tm = setTimeout(() => CP.act(() => CP.api('PUT', '/api/admin/mail/tpl', { common: c }), 'Đã lưu'), 500); };
    host.oninput = e => { const k = e.target.dataset.c; if (k) { D.common[k] = e.target.value; save(D.common); } };
    host.onchange = async e => { if (e.target.id !== 'mcW') return; const r = await CP.act(() => CP.api('PUT', '/api/admin/mail/tpl', { site: e.target.value }), 'Đã lưu'); if (r) { D.site = r.site; e.target.value = r.site.url; const h = $('#mcWh', host); h.innerHTML = siteTx(); h.classList.toggle('cp-neg', !r.site.ok); } };
    host.onclick = e => {
      const m = e.target.closest('[data-ml]'), t = e.target.closest('[data-t]');
      if (m) CP.mailTpl([m.dataset.ml], async () => { D = await load(); paint(); });
      else if (t) { const k = t.dataset.t; D.common[k] = !D.common[k]; const s = $('.switch', t); s.classList.toggle('on', D.common[k]); s.setAttribute('aria-checked', D.common[k]); save(D.common); }
    };
  };

  CP.mailTpl = async (kinds, done) => {
    const m = CP.page(document.querySelector('#adm-cfg > .card'), 'mle', `<div class="modal-hdr"><button type="button" class="cp-act ed-bk" data-x aria-label="Quay lại" data-tip="Quay lại">${ic('arrow-left', 18)}</button><div class="ttl"></div></div><div class="ed-b"><div class="ed-l">${CP.skel(6)}</div><div class="ed-r"></div></div><div class="cp-mf"></div>`);
    let D; try { D = await load(); } catch (e) { m.close(true); CP.fail(e); return; }
    let k = kinds[0], X, S, base, n = 0, wide = innerWidth > 900, last = 'body';
    const it = q => D.items.find(x => x.kind === q);
    m.dirty = () => JSON.stringify(S) !== base;
    const fld = (id, l, area) => `<div class="ed-f"><label for="ml_${id}">${l}</label>${area ? `<textarea class="ed-in" id="ml_${id}" data-k="${id}" rows="${area}">${esc(S[id])}</textarea>` : `<input class="ed-in" id="ml_${id}" data-k="${id}" value="${esc(S[id])}" autocomplete="off">`}</div>`;
    const prev = CP.debounce(async () => { const my = ++n; try { const r = await CP.api('POST', '/api/admin/mail/tpl/preview', { kind: k, tpl: S }); if (my !== n || !m.el.isConnected) return; $('#mlS', m.el).textContent = r.subject; const f = $('#mlI', m.el), y = f.contentWindow ? f.contentWindow.scrollY : 0; f.onload = () => { try { f.contentWindow.scrollTo(0, y); } catch (e) { } }; f.srcdoc = r.html; } catch (e) { } }, 220);
    const mark = () => { const d = m.dirty(); $('#mlSave', m.el).disabled = !d; $('#mlDef', m.el).disabled = JSON.stringify(S) === JSON.stringify(X.d); };
    function draw() {
      X = it(k); S = { ...X.t }; base = JSON.stringify(S);
      $('.modal-hdr .ttl', m.el).innerHTML = `<span class="ci ${IC[k][1]}">${ic(IC[k][0], 16)}</span><span class="ellip">${esc(X.name)}</span>`;
      $('.ed-l', m.el).innerHTML = `${kinds.length > 1 ? `<div class="ed-f"><label>Mẫu</label>${CP.combo({ id: 'mk', t: 'Chọn mẫu', i: 'layout-grid', plain: 1, items: kinds.map(q => [q, it(q).name]) }, k)}</div>` : ''}${fld('subject', 'Tiêu đề thư')}${fld('title', 'Tựa lớn trong thư')}${fld('body', 'Lời nhắn', 5)}<div class="ed-2">${fld('btn', 'Chữ trên nút')}<div class="ed-f"><label>Nút mở trang</label><div class="ml-go">${ic('external-link', 14)}${{ shop: 'Cửa hàng', history: 'Lịch sử', topup: 'Ví', support: 'Hỗ trợ' }[X.go]}</div></div></div>${fld('note', 'Dòng lưu ý', 2)}<div class="ed-f"><label>Chèn thông tin tự điền</label><div class="ml-v">${X.vars.map(v => `<button type="button" class="cp-chip" data-v="${v}">${VAR[v]}</button>`).join('')}</div></div>`;
      $('.ed-r', m.el).innerHTML = `<div class="ed-rh"><img class="ml-av" src="/static/icon-192.png" alt=""><span class="ml-s"><b>${esc(D.shop)}</b><span id="mlS"></span></span><span class="cp-fill"></span><button type="button" class="cp-act ${wide ? 'on' : ''}" data-w="1" aria-label="Xem trên máy tính" data-tip="Máy tính">${ic('monitor', 16)}</button><button type="button" class="cp-act ${wide ? '' : 'on'}" data-w="0" aria-label="Xem trên điện thoại" data-tip="Điện thoại">${ic('smartphone', 16)}</button></div><div class="ml-p ${wide ? '' : 'mob'}"><iframe id="mlI" aria-label="Xem trước thư" sandbox="allow-same-origin"></iframe></div>`;
      $('.cp-mf', m.el).innerHTML = `<button type="button" class="btn ed-add" id="mlDef">${ic('rotate-ccw', 16)}<span>Về mẫu gốc</span></button><button type="button" class="btn ed-add" id="mlTest">${ic('send', 16)}<span>Gửi thử</span></button><button type="button" class="btn ed-add ml-pv" id="mlPv">${ic(m.box.classList.contains('pv') ? 'pencil' : 'eye', 16)}<span>${m.box.classList.contains('pv') ? 'Soạn' : 'Xem trước'}</span></button><span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="mlSave" disabled>${ic('check', 16)}<span>Lưu</span></button>`;
      mark(); prev.now();
    }
    draw();
    m.el.addEventListener('input', e => { const f = e.target.dataset.k; if (!f) return; S[f] = e.target.value; mark(); prev(); });
    m.el.addEventListener('focusin', e => { if (e.target.dataset.k) last = e.target.dataset.k; });
    m.el.addEventListener('click', async e => {
      const t = e.target, v = t.closest('[data-v]'), w = t.closest('[data-w]'), cb = t.closest('[data-cb]');
      if (cb) { CP.comboPop(cb, { items: kinds.map(q => [q, it(q).name]) }, k, q => { const go = () => { k = q; draw(); }; if (m.dirty()) confirmBox({ title: 'Bỏ thay đổi?', body: 'Mẫu này có thay đổi chưa lưu.', ok: 'Bỏ thay đổi', danger: true, onOk: go }); else go(); }); return; }
      if (v) { const i = $('#ml_' + last, m.el), s = `{${v.dataset.v}}`, a = i.selectionStart ?? i.value.length, b = i.selectionEnd ?? a; i.value = i.value.slice(0, a) + s + i.value.slice(b); S[last] = i.value; i.focus(); i.setSelectionRange(a + s.length, a + s.length); mark(); prev(); return; }
      if (w) { wide = w.dataset.w === '1'; m.el.querySelectorAll('[data-w]').forEach(x => x.classList.toggle('on', x === w)); $('.ml-p', m.el).classList.toggle('mob', !wide); return; }
      if (t.closest('#mlPv')) { const p = m.box.classList.toggle('pv'); $('#mlPv', m.el).innerHTML = ic(p ? 'pencil' : 'eye', 16) + `<span>${p ? 'Soạn' : 'Xem trước'}</span>`; return; }
      if (t.closest('#mlDef')) { S = { ...X.d }; Object.keys(S).forEach(f => { const i = $('#ml_' + f, m.el); if (i) i.value = S[f]; }); mark(); prev(); return; }
      if (t.closest('#mlTest')) { const b = t.closest('#mlTest'); b.disabled = true; const r = await CP.act(() => CP.api('POST', '/api/admin/mail/test', { kind: k, tpl: S, to: D.owner })); b.disabled = false; if (r) CP.toast(r.ok ? 'Đã gửi thử tới ' + r.to : r.error, !r.ok); return; }
      if (t.closest('#mlSave')) { const b = t.closest('#mlSave'); b.disabled = true; if (await CP.act(() => CP.api('PUT', '/api/admin/mail/tpl', { kind: k, tpl: S }), 'Đã lưu mẫu')) { X.t = { ...S }; base = JSON.stringify(S); done && done(); } mark(); }
    });
  };
})();
