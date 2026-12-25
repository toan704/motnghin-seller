'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, MK = window.MK || {}, bare = u => String(u || '').replace(/^https?:\/\//, '');
  CP.domainPanel = async host => {
    let D = null; host.innerHTML = CP.skel(5); try { D = await CP.api('GET', '/api/admin/domain'); } catch (e) { CP.fail(e); return; }
    const say = () => D.site.ok ? (D.site.url ? '' : 'Đang lấy theo địa chỉ bạn mở') : 'Chưa có tên miền thật, khách bấm liên kết sẽ không mở được';
    const row = x => `<li><span class="dm-i">${ic(x.i, 16)}</span><span class="dm-t">${x.t}${x.w ? `<small>${x.w}</small>` : ''}</span><code data-noi18n>${esc(x.u)}</code><button type="button" class="cp-act" data-cp="${esc(x.u)}" aria-label="Sao chép ${x.t}">${ic('copy', 16)}</button></li>`;
    const draw = () => {
      host.innerHTML = `<section class="dm-f"><label for="dmU">Tên miền</label><div class="dm-in"><input class="ed-in" id="dmU" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" maxlength="120" placeholder="${esc(D.site.ok ? bare(D.site.now) : 'motnghin.cv')}" value="${esc(bare(D.site.url))}"><button type="button" class="btn btn-ghost" data-ck ${D.site.ok ? '' : 'disabled'}>${ic('activity', 16)}<span>Kiểm tra</span></button><button type="button" class="btn btn-primary" data-sv disabled>${ic('check', 16)}<span>Lưu</span></button></div><p class="dm-s ${D.site.ok ? '' : 'cp-neg'}" id="dmS" role="status">${say()}</p></section>
<section><h3>Tự đổi theo</h3><ul class="dm-l">${D.own.map(row).join('')}</ul></section><section><h3>Dán lại ở trang ngoài khi đổi tên miền</h3><ul class="dm-l">${D.ext.map(row).join('')}</ul></section>`;
    };
    const msg = (t, bad) => { const s = host.querySelector('#dmS'); s.textContent = t; s.classList.toggle('cp-neg', !!bad); };
    const dirty = () => host.querySelector('#dmU').value.trim().replace(/\/+$/, '') !== bare(D.site.url);
    const save = async () => {
      if (!dirty()) return; const b = host.querySelector('[data-sv]'); b.disabled = true;
      const r = await CP.act(() => CP.api('PUT', '/api/admin/domain', { url: host.querySelector('#dmU').value }), 'Đã đổi tên miền'); if (!r) { b.disabled = false; return; }
      D = r; if (window.PUB) PUB.public_url = r.site.now; draw(); if (r.fixed) { await loadSettings(); MK.templates && MK.templates(true).catch(() => { }); } if (r.fixed) msg(`Đã sửa tên miền cũ trong ${r.fixed} nội dung`);
    };
    const check = async b => { b.disabled = true; msg('Đang kiểm tra'); const r = await CP.act(() => CP.api('POST', '/api/admin/domain/check')); b.disabled = false; msg(r ? r.msg : '', !r || !r.good); };
    host.addEventListener('input', e => { if (e.target.id === 'dmU') host.querySelector('[data-sv]').disabled = !dirty(); });
    host.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'dmU') { e.preventDefault(); save(); } });
    host.addEventListener('click', e => { const c = e.target.closest('[data-cp]'), k = e.target.closest('[data-ck]'); if (c) copyTxt(c.dataset.cp); else if (k) check(k); else if (e.target.closest('[data-sv]')) save(); });
    draw();
  };
})();
