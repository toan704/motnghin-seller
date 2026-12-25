(function () {
  const GROUPS = [
    { box: '.adm-tabs', item: '.adm-tab', on: '.active', kind: 'line' },
    { box: '.cat-rail', item: 'button', on: '.on', kind: 'line' },
    { box: '.rl-nav', item: '.rl', on: '.on', kind: 'side' },
    { box: '#tpPresets', item: '.tp-pre', on: '.on', kind: 'pre' },
    { box: '.seg', item: 'button', on: '.on', kind: 'seg' },
    { box: '.utabs,#bizTabs,#bizSub,.kh-chips,.pe-tabs', item: 'button', on: '.on', kind: 'tab' }
  ];
  const last = new WeakMap(), lastKey = {};
  function place(box, g) {
    let ind = box.querySelector(':scope > .kit-ind');
    const act = box.querySelector(g.item + g.on);
    if (!act || !box.offsetParent || !act.offsetParent || (g.skip && g.skip(box))) { if (ind) ind.remove(); box.classList.remove('has-ind'); return; }
    const z = box.offsetWidth ? box.getBoundingClientRect().width / box.offsetWidth || 1 : 1, raw = e => { const q = e.getBoundingClientRect(); return { left: q.left / z, top: q.top / z, width: q.width / z, height: q.height / z }; };
    const b = raw(box), r = raw(act); if (!r.width) return;
    const x = r.left - b.left + box.scrollLeft - box.clientLeft, y = r.top - b.top + box.scrollTop - box.clientTop;
    const key = box.id || g.box, prev = last.get(box) || (g.kind !== 'seg' ? lastKey[key] : null);
    let pos = { x, y, w: r.width, h: r.height };
    if (g.kind === 'tab' || g.kind === 'line') { const rg = document.createRange(), tn = document.createTreeWalker(act, NodeFilter.SHOW_TEXT, n => n.textContent.trim() && !n.parentElement.closest('svg, .cnt, .rl-n') ? 1 : 2); let n = tn.nextNode(), L = r.left, W = r.width; if (n) { rg.setStart(n, 0); let e = n; while (tn.nextNode()) e = tn.currentNode; rg.setEnd(e, e.length); const q = raw(rg); L = q.left; W = q.width; } pos = { x: L - b.left + box.scrollLeft - box.clientLeft + W * .025, y: y + r.height - 2, w: W * .95, h: 2 }; }
    const fresh = !ind; if (!ind) { ind = document.createElement('i'); ind.className = 'kit-ind kit-ind-' + g.kind; if (getComputedStyle(box).position === 'static') box.style.position = 'relative'; box.appendChild(ind); box.classList.add('has-ind'); }
    const set = p => { ind.style.width = p.w + 'px'; ind.style.height = p.h + 'px'; ind.style.transform = `translate(${p.x}px,${p.y}px)`; };
    if (fresh) { ind.style.transition = 'none'; set(prev || pos); void ind.offsetWidth; ind.style.transition = ''; if (prev) set(pos); }
    else {
      const o = last.get(box); set(pos);
      if (o && (g.kind === 'tab' || g.kind === 'line') && (Math.abs(o.x - pos.x) > 1) && ind.animate) {
        const fw = pos.x > o.x, L = Math.min(o.x, pos.x), R = Math.max(o.x + o.w, pos.x + pos.w), T = x => `translate(${x}px,${pos.y}px)`; ind.getAnimations().forEach(n => n.cancel());
        ind.animate([{ transform: T(o.x), width: o.w + 'px', easing: 'cubic-bezier(.3,0,.3,1)' }, { transform: T(fw ? o.x + (pos.x - o.x) * .25 : L), width: (R - L) * (fw ? .82 : .82) + 'px', offset: .42, easing: 'cubic-bezier(.2,.8,.2,1)' }, { transform: T(pos.x), width: pos.w + 'px' }], { duration: 340 });
      }
    }
    last.set(box, pos); lastKey[key] = pos;
  }
  let q = 0;
  const run = () => { q = 0; GROUPS.forEach(g => document.querySelectorAll(g.box).forEach(b => place(b, g))); };
  const sched = window.kitInd = () => { if (!q) q = requestAnimationFrame(run); };
  window.kitSide = (box, act) => { const ind = box.querySelector(':scope > .kit-ind'); if (!ind) return; const p = { x: act.offsetLeft, y: act.offsetTop, w: act.offsetWidth, h: act.offsetHeight }; ind.style.transform = `translate(${p.x}px,${p.y}px)`; last.set(box, p); lastKey['.rl-nav'] = p; };
  const TB = '.rl-nav,.utabs,#bizTabs,#bizSub,.kh-chips,.pe-tabs', ITEM = '.adm-tab,.cat-rail>button,.seg>button,.tp-pre,.utabs>button,#bizTabs>button,#bizSub>button,.kh-chips>button,.pe-tabs>button', BOX = '.adm-tabs,.cat-rail,.seg,#tpPresets,' + TB;
  const hit = n => n.nodeType === 1 && (n.matches(BOX) || n.matches(ITEM) || n.getElementsByClassName('seg').length > 0 || n.getElementsByClassName('adm-tabs').length > 0 || n.getElementsByClassName('cat-rail').length > 0 || n.matches(TB) || !!n.querySelector(TB));
  const LAY = '.modal-bg,.drawer-bg,.pal-bg', flag = (c, v) => { if (document.body.classList.contains(c) !== v) document.body.classList.toggle(c, v); };
  new MutationObserver(ms => { if (ms.some(m => m.target.matches && m.target.matches(LAY))) flag('lay-on', !!document.querySelector('.modal-bg.open,.drawer-bg.open,.pal-bg.open')); if (ms.some(m => m.target.matches && m.target.matches('.nf-t, .nf-toasts'))) flag('nf-on', !!document.querySelector('.nf-t.in')); }).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  new MutationObserver(ms => { for (const m of ms) { if (m.type === 'attributes') { if (m.target.matches && m.target.matches(ITEM + ',.view,.adm-sub')) return sched(); } else if ([...m.addedNodes].some(hit)) return sched(); } })
    .observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  addEventListener('resize', sched); addEventListener('load', sched);
})();

(function () {
  const SEL = '.cat-rail';
  function edge(b) { const s = b.scrollLeft, m = b.scrollWidth - b.clientWidth; b.classList.toggle('at-start', s <= 2); b.classList.toggle('at-end', s >= m - 2); }
  function center(b) { const a = b.querySelector('button.on'); if (!a || b.scrollWidth <= b.clientWidth + 2) return; const t = a.offsetLeft - (b.clientWidth - a.offsetWidth) / 2; b.scrollTo({ left: Math.max(0, t), behavior: 'smooth' }); }
  function run() { document.querySelectorAll(SEL).forEach(b => { if (!b._edge) { b._edge = 1; b.addEventListener('scroll', () => edge(b), { passive: true }); } edge(b); }); }
  document.addEventListener('click', e => { const b = e.target.closest && e.target.closest(SEL); if (b) setTimeout(() => { center(b); edge(b); }, 30); });
  new MutationObserver(ms => { if (ms.some(m => [...m.addedNodes].some(n => n.nodeType === 1 && (n.classList.contains('cat-rail') || n.getElementsByClassName('cat-rail').length)))) requestAnimationFrame(run); }).observe(document.body, { childList: true, subtree: true });
  addEventListener('resize', run); addEventListener('load', run);
})();
