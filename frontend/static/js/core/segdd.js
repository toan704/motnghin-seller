(function () {
  let n = 0, pend = false;
  const idxOn = btns => Math.max(0, btns.findIndex(b => b.classList.contains('on') || b.getAttribute('aria-pressed') === 'true' || b.getAttribute('aria-selected') === 'true'));
  const label = b => { const c = b.cloneNode(true); c.querySelectorAll('svg').forEach(s => s.remove()); return (c.textContent || '').replace(/\s+/g, ' ').trim(); };
  function enhance(seg) {
    const btns = [...seg.querySelectorAll(':scope > button')].filter(b => label(b));
    if (btns.length < 2) { seg.dataset.cb = '0'; return; }
    const id = 'cb' + (++n), w = document.createElement('div'); w.id = id; w.className = 'c-dd left seg-cb' + (seg.classList.contains('full') || seg.style.width === '100%' ? ' full' : '');
    seg.dataset.cb = id; seg.parentNode.insertBefore(w, seg);
    const opts = btns.map((b, i) => ({ value: String(i), label: label(b), icon: (b.querySelector('svg') ? b.querySelector('svg').outerHTML : '') }));
    ddInit(id, opts, String(idxOn(btns)), v => { const b = btns[+v]; if (b) b.click(); });
    if (DD[id]) DD[id].filter = false;
    const sync = () => { if (!seg.isConnected) return; const b = [...seg.querySelectorAll(':scope > button')].filter(x => label(x)); const v = String(idxOn(b)); if (DD[id] && DD[id].value !== v) ddSet(id, v); };
    new MutationObserver(sync).observe(seg, { attributes: true, subtree: true, attributeFilter: ['class', 'aria-pressed', 'aria-selected'] });
  }
  function scan() {
    pend = false;
    document.querySelectorAll('.seg-cb').forEach(w => { const s = document.querySelector('.seg[data-cb="' + w.id + '"]'); if (!s) { delete DD[w.id]; w.remove(); } });
    document.querySelectorAll('.seg:not([data-cb])').forEach(enhance);
  }
  new MutationObserver(() => { if (!pend) { pend = true; requestAnimationFrame(scan); } }).observe(document.body, { childList: true, subtree: true });
  scan();
})();
