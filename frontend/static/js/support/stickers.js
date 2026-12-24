(function () {
  const INK = '#173a78', TONG = '#ff8fa8', B1 = '#6cbcff', B2 = '#2f86f0';
  const KINDS = {
    open: { name: 'Đã tiếp nhận', text: 'Đã tiếp nhận', c: ['#dbe8ff', '#2f6fd6'] },
    ok: { name: 'Bảo hành thành công', text: 'Chúc mừng', c: ['#d7f3e1', '#2f9e62'] },
    rp: { name: 'Đã đổi sản phẩm mới', text: 'Đổi mới xong', c: ['#d7f3e1', '#2f9e62'] },
    rf: { name: 'Đã hoàn tiền', text: 'Đã hoàn tiền', c: ['#fff0c9', '#d9902b'] },
    pt: { name: 'Hoàn một phần', text: 'Hoàn một phần', c: ['#ffe6cf', '#d9742b'] },
    rej: { name: 'Không thể hỗ trợ', text: 'Tiếc quá', c: ['#fbdde4', '#c2456a'] },
    off: { name: 'Đã hủy yêu cầu', text: 'Bỏ qua nhé', c: ['#e6e9f0', '#6b7a93'] },
    lv: { name: 'Yêu thích', text: 'Yêu quá', c: ['#ffe0ea', '#d6407a'] },
    wow: { name: 'Ngạc nhiên', text: 'Wow', c: ['#fff0c9', '#d9902b'] },
    lol: { name: 'Cười lớn', text: 'Haha', c: ['#dbe8ff', '#2f6fd6'] },
    thx: { name: 'Cảm ơn', text: 'Cảm ơn bạn', c: ['#d7f3e1', '#2f9e62'] },
    wt: { name: 'Chờ chút', text: 'Chờ chút nhé', c: ['#e6e9f0', '#6b7a93'] },
    sry: { name: 'Xin lỗi', text: 'Xin lỗi bạn', c: ['#ffe6cf', '#d9742b'] },
    cry: { name: 'Khóc', text: 'Hu hu', c: ['#fbdde4', '#c2456a'] }
  };
  const E = {
    dot: `<ellipse cx="46" cy="58" rx="6.5" ry="8" fill="#fff"/><ellipse cx="74" cy="58" rx="6.5" ry="8" fill="#fff"/><circle cx="47" cy="60" r="4.2" fill="${INK}"/><circle cx="75" cy="60" r="4.2" fill="${INK}"/><circle cx="48.4" cy="58" r="1.4" fill="#fff"/><circle cx="76.4" cy="58" r="1.4" fill="#fff"/>`,
    arc: `<path d="M38 62q8-12 16 0M66 62q8-12 16 0" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`,
    star: `<g fill="#ffc83d" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"><path d="M46 49l3 6.2 6.8.8-5 4.6 1.4 6.7-6.2-3.4-6.2 3.4 1.4-6.7-5-4.6 6.8-.8zM74 49l3 6.2 6.8.8-5 4.6 1.4 6.7-6.2-3.4-6.2 3.4 1.4-6.7-5-4.6 6.8-.8z"/></g>`,
    heart: `<g fill="#ff4f86"><path d="M46 70C34 62 36 52 42 52c3 0 4 2 4 4 0-2 1-4 4-4 6 0 8 10-4 18zM74 70C62 62 64 52 70 52c3 0 4 2 4 4 0-2 1-4 4-4 6 0 8 10-4 18z"/></g>`,
    wide: `<ellipse cx="46" cy="56" rx="8.5" ry="10.5" fill="#fff"/><ellipse cx="74" cy="56" rx="8.5" ry="10.5" fill="#fff"/><circle cx="46" cy="57" r="4" fill="${INK}"/><circle cx="74" cy="57" r="4" fill="${INK}"/>`,
    lol: `<path d="M37 60l14-6M83 60l-14-6" stroke="${INK}" stroke-width="4" stroke-linecap="round"/><path d="M38 66q7-9 14 0M68 66q7-9 14 0" fill="none" stroke="${INK}" stroke-width="3.6" stroke-linecap="round" opacity="0"/>`,
    sad: `<ellipse cx="46" cy="60" rx="6" ry="7.5" fill="#fff"/><ellipse cx="74" cy="60" rx="6" ry="7.5" fill="#fff"/><circle cx="46" cy="62" r="4" fill="${INK}"/><circle cx="74" cy="62" r="4" fill="${INK}"/><path d="M38 50l15 5M82 50l-15 5" stroke="${INK}" stroke-width="3.4" stroke-linecap="round"/>`,
    flat: `<path d="M39 61h14M67 61h14" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`,
    wink: `<ellipse cx="46" cy="58" rx="6.5" ry="8" fill="#fff"/><circle cx="47" cy="60" r="4.2" fill="${INK}"/><path d="M66 60q8-9 16 0" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`,
    cry: `<path d="M38 56q8 9 16 0M66 56q8 9 16 0" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`
  };
  const M = {
    smile: `<path d="M48 72q12 16 24 0z" fill="${INK}"/><path d="M54 80q6 5 12 0" fill="${TONG}"/>`,
    small: `<path d="M52 74q8 8 16 0" fill="none" stroke="${INK}" stroke-width="3.8" stroke-linecap="round"/>`,
    big: `<path d="M42 70q18 30 36 0z" fill="${INK}"/><path d="M50 86q10 8 20 0" fill="${TONG}"/>`,
    o: `<ellipse cx="60" cy="80" rx="6.5" ry="8.5" fill="${INK}"/>`,
    frown: `<path d="M50 84q10-10 20 0" fill="none" stroke="${INK}" stroke-width="3.8" stroke-linecap="round"/>`,
    wavy: `<path d="M48 80q4-6 8 0t8 0 8 0" fill="none" stroke="${INK}" stroke-width="3.6" stroke-linecap="round"/>`,
    flat: `<path d="M52 80h16" stroke="${INK}" stroke-width="3.8" stroke-linecap="round"/>`,
    wail: `<path d="M44 76q16-8 32 0 0 14-16 14T44 76z" fill="${INK}"/><path d="M52 88q8-5 16 0" fill="${TONG}"/>`
  };
  const X = {
    open: `<g transform="translate(92 86)"><circle r="14" fill="#fff"/><circle r="11" fill="#2f6fd6"/><path d="M-5 0l4 4L6-4" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></g>`,
    ok: `<path d="M44 26l16-20 16 20z" fill="#ffc83d" stroke="#fff" stroke-width="2" stroke-linejoin="round"/><circle cx="60" cy="6" r="4" fill="#ff5c93"/><g fill="#ff5c93"><circle cx="16" cy="30" r="3"/><circle cx="104" cy="40" r="3"/></g><g fill="#2fc47e"><circle cx="100" cy="22" r="2.6"/><circle cx="20" cy="50" r="2.6"/></g>`,
    rp: `<g transform="translate(92 28)"><circle r="14" fill="#fff"/><path d="M-6-3a7 7 0 0 1 12 0M6 3a7 7 0 0 1-12 0M6-3.5V-8M6-3.5H1.5M-6 3.5V8M-6 3.5h4.5" fill="none" stroke="#2f9e62" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>`,
    rf: `<g transform="translate(92 86)"><circle r="16" fill="#ffc83d"/><circle r="12.5" fill="none" stroke="#fff3c4" stroke-width="2.4"/><text y="5.5" text-anchor="middle" font-size="16" font-weight="600" fill="#a86a0b" font-family="Inter,Arial,sans-serif">đ</text></g>`,
    pt: `<g transform="translate(92 86)"><circle r="16" fill="#ffc83d"/><path d="M0-16A16 16 0 0 1 0 16z" fill="#fff3c4"/></g>`,
    rej: `<path d="M42 70q-4 8 0 12 4-4 0-12z" fill="#bfe0ff"/>`,
    off: `<text x="88" y="34" font-size="16" font-weight="600" fill="#8a97ad" font-family="Inter,Arial,sans-serif">z</text><text x="99" y="22" font-size="11" font-weight="600" fill="#aab4c6" font-family="Inter,Arial,sans-serif">z</text>`,
    lv: `<g fill="#ff4f86"><path d="M96 30c-8-5-7-12-3-12 2 0 3 1 3 3 0-2 1-3 3-3 4 0 5 7-3 12z"/><path d="M22 40c-6-4-5-9-2-9 2 0 2 1 2 2 0-1 1-2 2-2 3 0 4 5-2 9z"/></g>`,
    wow: `<g stroke="#ffc83d" stroke-width="3.4" stroke-linecap="round"><path d="M18 30l8 6M102 30l-8 6M60 6v9"/></g>`,
    lol: `<path d="M30 64q-6 6-2 11 5-1 6-8zM90 64q6 6 2 11-5-1-6-8z" fill="#bfe0ff"/>`,
    thx: `<g fill="#ff9db8" opacity=".75"><ellipse cx="36" cy="76" rx="7" ry="4.5"/><ellipse cx="84" cy="76" rx="7" ry="4.5"/></g><g fill="#ff4f86" transform="translate(92 26)"><path d="M0 8C-9 2-8-6-3-6 0-6 0-4 0-3 0-4 1-6 4-6 9-6 9 2 0 8z"/></g>`,
    wt: `<g transform="translate(92 28)"><circle r="14" fill="#fff"/><circle r="11" fill="none" stroke="#6b7a93" stroke-width="2.4"/><path d="M0-6V0l5 3" fill="none" stroke="#6b7a93" stroke-width="2.4" stroke-linecap="round"/></g>`,
    sry: `<path d="M92 30q-5 9 0 13 5-4 0-13z" fill="#bfe0ff"/><path d="M40 48l14 4M80 48l-14 4" stroke="${INK}" stroke-width="3.2" stroke-linecap="round"/>`,
    cry: `<path d="M40 62v26M80 62v26" stroke="#bfe0ff" stroke-width="5" stroke-linecap="round" opacity=".9"/>`
  };
  const FACE = { open: ['dot', 'smile'], ok: ['arc', 'big'], rp: ['arc', 'smile'], rf: ['wink', 'smile'], pt: ['dot', 'small'], rej: ['sad', 'frown'], off: ['flat', 'flat'], lv: ['heart', 'big'], wow: ['wide', 'o'], lol: ['lol', 'big'], thx: ['arc', 'small'], wt: ['dot', 'flat'], sry: ['dot', 'wavy'], cry: ['cry', 'wail'] };
  function svg(kind) {
    const k = KINDS[kind] || KINDS.open, f = FACE[kind] || FACE.open, id = 'b' + kind;
    return `<svg viewBox="0 0 120 120" width="100%" height="100%" role="img" aria-hidden="true"><defs><linearGradient id="${id}" x1=".2" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="${B1}"/><stop offset="1" stop-color="${B2}"/></linearGradient></defs><ellipse cx="60" cy="110" rx="32" ry="4.5" fill="#102a5a" opacity=".12"/><path d="M60 14C86 12 106 32 105 62 104 90 86 106 60 106 34 106 16 90 15 62 14 32 34 16 60 14z" fill="url(#${id})"/><path d="M34 30q10-10 24-11" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".45"/>${E[f[0]]}${M[f[1]]}${X[kind] || ''}</svg>`;
  }
  function cfg(kind) { const s = (window.PUB && PUB.stk) || {}, c = s[kind] || {}, d = KINDS[kind] || KINDS.open; return { text: c.text || d.text, img: c.img || '/static/img/stk/' + kind + '.webp' }; }
  window.stkHtml = function (kind, sub) {
    const c = cfg(kind), k = KINDS[kind] || KINDS.open, lg = window.LANG && LANG() !== 'vi', own = lg || !!(((window.PUB && PUB.stk) || {})[kind] || {}).img;
    return `<div class="sp-stk2${lg ? ' lg' : ''}" data-k="${kind}" style="--stk:${k.c[1]}"><span class="sp-stk2-i">${c.img ? `<img src="${esc(c.img)}" alt="${esc(c.text)}">` : svg(kind)}</span>${own ? `<b>${esc(c.text)}</b>` : ''}${sub ? `<small class="tnum">${esc(sub)}</small>` : ''}</div>`;
  };
  window.stkKinds = KINDS; window.stkSvg = svg; window.stkCfg = cfg;
})();
