'use strict';
(function () {
  const ls = {
    get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { } }
  };
  window.LS = ls;
  (function () { const f = HTMLElement.prototype.focus; HTMLElement.prototype.focus = function (o) { try { if (/^(INPUT|TEXTAREA)$/.test(this.tagName) && matchMedia('(pointer:coarse)').matches && this.closest('.modal-bg,.drawer-bg,#drawer')) return; } catch (e) { } return f.call(this, o); }; })();

  let sent = 0;
  function report(msg, where) { if (/ResizeObserver loop/i.test(String(msg))) return; if (sent++ >= 5) return; try { fetch('/api/client-error', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ msg: String(msg), where: where || location.hash }) }); } catch (e) { } }
  window.addEventListener('error', e => report(e.message, (e.filename || '').split('/').pop() + ':' + e.lineno));
  window.addEventListener('unhandledrejection', e => report((e.reason && e.reason.message) || e.reason, 'promise'));

  function labelize(root) {
    (root.querySelectorAll ? root.querySelectorAll('button:not([aria-label]),[role=button]:not([aria-label])') : []).forEach(b => {
      if ((b.textContent || '').trim()) return;
      const t = b.getAttribute('data-tip') || b.getAttribute('title'); if (t) b.setAttribute('aria-label', t);
    });
  }
  function wireModals() {
    document.querySelectorAll('.modal-bg').forEach(bg => {
      const m = bg.querySelector('.modal'); if (m && !m.getAttribute('role')) { m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true'); }
      if (bg._ux) return; bg._ux = 1;
      new MutationObserver(() => {
        if (!bg.classList.contains('open')) return;
        if (matchMedia('(pointer:fine)').matches) setTimeout(() => { if (bg.contains(document.activeElement) && document.activeElement !== bg) return; const f = [...bg.querySelectorAll('input:not([type=hidden]):not([disabled]),textarea')].find(x => !x.closest('.qty')); if (f && f.offsetParent) f.focus(); }, 80);
      }).observe(bg, { attributes: true, attributeFilter: ['class'] });
    });
  }
  document.addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.isComposing || e.shiftKey) return;
    const t = e.target; if (!t || t.tagName !== 'INPUT' || t.type === 'checkbox') return;
    const bg = t.closest('.modal-bg.open'); if (!bg || t.onkeydown || t.hasAttribute('onkeydown')) return;
    const p = bg.querySelector('.btn-primary:not([disabled])'); if (p) { e.preventDefault(); p.click(); }
  });
  const mo = new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.nodeType === 1) labelize(n); })));
  function start() { labelize(document); wireModals(); mo.observe(document.body, { childList: true, subtree: true }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();

  window.reorder = function (id) {
    const o = (window.ORD || []).find(x => x.id === id); const pid = o && o.raw && o.raw.product_id; const p = pid && shopOf(pid);
    if (!p || p.stock <= 0) { toast('Sản phẩm tạm hết hàng', 1); return; }
    go('shop'); S.q[p.id] = Math.min(o.qty || 1, p.stock); openBuy(p.id); S.q[p.id] = Math.min(o.qty || 1, p.stock, capOf(p)); buyView(p);
  };
  function wrapHist() {
    if (typeof renderHist !== 'function' || renderHist._ux) return;
    const orig = renderHist;
    renderHist = function () {
      orig.apply(this, arguments);
      document.querySelectorAll('#hBody tr.clickable').forEach(tr => {
        const m = /openOrder\('([^']+)'/.exec(tr.getAttribute('onclick') || ''); const last = tr.lastElementChild; if (!m || !last) return;
        if (innerWidth > 767) last.style.width = '84px'; last.innerHTML = `<div class="row-acts"><button class="icon-btn" onclick="event.stopPropagation();openOrder('${m[1]}',false)" data-tip="Xem đơn" aria-label="Xem đơn">${ic('eye', 15)}</button><button class="icon-btn" onclick="event.stopPropagation();reorder('${m[1]}')" data-tip="Mua lại" aria-label="Mua lại">${ic('cart', 15)}</button></div>`;
      });
    };
    renderHist._ux = 1;
  }

  function wrapAuth() {
    if (typeof openAuth !== 'function' || openAuth._ux) return;
    const orig = openAuth;
    openAuth = function (m) {
      orig.apply(this, arguments);
      const login = (m || 'login') !== 'register', u = document.getElementById('auUser');
      if (login && u && !u.value) u.value = ls.get('rs_user', '');
    };
    openAuth._ux = 1;
    document.addEventListener('click', e => { if (e.target.closest && e.target.closest('#auOk')) { const u = document.getElementById('auUser'); if (u && u.value.trim() && !/Đăng ký|register/i.test((document.getElementById('auTitle') || {}).textContent || '')) ls.set('rs_user', u.value.trim()); } }, true);
  }

  function wrapTopup() {
    if (typeof tpGen !== 'function' || tpGen._ux) return;
    const orig = tpGen;
    tpGen = async function () { const v = (document.getElementById('tpAmt') || {}).value; if (v) ls.set('rs_amt', v); return orig.apply(this, arguments); };
    tpGen._ux = 1;
    const go0 = go; go = function (tab) { const r = go0.apply(this, arguments); if (tab === 'topup') { const a = document.getElementById('tpAmt'); if (a && !a.value && ls.get('rs_amt', '')) { a.value = ls.get('rs_amt', ''); try { tpPrev(); } catch (e) { } } } return r; };
  }
  let n = 0; const iv = setInterval(() => { wrapHist(); wrapAuth(); wrapTopup(); if (++n > 40) clearInterval(iv); }, 150);
})();

['gesturestart', 'gesturechange', 'gestureend'].forEach(t => document.addEventListener(t, e => e.preventDefault(), { passive: false }));
document.addEventListener('focusin', e => {
  const t = e.target; if (!t || !/^(INPUT|TEXTAREA)$/.test(t.tagName) || !matchMedia('(pointer:coarse)').matches) return;
  setTimeout(() => { try { t.scrollIntoView({ block: 'center', behavior: 'smooth' }); } catch (_) { } }, 300);
});

(function () {
  let px = null, py = null;
  addEventListener('pointerdown', e => { px = e.clientX; py = e.clientY; }, true);
  new MutationObserver(ms => {
    for (const m of ms) {
      const bg = m.target; if (!bg.classList || !/(modal|drawer)-bg/.test(bg.className) || !bg.classList.contains('open')) continue;
      if (innerWidth <= 720 || px == null) continue;
      const box = bg.querySelector('.modal, .drawer'); if (!box) continue;
      const r = box.getBoundingClientRect(); if (!r.width) continue;
      const x = Math.min(Math.max(px - r.left, 0), r.width), y = Math.min(Math.max(py - r.top, 0), r.height);
      box.style.setProperty('--ox', x + 'px'); box.style.setProperty('--oy', y + 'px');
    }
  }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ['class'] });
})();

(function () {
  const has = { dash: () => window.OV && Object.keys(OV).length, orders: () => window.ORD && ORD.length, products: () => window.PRODUCTS && PRODUCTS.length, users: () => window.USERS && USERS.length, tx: () => window.TX && TX.length, cfg: () => window.RAW };
  const draw = { dash: () => renderDash(), orders: () => renderOrders(true), products: () => renderProducts(), users: () => renderUsers(), tx: () => renderTx(), cfg: () => renderCfg() };
  function wrap() {
    if (typeof admShow === 'function' && !admShow._swr) {
      const o = admShow; admShow = function (s) { try { if (has[s] && has[s]()) draw[s](); } catch (e) { } return o.apply(this, arguments); }; admShow._swr = 1;
    }
    if (typeof go === 'function' && !go._swr) {
      const g = go; go = function (tab) {
        const r = g.apply(this, arguments);
        try { if (tab === 'history' && window.ME && window.ORD && ORD.length) renderHist(); if (tab === 'shop' && window.SHOP && SHOP.length) { renderShop(); renderBuy(); } } catch (e) { }
        return r;
      }; go._swr = 1;
    }
  }
  let n = 0; const iv = setInterval(() => { wrap(); if (++n > 40) clearInterval(iv); }, 150); wrap();
})();

(function () {
  function fix(root) {
    (root.querySelectorAll ? root : document).querySelectorAll('td>.empty').forEach(e => {
      const td = e.parentElement, t = td.closest('table'); if (!t) return;
      const n = (t.tHead && t.tHead.rows[0] ? t.tHead.rows[0].cells.length : 0) || 1;
      if (td.colSpan !== n) td.colSpan = n;
    });
  }
  let q = 0;
  new MutationObserver(() => { if (q) return; q = requestAnimationFrame(() => { q = 0; fix(document); }); })
    .observe(document.body || document.documentElement, { childList: true, subtree: true });
  window.fixEmptyCols = fix;
})();
