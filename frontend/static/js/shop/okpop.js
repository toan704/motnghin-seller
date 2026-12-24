'use strict';
(function () {
  const FX = '<i></i>'.repeat(14);
  const hero = o => `<div class="rc-h ${o.tone || 'ok'}">${o.fx ? `<div class="rc-fx" aria-hidden="true">${FX}</div>` : ''}<button type="button" class="icon-btn rc-x" onclick="closeModal('${o.id}')" aria-label="Đóng">${ic('x', 18)}</button>
<div class="rc-ic">${o.mark || ''}<span class="rc-ck">${o.tone === 'run' ? '<span class="spinner"></span>' : o.tone === 'bad' ? ic('x', 30) : o.tone === 'part' ? ic('alert', 28) : '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'}</span></div>
<h3>${esc(o.title)}</h3>${o.big ? `<div class="rc-big tnum">${o.big}</div>` : ''}${o.sub ? `<p>${o.sub}</p>` : ''}</div>`;
  const rows = l => { const r = l.filter(x => x && x[1] !== '' && x[1] != null); return r.length ? `<dl class="rc-r">${r.map(([k, v, c]) => `<div class="${c || ''}"><dt>${k}</dt><dd class="tnum">${v}</dd></div>`).join('')}</dl>` : ''; };
  const act = l => `<div class="rc-a">${l.map(([t, i, js, p]) => `<button type="button" class="btn btn-lg ${p ? 'btn-primary' : 'btn-ghost'}" onclick="${js}">${ic(i, 17)}<span>${t}</span></button>`).join('')}</div>`;
  const shell = (id, html) => { let b = document.getElementById(id); if (!b) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="${id}" onclick="if(event.target===this)closeModal('${id}')"></div>`); b = document.getElementById(id); } b.innerHTML = `<div class="modal rc" role="dialog" aria-modal="true">${html}</div>`; return b; };

  tpSuccess = window.tpSuccess = function (got, bonus, bal, t) {
    const id = 'modalTpOk'; t = t || {};
    shell(id, hero({ id, fx: 1, title: 'Nạp tiền thành công', big: '+' + fmt(got) }) + `<div class="rc-b">${rows([['Tiền nạp', bonus ? fmt(got - bonus) : ''], ['Thưởng', bonus ? '+' + fmt(bonus) : '', 'ok'], ['Mã giao dịch', t.code ? esc(t.code) : ''], ['Số dư ví', fmt(bal), 'tot']])}${act([['Để sau', 'x', `closeModal('${id}')`], ['Mua hàng', 'store', `closeModal('${id}');go('shop')`, 1]])}</div>`);
    openModal(id); sfx('paid');
  };

  window.gHelp = function () {
    const id = 'modalHelp2', I = ['file-text', 'headset', 'circle-check'], hs = (PUB.shop && PUB.shop.help_steps) || [], raw = (Array.isArray(hs) ? hs : String(hs).split('\n')).map(x => String(x).trim()).filter(Boolean).slice(0, 4);
    const L = (raw.length ? raw : ['Gửi yêu cầu: chọn đơn đang gặp vấn đề và mô tả ngắn gọn.', 'Tiếp nhận: chúng tôi phản hồi ngay trên web.', 'Xử lý: đổi tài khoản mới hoặc hoàn tiền vào ví.']).map(x => { const i = x.indexOf(':'); return i > 0 && i < 40 ? [x.slice(0, i), x.slice(i + 1).trim()] : [x, '']; });
    shell(id, `<div class="rc-h help"><button type="button" class="icon-btn rc-x" onclick="closeModal('${id}')" aria-label="Đóng">${ic('x', 18)}</button><img src="/static/img/stk/help.webp" alt=""><h3>Hỗ trợ đơn hàng</h3><p>Mọi vấn đề của đơn được xử lý trong mục Hỗ trợ</p></div><div class="rc-b"><ol class="rc-s">${L.map((x, i) => `<li style="--i:${i}"><span>${ic(I[i] || 'circle-check', 20)}</span><div><b>${esc(x[0])}</b>${x[1] ? `<p>${esc(x[1][0].toUpperCase() + x[1].slice(1))}</p>` : ''}</div></li>`).join('')}</ol>${act([['Để sau', 'x', `closeModal('${id}')`], ['Gửi yêu cầu', 'headset', `closeModal('${id}');goSupport(true)`, 1]])}</div>`);
    openModal(id); window.sfx && sfx('hello');
  };

  const creds = o => {
    const cf = window.ACCT || { c1: 'Tài khoản', c2: 'Mật khẩu', link: true }, l = o.acc || []; if (!l.length) return '';
    const one = (v, k) => v ? `<div class="rc-c"><span class="k">${esc(k)}</span><code>${esc(v)}</code><button type="button" class="icon-btn" data-v="${esc(v)}" onclick="accCp(this)" aria-label="Sao chép ${esc(k)}">${ic('copy', 16)}</button></div>` : '';
    const body = l.length <= 3 ? l.map(x => { const r = accSplit(x, cf), url = /^https?:/i.test(r[0]); return `<div class="rc-cb">${one(r[0], url ? 'Liên kết' : cf.c1)}${one(r[1], cf.c2)}</div>`; }).join('') : `<div class="rc-tb">${accTbl(l)}</div>`;
    return `<div class="rc-ch"><b>${l.length > 1 ? l.length + ' tài khoản' : 'Đăng nhập'}</b><button type="button" class="btn-txt" data-cpall>${ic('copy', 15)}<span>Sao chép hết</span></button><button type="button" class="btn-txt" data-dl>${ic('download', 15)}<span>Tải .txt</span></button></div>${body}`;
  };
  const hmd = t => { const d = new Date(t * 1000), z = n => String(n).padStart(2, '0'), td = new Date().toDateString() === d.toDateString(); return `${z(d.getHours())}:${z(d.getMinutes())}${td ? ' hôm nay' : ' ngày ' + z(d.getDate()) + '/' + z(d.getMonth() + 1)}`; };
  window.hmd = hmd;
  window.holdAdm = (id, un) => confirmBox({ title: 'Hoàn đủ tiền cho khách?', body: un ? 'Đơn vị cấp hàng chưa phản hồi, có thể họ đã trừ tiền ở ví nguồn. Hỏi họ trước rồi hãy hoàn.' : 'Đơn đóng lại, toàn bộ tiền về ví khách.', ok: 'Hoàn tiền', danger: true, onOk: async () => { try { await API.post('/api/admin/orders/' + id + '/release'); toast('Đã hoàn tiền cho khách'); delete ORD_PF[id]; await refreshAdmin(); openOrder(id, true); } catch (e) { toast(e.message, 1); } } });
  window.holdFill = (id, miss) => {
    document.getElementById('msgExtra').innerHTML = `<div class="fg"><label for="hfL">Mỗi dòng một tài khoản, cần ${miss} dòng</label><textarea id="hfL" class="inp no-ico tnum hf-l" rows="${Math.min(8, Math.max(3, miss))}" placeholder="email|mật khẩu" autocomplete="off"></textarea></div><div class="fg"><label for="hfC">Giá nhập mỗi tài khoản</label><div class="sfx"><input id="hfC" class="inp no-ico tnum" inputmode="numeric" autocomplete="off" oninput="const v=parseN(this.value);this.value=v?fmtN(v):''"><span>đ</span></div></div>`;
    confirmBox({ title: 'Nhập tài khoản để giao đơn', body: 'Đủ số lượng là giao cho khách ngay. Dư thì nằm lại Kho riêng.', ok: 'Giao đơn', keepExtra: true, onOk: async () => { const l = document.getElementById('hfL').value; if (!l.trim()) { toast('Nhập danh sách tài khoản', 1); return; } try { const d = await API.post('/api/admin/orders/' + id + '/deliver', { lines: l, cost: parseN(document.getElementById('hfC').value) }); toast(d.order.status === 'completed' ? 'Đã giao đơn cho khách' : 'Đã nhập, đơn vẫn chưa đủ số lượng', d.order.status !== 'completed'); delete ORD_PF[id]; await refreshAdmin(); openOrder(id, true); } catch (e) { toast(e.message, 1); } } });
  };
  let was = '';
  showDone = window.showDone = function (o) {
    clearTimeout(doneT); const id = 'modalDone', st = o.st, run = st === 'RUN', part = st === 'PART', bad = st === 'FAIL', hd = run && o.raw && o.raw.hold, off = bad && o.raw && o.raw.cancelled, p = (typeof pOf === 'function' && pOf(o.pid)) || (typeof shopOf === 'function' && shopOf(o.pid)) || null;
    const nm = o.pname || o.name || (p && p.name) || '', img = p && p.img, paid = (o.total || 0) - (o.refund || 0);
    const bg = shell(id, hero({ id, tone: run ? 'run' : off ? 'ok' : bad ? 'bad' : part ? 'part' : 'ok', fx: !run && !bad && !part, mark: img ? `<img src="${esc(img)}" alt="">` : '', title: off ? 'Đã hủy đơn' : hd ? 'Đang chuẩn bị hàng' : run ? (o.email ? 'Đang kích hoạt' : 'Đang giao hàng') : bad ? 'Đơn chưa giao được' : part ? `Đã giao ${o.delivered}/${o.qty}` : 'Mua hàng thành công', sub: esc(nm) + (o.qty > 1 ? ` <b class="tnum">x${o.qty}</b>` : '') }) +
      `<div class="rc-b" id="doneBody">${o.email ? '' : creds(o)}${rows([['Email', esc(o.email || '')], ['Mã đơn', esc(o.id)], [hd ? 'Giao chậm nhất' : '', hd ? hmd(hd.until) : ''], [hd ? 'Khi giao xong' : '', hd ? 'Báo qua email và mục Lịch sử' : ''], [hd ? 'Nếu quá giờ' : '', hd ? 'Tự hoàn đủ tiền vào ví' : ''], [bad || part ? 'Đã hoàn vào ví' : '', bad || part ? fmt(o.refund) : '', 'ok'], ['Lý do', bad && !off && o.err ? esc(o.err) : ''], ['Đã thanh toán', bad ? '' : fmt(paid), 'tot']])}${act(hd ? [['Xem đơn', 'file', `closeModal('${id}');go('history')`, 1]] : [['Xem đơn', 'file', `closeModal('${id}');go('history')`], [bad ? 'Chọn sản phẩm khác' : 'Mua tiếp', 'store', `closeModal('${id}');go('shop')`, 1]])}</div>`);
    const ca = bg.querySelector('[data-cpall]'), dl = bg.querySelector('[data-dl]'); if (ca) ca.onclick = () => copyTxt(o.acc.join('\n')); if (dl) dl.onclick = () => dlTxt(o.id + '.txt', o.acc);
    openModal(id); const key = o.id + st; if (key !== was) { was = key; if (!run) sfx(bad ? 'end' : 'buy'); }
    if (run) { let n = 0; const poll = async () => { if (!bg.classList.contains('open') || ++n > 30) return; try { const d = await API.get('/api/orders?limit_=20'), x = d.orders.find(z => z.code === o.id); if (x && x.status !== 'processing') { await loadMe(); applyMe(); showDone({ ...aOrd(x), user: ME.username }); return; } } catch (e) { } doneT = setTimeout(poll, 2500); }; doneT = setTimeout(poll, 2500); }
  };

  const mute = () => { const b = document.getElementById('tpMute'); if (b) { const m = sfxMuted(); b.innerHTML = ic(m ? 'volume-x' : 'volume-2', 18); b.setAttribute('aria-label', m ? 'Bật âm thanh' : 'Tắt âm thanh'); b.dataset.tip = m ? 'Bật âm thanh' : 'Tắt âm thanh'; } };
  window.tpMute = () => { sfxMute(); mute(); };
  window.tpQrBuild = () => {
    const m = document.querySelector('#modalQr .modal'); if (!m || m.dataset.b) return; m.dataset.b = 1; m.className = 'modal qrm'; m.removeAttribute('style');
    const row = (l, id, c, cp) => `<div class="qr-l ${c || ''}"><span>${l}</span>${cp ? `<button type="button" class="icon-btn" onclick="copyTxt(${id}.textContent)" aria-label="Sao chép ${l.toLowerCase()}" data-tip="Sao chép">${ic('copy', 17)}</button>` : ''}<b class="tnum" id="${id}"></b></div>`;
    m.innerHTML = `<div class="qr-q"><div class="qr-f"><div class="qr-im" id="tpQrImg"></div></div><button type="button" class="btn btn-ghost" onclick="tpSaveQr()">${ic('download', 17)}<span>Lưu mã QR</span></button></div>
<div class="qr-i"><div class="qr-t"><h3>Quét mã để nạp tiền</h3><button type="button" class="icon-btn" id="tpMute" onclick="tpMute()"></button><button type="button" class="icon-btn" onclick="closeModal('modalQr')" aria-label="Đóng">${ic('x', 18)}</button></div>
<div class="qr-cd"><b class="tnum" id="tpCd">05:00</b><div class="tp-wait" id="tpWait"></div></div>
<div class="qr-ls">${row('Ngân hàng', 'tpBank')}${row('Số tài khoản', 'tpStk', '', 1)}${row('Số tiền', 'tpSend', '', 1)}${row('Nội dung', 'tpTxt', 'hot', 1)}${row('Nhận vào ví', 'tpGet', 'ok')}</div><span id="tpId" hidden></span></div>`;
  };
  window.tpSaveQr = async () => { const i = document.querySelector('#tpQrImg img'); if (!i) return; let h = i.src; try { h = URL.createObjectURL(await (await fetch(i.src)).blob()); } catch (e) { } const a = document.createElement('a'); a.href = h; a.download = 'QR-' + (document.getElementById('tpId').textContent || 'nap-tien') + '.png'; if (h === i.src && !/^data:/.test(h)) a.target = '_blank'; a.click(); };
  let side = 0;
  window.tpBeat = left => { const c = document.querySelector('.qr-cd'); if (c) c.classList.toggle('hot', left <= 60); if (left > 0) sfx(left <= 30 ? 'hurry' : side++ % 2 ? 'tock' : 'tick'); };
  const _o = tpOpen; tpOpen = window.tpOpen = function (t) { tpQrBuild(); mute(); sfx('qr'); return _o.apply(this, arguments); };
})();
