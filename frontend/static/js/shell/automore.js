(function () {
  window.pager = function (el, ddId, page, size, tot, setP) {
    const host = document.getElementById(el); if (!host) return;
    const shown = Math.min(tot, page * size), more = shown < tot;
    host.innerHTML = more ? '<span class="am-s tnum muted" data-more>Đã hiện ' + fmtN(shown) + ' / ' + fmtN(tot) + '</span>' : '';
    const s = host.querySelector('[data-more]'); if (s) s.onclick = function () { setP(page + 1); };
  };
  var io = null, SEL = '.am-s[data-more], .sp-more, button[onclick*="nfMore"], button[onclick*="UCAP+="]';
  function tableBox(el) {
    for (var p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      if (/auto|scroll/.test(getComputedStyle(p).overflowY) && p.scrollHeight > p.clientHeight + 4) return p;
      var c = [].find.call(p.children, function (x) { return !x.contains(el) && /auto|scroll/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 4 && x.querySelector('table'); });
      if (c) return c;
    }
    return null;
  }
  function fire(el) { setTimeout(function () { try { el.click(); } catch (x) {} }, 30); }
  function ready(el) {
    var b = tableBox(el); if (!b) return fire(el);
    var near = function () { return b.scrollHeight - b.scrollTop - b.clientHeight < 600; };
    if (near()) return fire(el);
    var on = function () { if (!el.isConnected) return b.removeEventListener('scroll', on); if (near()) { b.removeEventListener('scroll', on); fire(el); } };
    b.addEventListener('scroll', on, { passive: true });
  }
  function arm(root) {
    if (!('IntersectionObserver' in window)) return;
    if (!io) io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting && !e.target._amDone) { e.target._amDone = 1; io.unobserve(e.target); ready(e.target); } });
    }, { rootMargin: '160px' });
    (root.querySelectorAll ? root.querySelectorAll(SEL) : []).forEach(function (b) { if (!b._amSeen) { b._amSeen = 1; io.observe(b); } });
  }
  var t = 0;
  new MutationObserver(function () { clearTimeout(t); t = setTimeout(function () { arm(document); }, 80); }).observe(document.documentElement, { childList: true, subtree: true });
})();
