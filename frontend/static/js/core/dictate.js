'use strict';
(function () {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition, LG = { vi: 'vi-VN', en: 'en-US', th: 'th-TH' }; let R = null, now = null;
  window.dictOk = !!SR; if (!SR) { window.dictBtn = () => ''; return; }
  window.dictBtn = (c, id) => `<button type="button" class="${c || 'sp-ib'} dc-b" data-dc="${id || ''}" aria-pressed="false" aria-label="Nói thành chữ" data-tip="Nói thành chữ">${ic('mic', 17)}</button>`;
  const field = b => b.dataset.dc ? document.getElementById(b.dataset.dc) : (b.closest('.sp-pi, .sp-c') || document).querySelector('textarea.sp-ta, textarea');
  const mark = on => document.querySelectorAll('.dc-b').forEach(b => { const o = on && now && field(b) === now.t; b.classList.toggle('on', !!o); b.setAttribute('aria-pressed', !!o); });
  const put = (t, v) => { t.value = v; t.dispatchEvent(new Event('input', { bubbles: true })); t.scrollTop = t.scrollHeight; };
  const stop = () => { const r = R; R = null; if (r) try { r.stop(); } catch (e) { } mark(false); now = null; };
  window.dictStop = stop;
  function start(t) {
    stop(); const r = new SR(); now = { t, head: t.value ? t.value.replace(/\s*$/, ' ') : '', last: t.value }; R = r;
    r.lang = LG[window.LANG ? LANG() : 'vi'] || 'vi-VN'; r.continuous = true; r.interimResults = true;
    r.onresult = e => { if (R !== r) return; if (!t.isConnected) { stop(); return; } if (t.value !== now.last) { now.head = t.value ? t.value.replace(/\s*$/, ' ') : ''; now.from = e.resultIndex; } let s = ''; for (let i = now.from || 0; i < e.results.length; i++) s += e.results[i][0].transcript; s = s.replace(/\s+/g, ' ').trim(); if (!now.head) s = s.charAt(0).toUpperCase() + s.slice(1); const mx = t.maxLength > 0 ? t.maxLength : 1e5; put(t, (now.head + s).slice(0, mx)); now.last = t.value; };
    r.onerror = e => { if (e.error === 'not-allowed' || e.error === 'service-not-allowed') toast('Trình duyệt đang chặn mic, bấm biểu tượng ổ khóa cạnh địa chỉ web để cho phép', 1); else if (e.error === 'audio-capture') toast('Không tìm thấy mic', 1); else if (e.error === 'network') toast('Không kết nối được dịch vụ nhận giọng nói', 1); if (e.error !== 'no-speech') stop(); };
    r.onend = () => { if (R !== r) return; if (!t.isConnected || document.hidden) { stop(); return; } now.head = t.value ? t.value.replace(/\s*$/, ' ') : ''; now.last = t.value; now.from = 0; try { r.start(); } catch (e) { stop(); } };
    try { r.start(); mark(true); t.focus({ preventScroll: true }); } catch (e) { stop(); }
  }
  document.addEventListener('click', e => { const b = e.target.closest('.dc-b'); if (b) { e.preventDefault(); const t = field(b); if (!t) return; now && now.t === t ? stop() : start(t); return; } if (R && e.target.closest('.sp-send, [data-dcend]')) stop(); });
  document.addEventListener('keydown', e => { if (R && (e.key === 'Escape' || e.key === 'Enter' && !e.shiftKey && e.target === now.t && e.target.matches('.sp-ta'))) stop(); }, true);
  const add = () => document.querySelectorAll('.sp-pt:not(:has(.dc-b))').forEach(p => p.insertAdjacentHTML('beforeend', dictBtn('sp-ib')));
  let q = 0; new MutationObserver(l => { if (!q && l.some(m => m.addedNodes.length || m.removedNodes.length)) q = requestAnimationFrame(() => { q = 0; add(); if (R) mark(true); }); }).observe(document.body, { subtree: true, childList: true }); add();
})();
