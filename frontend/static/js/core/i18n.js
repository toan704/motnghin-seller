'use strict';
(function () {
  var LANGS = [{ c: 'vi', n: 'Tiếng Việt', s: 'VI' }, { c: 'en', n: 'English', s: 'EN' }, { c: 'th', n: 'ภาษาไทย', s: 'TH' }];
  var FLAG = function (c) { return (c === 'vi' ? window.flagVi : c === 'th' ? window.flagTh : window.flagEn) || ''; };
  var has = function (c) { return LANGS.some(function (l) { return l.c === c; }); };
  var cur = 'vi'; try { cur = localStorage.getItem('lang') || (/^th\b/i.test(navigator.language || '') ? 'th' : 'vi'); } catch (e) { }
  if (!has(cur)) cur = 'vi';
  var VI = /[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i;
  var NAME = /^(?:[^a-zà-ỹđ\s][^\s]*(?:\s+|$))+$/, EX = null, PT = [], memo = new Map(), busy = false, ORIG = new WeakMap(), ATTRS = ['placeholder', 'aria-label', 'data-tip', 'data-help', 'alt'];
  function use(c) {
    memo.clear(); EX = null; PT = []; var d = window.LANG_PACK && LANG_PACK[c]; if (!d) return;
    EX = d[0];
    PT = d[1].map(function (p) {
      var a = p[0].split('¤'), big = a.reduce(function (x, y) { return y.length > x.length ? y : x; }, '');
      return { big: big.trim(), n: p[0].replace(/[¤\s]/g, '').length, re: null, src: a, to: p[1].split('¤') };
    });
  }
  function rx(p) { return p.re || (p.re = new RegExp('^' + p.src.map(function (s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('(.+?)') + '$')); }
  function one(s, deep) {
    if (EX[s] != null) return EX[s];
    var low = s.charAt(0).toLowerCase() + s.slice(1), up = s.charAt(0).toUpperCase() + s.slice(1);
    if (EX[up] != null) return EX[up]; if (EX[low] != null) return EX[low];
    if (deep > 3) return null;
    var q, r = pats(s, deep, false); if (r != null) return r;
    q = s.match(/^([+\-−~×(:.,]\s*)(.+)$/);
    if (q && (r = one(q[2], deep + 1)) != null) return q[1] + r;
    if ((q = s.match(/^(.+?)([:,.!?)]+)$/)) && (r = one(q[1], deep + 1)) != null) return r + (cur === 'th' && q[2] === '.' ? '' : q[2]);
    var seps = ['\n', ': ', '. ', ', ', ' / '];
    for (var j = 0; j < seps.length; j++) {
      if (s.indexOf(seps[j]) < 1) continue;
      var hit = 0, miss = 0, o = s.split(seps[j]).map(function (x) { if (!VI.test(x) && EX[x] == null) return x; var t = one(x, deep + 1); if (t == null) { if (!NAME.test(x)) miss++; return x; } hit++; return t; });
      if (hit && !miss) return o.join(cur === 'th' && seps[j] === '. ' ? ' ' : seps[j]);
    }
    return pats(s, deep, true);
  }
  function pats(s, deep, short) {
    for (var i = 0; i < PT.length; i++) {
      var p = PT[i]; if ((p.n < 9) !== short || (p.big && s.indexOf(p.big) < 0)) continue;
      var m = rx(p).exec(s); if (!m) continue;
      var bad = false, v = m.slice(1).map(function (x) { var t = one(x.trim(), deep + 1); if (t == null && short && VI.test(x) && !NAME.test(x.trim())) bad = true; return t == null ? x : /^\s/.test(x) ? ' ' + t : t; });
      if (bad) continue;
      return p.to.reduce(function (a, b, k) { return a + (k ? v[k - 1] : '') + b; }, '');
    }
    return null;
  }
  function tr(s) {
    if (cur === 'vi' || !EX || !s) return s;
    if (memo.has(s)) return memo.get(s);
    var m = /^(\s*)([\s\S]*?)(\s*)$/.exec(s), core = m[2].replace(/[ \t\u00a0]+/g, ' '), out = s;
    if (core && core.length < 900 && /[a-zà-ỹđ]/i.test(core)) { var t = one(core.replace(/\s*\n\s*/g, ' '), 0) || one(core, 0); if (t != null) out = m[1] + t + m[3]; }
    if (memo.size > 6000) memo.clear(); memo.set(s, out); return out;
  }
  window.T = tr; window.LANG = function () { return cur; };
  function txt(n) {
    var o = ORIG.get(n), v = n.nodeValue; if (o && v !== o.t) o = null;
    var src = o ? o.o : v, t = tr(src);
    if (t !== v) n.nodeValue = t;
    if (t !== src) ORIG.set(n, { o: src, t: t }); else ORIG.delete(n);
  }
  function lab(e) {
    var v = e.getAttribute('data-l'); if (v == null) return; var t = tr(v);
    if (cur === 'vi') e.style.removeProperty('--lt'); else e.style.setProperty('--lt', JSON.stringify(t));
  }
  window.viText = function (e) { var o = ''; e.childNodes.forEach(function (n) { if (n.nodeType === 3) { var k = ORIG.get(n); o += k && k.t === n.nodeValue ? k.o : n.nodeValue; } else if (n.nodeType === 1) o += viText(n); }); return o; };
  function attr(e) {
    if (!e.hasAttributes || !e.hasAttributes()) return; lab(e);
    ATTRS.forEach(function (a) {
      var v = e.getAttribute(a); if (!v) return; var k = '__o_' + a, o = e[k]; if (o && v !== o.t) o = null;
      var src = o ? o.o : v, t = tr(src); if (t !== v) e.setAttribute(a, t); e[k] = t !== src ? { o: src, t: t } : null;
    });
  }
  var SKIP = /^(SCRIPT|STYLE|TEXTAREA)$/;
  function walk(root) {
    if (!root) return; busy = true;
    try {
      if (root.nodeType === 3) { if (!root.parentNode || !SKIP.test(root.parentNode.tagName)) txt(root); return; }
      if (root.nodeType === 1) attr(root);
      var w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, null), n;
      while ((n = w.nextNode())) { if (n.nodeType === 3) { if (n.parentNode && SKIP.test(n.parentNode.tagName)) continue; txt(n); } else attr(n); }
    } finally { busy = false; }
  }
  var on = false, OPT = { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS.concat('data-l') };
  var mo = new MutationObserver(function (list) {
    for (var i = 0; i < list.length; i++) {
      var m = list[i];
      if (m.type === 'childList') m.addedNodes.forEach(walk);
      else if (m.type === 'characterData') walk(m.target); else attr(m.target);
    }
    mo.takeRecords();
  });
  function watch() { if (cur === 'vi') { if (on) mo.disconnect(); on = false; } else if (!on) { mo.observe(document.body, OPT); on = true; } }
  function apply() {
    document.documentElement.lang = cur; use(cur); if (on) { mo.disconnect(); on = false; } walk(document.body); watch();
    window.langRender && langRender();
  }
  function need(c, cb) {
    if (c === 'vi' || (window.LANG_PACK && LANG_PACK[c])) { cb(); return; }
    var s = document.createElement('script'), me = document.querySelector('script[src*="core/i18n.js"]'); s.src = '/static/js/lang/' + c + '.js' + ((me && me.src.match(/\?.*$/)) || [''])[0];
    s.onload = cb; s.onerror = function () { window.toast && toast('Không tải được danh sách', 1); }; document.head.append(s);
  }
  window.setLang = function (c) { if (!has(c)) return; closeLang(); need(c, function () { cur = c; try { localStorage.setItem('lang', c); } catch (e) { } apply(); }); };
  function closeLang() { var p = document.getElementById('langPop'); if (p) p.remove(); }
  window.langRender = function () {
    var l = LANGS.filter(function (x) { return x.c === cur; })[0];
    document.querySelectorAll('.lang-w').forEach(function (w) { w.innerHTML = '<button class="lang-btn" aria-label="Ngôn ngữ" data-tip="Ngôn ngữ" onclick="langOpen(event)">' + FLAG(cur) + '<b>' + l.s + '</b>' + (window.ic ? ic('chevD', 12) : '') + '</button>'; });
  };
  window.langOpen = function (ev) {
    ev.stopPropagation(); if (document.getElementById('langPop')) { closeLang(); return; }
    var w = ev.currentTarget.closest('.lang-w'); var p = document.createElement('div'); p.id = 'langPop'; p.className = 'lang-pop';
    p.innerHTML = LANGS.map(function (x) { return '<button class="' + (x.c === cur ? 'on' : '') + '" onclick="setLang(\'' + x.c + '\')">' + FLAG(x.c) + '<span>' + x.n + '</span>' + (x.c === cur && window.ic ? ic('check', 14) : '') + '</button>'; }).join('');
    w.appendChild(p);
  };
  document.addEventListener('click', closeLang); document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeLang(); });
  document.documentElement.lang = cur;
  if (cur !== 'vi') need(cur, apply);
})();
