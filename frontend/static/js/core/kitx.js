function ckp(label, tone, icon) { return `<div class="ckp ${tone || ''}"><span>${icon ? ic(icon, 12) : ''}${esc(label)}</span></div>`; }
function trc(o) {
  const fr = o.frames || [], mine = fr.filter(x => !x.dim), sys = fr.filter(x => x.dim);
  const li = x => `<li class="${x.dim ? 'dim' : ''}"><span class="f">${esc(x.f)}</span>${x.m ? `<span class="m tnum">${esc(x.m)}</span>` : ''}</li>`;
  const ico = o.status === 'ok' ? 'check' : o.status === 'run' ? 'clock' : 'x';
  return `<div class="trc ${o.status || 'bad'} ${o.open ? 'open' : ''}"><button type="button" class="trc-h" onclick="this.parentNode.classList.toggle('open')" aria-expanded="${!!o.open}"><span class="trc-ic">${ic(ico, 14)}</span><span class="trc-t"><b>${esc(o.label || 'Thất bại')}:</b> ${esc(o.title || '')}</span><span class="trc-ch">${ic('chevD', 14)}</span></button>
  <div class="trc-b">${o.msg ? `<div class="trc-m">${esc(o.msg)}</div>` : ''}${mine.length ? `<ol>${mine.map(li).join('')}</ol>` : ''}${sys.length ? `<button type="button" class="trc-fold" onclick="const m=this.nextElementSibling;m.classList.toggle('on');this.textContent=m.classList.contains('on')?'Thu gọn':'${sys.length} bước hệ thống'">${sys.length} bước hệ thống</button><ol class="trc-more">${sys.map(li).join('')}</ol>` : ''}</div></div>`;
}
var kbd = k => `<span class="kbd">${esc(k)}</span>`;
function itm(icon, title, sub, click, right) { return `<div class="itm ${click ? 'clickable' : ''}" ${click ? `onclick="${click}"` : ''}><span class="itm-ic">${ic(icon, 15)}</span><div class="itm-b"><b>${esc(title)}</b>${sub ? `<span>${sub}</span>` : ''}</div>${right || ''}</div>`; }

function dsk(n) { return `<div class="dsk"><b></b>${Array.from({ length: n || 6 }, () => '<i></i>').join('')}</div>`; }
function drawerLoading(hdr, cls) { openDrawer(dwHdr(hdr) + `<div class="dw-body" style="display:block">${dsk(8)}</div>`); if (cls) document.getElementById('drawer').classList.add(...cls.split(' ')); }

const ACC_SEP = { '|': '|', ':': ':', '-': ' - ', space: ' ' };
function accSplit(a, cf) {
  const s = String(a).trim(), sep = (cf || window.ACCT || {}).sep || 'auto';
  if (/^https?:\/\//i.test(s)) return [s, ''];
  if (sep !== 'auto') { const t = ACC_SEP[sep] || '|', i = s.indexOf(t); return i > 0 ? [s.slice(0, i).trim(), s.slice(i + t.length).trim()] : [s, '']; }
  const i = s.indexOf('|'); if (i > 0) return [s.slice(0, i), s.slice(i + 1)];
  const j = s.indexOf(':'); if (j > 0 && /@/.test(s.slice(0, j))) return [s.slice(0, j), s.slice(j + 1)];
  return [s, ''];
}
function accCp(el) { copyTxt(el.dataset.v); }
function accTbl(list, cf) {
  cf = cf || window.ACCT || { sep: 'auto', c1: 'Tài khoản', c2: 'Mật khẩu', link: true };
  const rows = (list || []).map(x => accSplit(x, cf)), two = rows.some(r => r[1]);
  const isU = v => cf.link !== false && /^https?:\/\//i.test(v), lbl = v => isU(v) ? v.replace(/^https?:\/\//i, '') : v;
  const lng = rows.some(r => (r[0] || '').length > 30 || (r[1] || '').length > 22), T = lng ? 'acct acct-st' : 'acct';
  const cell = (v, l) => `<td class="acct-c"${l ? ` data-l="${esc(l)}"` : ''} data-v="${esc(v)}" onclick="accCp(this)" data-tip="Bấm để sao chép"><code>${esc(lbl(v))}</code></td>`;
  const opn = v => isU(v) ? `<a class="icon-btn" href="${esc(v)}" target="_blank" rel="noopener noreferrer" aria-label="Mở liên kết" data-tip="Mở liên kết">${ic('link', 13)}</a>` : '';
  if (!two) return `<table class="${T}"><tbody>${rows.map(r => `<tr>${cell(r[0])}<td class="acct-a">${opn(r[0])}<button class="icon-btn" data-v="${esc(r[0])}" onclick="accCp(this)" aria-label="Sao chép">${ic('copy', 13)}</button></td></tr>`).join('')}</tbody></table>`;
  return `<table class="${T}"><thead><tr><th>${esc(cf.c1)}</th><th>${esc(cf.c2)}</th><th></th></tr></thead><tbody>${rows.map(r => `<tr>${cell(r[0], cf.c1)}${cell(r[1], cf.c2)}<td class="acct-a">${opn(r[0])}<button class="icon-btn" data-v="${esc(r[0] + '|' + r[1])}" onclick="accCp(this)" aria-label="Sao chép cả dòng" data-tip="Sao chép cả dòng">${ic('copy', 13)}</button></td></tr>`).join('')}</tbody></table>`;
}
