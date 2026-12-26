(function () {
  const TABS = [['gia', 'Theo sản phẩm', 'layers'], ['nguon', 'Theo mã nguồn', 'truck'], ['tay', 'Kho thủ công', 'upload'], ['so', 'Sổ tài khoản', 'book-open']];
  const GRP = { cmp: ['gia', 'nguon'], led: ['tay', 'so'] };
  const K = { tab: 'gia', grp: 'cmp', multi: false, vol: false, sort: 'margin', sid: 0, items: {}, sig: {}, all: null, chg: [], q: '', lim: 80, ledger: { rows: [], total: 0, all: 0, stock: 0, n_api: 0, n_manual: 0 }, lk: 'api', lq: '', lst: '', lpage: 1, up: { pid: 0, origin: '', cost: '', lines: '' }, near: 3, recent: [], stockView: false };
  try { K.stockView = localStorage.getItem('kh_stock') === '1'; } catch (e) { }
  window.KHO = K;
  const dtf = t => { if (!t) return ''; const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return p(d.getDate()) + '/' + p(d.getMonth() + 1) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); };
  const sw = (on, fn, label) => `<span class="switch ${on ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!on}" aria-label="${label}" onclick="${fn}" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();${fn}}"></span>`;
  const near = (pull, seq) => seq - pull < K.near;
  const LC = new Map();
  const lg = name => { const k = name || ''; let v = LC.get(k); if (v === undefined) { v = lg0(k); if (LC.size > 3000) LC.clear(); LC.set(k, v); } return v; };
  const lg0 = name => {
    const pf = typeof pfOf === 'function' ? pfOf({ name: name || '' }) : null, real = pf && (pf.icon || pf.src || pf.d);
    const h = typeof catHue === 'function' ? catHue(name || '') : 220;
    return `<span class="kh-lg ${real ? '' : 'ltr'}" style="--h:${h}">${real ? pfLogo(pf, 22) : esc(String(name || '?').trim().charAt(0).toUpperCase())}</span>`;
  };
  window.khLg = lg;
  const pill = (t, c, tip) => `<span class="kh-pill ${c || ''}" ${tip ? `data-tip="${esc(tip)}"` : ''}>${t}</span>`;
  const delta = (it, seq) => {
    if (it.prev_cost === it.cost || !near(it.cost_pull, seq || it.pull_seq || 0)) return '';
    const up = it.cost > it.prev_cost, ago = (seq || it.pull_seq || 0) - it.cost_pull;
    return `<span class="kh-d ${up ? 'up' : 'dn'}" data-tip="${fmt(it.prev_cost)} sang ${fmt(it.cost)}, ${ago ? ago + ' lượt trước' : 'lượt vừa kéo'}">${up ? '↑' : '↓'}</span>`;
  };
  const stk = it => `<span class="tnum ${it.stock <= 0 ? 'kh-zero' : ''}">${it.stock}</span>`;
  const spark = (v, w, h) => {
    if (!v || v.length < 2) return '<span class="muted">—</span>';
    const mn = Math.min(...v), mx = Math.max(...v), r = mx - mn || 1, pts = v.map((y, i) => (i * (w - 2) / (v.length - 1) + 1).toFixed(1) + ',' + (h - 2 - (y - mn) * (h - 4) / r).toFixed(1)).join(' ');
    const lx = (v.length - 1) * (w - 2) / (v.length - 1) + 1, ly = h - 2 - (v[v.length - 1] - mn) * (h - 4) / r;
    return `<svg class="kh-sp ${v[v.length - 1] > v[0] ? 'up' : v[v.length - 1] < v[0] ? 'dn' : ''}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><polygon points="1,${h - 1} ${pts} ${lx.toFixed(1)},${h - 1}" fill="currentColor" opacity=".1"/><polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="2" fill="currentColor"/></svg>`;
  };
  const rgTip = v => v && v.length > 1 ? `data-tip="${'Thấp nhất ' + fmt(Math.min(...v)) + ', cao nhất ' + fmt(Math.max(...v)) + ' (' + v.length + ' lần đổi giá)'}"` : '';

  const F5 = {};
  const fl5 = (id, k) => { const f = F5[id + k]; if (!f) return ''; const e = Date.now() - f.t; if (e > 5000) { delete F5[id + k]; return ''; } return ` fl5 fl5-${f.d}" style="animation-delay:-${e}ms`; };
  function flash5(o, n) {
    if (!o) return; const m = {}; o.forEach(x => m[x.id] = x); let any = false;
    n.forEach(x => { const a = m[x.id]; if (!a) return; if (a.cost !== x.cost) { F5[x.id + 'c'] = { t: Date.now(), d: x.cost > a.cost ? 'up' : 'dn' }; any = true; } if (a.stock !== x.stock) { F5[x.id + 's'] = { t: Date.now(), d: x.stock > a.stock ? 'dn' : 'up' }; any = true; } });
    if (any) setTimeout(() => { if (window.khRerender) khRerender(); }, 5100);
  }
  const hm = t => { const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())} ${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`; };
  const rgPop = () => { let e = document.getElementById('khPop'); if (!e) { document.body.insertAdjacentHTML('beforeend', '<div id="khPop" class="kh-pop" hidden></div>'); e = document.getElementById('khPop'); } return e; };
  document.addEventListener('mousemove', ev => {
    const c = ev.target.closest && ev.target.closest('[data-sp]'); const p = document.getElementById('khPop');
    if (!c) { if (p && !p.hidden) p.hidden = true; return; }
    const it = (K.all || []).find(x => x.id === +c.dataset.sp), v = it && it.spark; const e = rgPop();
    if (!v || v.length < 2) { e.innerHTML = '<span class="muted">Chưa có lần đổi giá nào</span>'; }
    else {
      const sv = c.querySelector('svg'), r = sv.getBoundingClientRect(), k = Math.max(0, Math.min(v.length - 1, Math.round((ev.clientX - r.left - 1) / (r.width - 2) * (v.length - 1))));
      const mn = Math.min(...v), mx = Math.max(...v), d = k ? v[k] - v[k - 1] : 0;
      e.innerHTML = `<b class="tnum">${fmt(v[k])}</b><span class="${d > 0 ? 'kp-up' : d < 0 ? 'kp-dn' : 'muted'} tnum">${k ? (d > 0 ? '+' : d < 0 ? '-' : '') + fmt(Math.abs(d)) : 'Mốc đầu'}</span><small class="muted tnum">Thấp ${fmt(mn)}, cao ${fmt(mx)}, biên độ ${fmt(mx - mn)}</small><small class="muted">Bấm để xem từng lần đổi</small>`;
    }
    e.hidden = false; const w = e.offsetWidth, h = e.offsetHeight; e.style.left = Math.min(innerWidth - w - 8, ev.clientX + 14) + 'px'; e.style.top = Math.min(innerHeight - h - 8, ev.clientY + 16) + 'px';
  });
  window.khHist = async function (id) {
    const p = document.getElementById('khPop'); if (p) p.hidden = true;
    let d; try { d = await API.get('/api/admin/items/' + id + '/history'); } catch (e) { toast(e.message, 1); return; }
    const ch = d.changes.slice().reverse(), pts = ch.length ? [ch[0].old_cost].concat(ch.map(x => x.new_cost)) : [d.item.cost];
    const W = 520, H = 260, pl = 8, pr = 8, pt = 14, pb = 14, mn = Math.min(...pts), mx = Math.max(...pts), rg = mx - mn || 1, n = pts.length;
    const X = i => pl + (n === 1 ? (W - pl - pr) / 2 : i * (W - pl - pr) / (n - 1)), Y = v => pt + (H - pt - pb) * (1 - (v - mn) / rg);
    const line = pts.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' '), last = pts[n - 1] > pts[0] ? 'up' : pts[n - 1] < pts[0] ? 'dn' : '';
    const svg = `<svg class="kh-big ${last}" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="Biên độ giá"><line x1="${pl}" x2="${W - pr}" y1="${Y(mx)}" y2="${Y(mx)}" class="g"/><line x1="${pl}" x2="${W - pr}" y1="${Y(mn)}" y2="${Y(mn)}" class="g"/><polyline points="${line}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>${pts.map((v, i) => `<circle cx="${X(i).toFixed(1)}" cy="${Y(v).toFixed(1)}" r="${i === n - 1 ? 3.5 : 2.5}" fill="currentColor"><title>${fmt(v)}</title></circle>`).join('')}<text x="${pl}" y="${Y(mx) - 4}" class="t">${fmt(mx)}</text><text x="${pl}" y="${Y(mn) + 11}" class="t">${fmt(mn)}</text></svg>`;
    const rows = d.changes.map(x => { const df = x.new_cost - x.old_cost; return `<tr><td class="tnum">${hm(x.at)}</td><td class="num tnum">${fmt(x.old_cost)}</td><td class="num tnum">${fmt(x.new_cost)}</td><td class="num tnum ${df > 0 ? 'kp-up' : 'kp-dn'}">${df > 0 ? '+' : '-'}${fmt(Math.abs(df))}</td></tr>`; }).join('');
    openDrawer(dwHdr(`${ic('tags', 15)}<span class="ellip">${esc(d.item.title)}</span><span class="muted">${esc(d.item.sup_name)}</span>`) + `<div class="dw-body kh-hist"><div class="kh-hl">${rows ? `<table class="kh-ht"><thead><tr><th>Thời điểm</th><th class="num">Giá cũ</th><th class="num">Giá mới</th><th class="num">Chênh</th></tr></thead><tbody>${rows}</tbody></table>` : '<div class="muted" style="padding:16px 0">Giá chưa đổi lần nào</div>'}</div><div class="kh-hr"><div class="kh-hs"><div><small>Hiện tại</small><b class="tnum">${fmt(d.item.cost)}</b></div><div><small>Thấp nhất</small><b class="tnum">${fmt(mn)}</b></div><div><small>Cao nhất</small><b class="tnum">${fmt(mx)}</b></div><div><small>Biên độ</small><b class="tnum">${fmt(mx - mn)}</b></div><div><small>Số lần đổi</small><b class="tnum">${d.changes.length}</b></div></div>${svg}</div></div>`); { const dr = document.getElementById('drawer'); if (dr) dr.classList.add('kh-hd'); }
  };

  const SK = { 'Sản phẩm': 'title', 'Nguồn': 'sup_name', 'Vốn': 'cost', 'Tồn': 'stock', 'Trong cửa hàng': 'product_name', 'Biên độ giá': 'rg' };
  K.sk = ''; K.sd = 1;
  TSORT.hooks.push({ match: t => t.classList.contains('kh-tn'), run: (txt, dir, t) => { const nm = txt.replace(/\s*\d+$/, ''), k = SK[nm]; if (!k) return false; K.sk = k === 'rg' ? '_rg' : k; K.sd = dir; if (k === 'rg') (K.all || []).forEach(i => { const v = i.spark || []; i._rg = v.length ? Math.max(...v) - Math.min(...v) : 0; }); rerender(); const th = [...document.querySelectorAll('.kh-tn thead th')].find(h => h.textContent.trim().replace(/\s*\d+$/, '') === nm); if (th) tsortMark(th.closest('table'), th.cellIndex, dir); return true; } });
  const sibs = i => (K.all || []).filter(x => x.present && (i.product_id ? x.product_id === i.product_id : !x.product_id && x.title.toLowerCase() === i.title.toLowerCase()));
  window.khCmp = async function (id) {
    const it = (K.all || []).find(x => x.id === id); if (!it) return; const L = sibs(it).slice(0, 8);
    const p = document.getElementById('khPop'); if (p) p.hidden = true;
    let R; try { R = await Promise.all(L.map(x => API.get('/api/admin/items/' + x.id + '/history'))); } catch (e) { toast(e.message, 1); return; }
    const PAL = ['#3b5bdb', '#0e9f6e', '#d97706', '#9333ea', '#0891b2', '#dc2626', '#64748b', '#be185d'], now = Math.floor(Date.now() / 1000);
    const S = R.map((d, k) => { const ch = d.changes.slice().reverse(); return { name: d.item.sup_name, cost: d.item.cost, c: PAL[k], ch, pts: ch.map(x => [x.at, x.new_cost]), start: ch.length ? ch[0].old_cost : d.item.cost }; });
    const t0 = Math.min(now - 3600, ...S.map(s => s.ch.length ? s.ch[0].at : now)), all = S.flatMap(s => [s.start, ...s.pts.map(q => q[1])]), mn = Math.min(...all), mx = Math.max(...all), rg = mx - mn || 1;
    const W = 520, H = 280, pl = 8, pr = 8, pt = 14, pb = 18, X = t => pl + (t - t0) / (now - t0 || 1) * (W - pl - pr), Y = v => pt + (H - pt - pb) * (1 - (v - mn) / rg);
    const path = s => { let d = `M${X(t0).toFixed(1)},${Y(s.start).toFixed(1)}`, cur = s.start; s.pts.forEach(([t, v]) => { d += ` L${X(t).toFixed(1)},${Y(cur).toFixed(1)} L${X(t).toFixed(1)},${Y(v).toFixed(1)}`; cur = v; }); return d + ` L${X(now).toFixed(1)},${Y(cur).toFixed(1)}`; };
    const svg = `<svg class="kh-big" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="So sánh giá các nguồn"><line x1="${pl}" x2="${W - pr}" y1="${Y(mx)}" y2="${Y(mx)}" class="g"/><line x1="${pl}" x2="${W - pr}" y1="${Y(mn)}" y2="${Y(mn)}" class="g"/>${S.map(s => `<path d="${path(s)}" fill="none" stroke="${s.c}" stroke-width="1.6" stroke-linejoin="round"/><circle cx="${X(now).toFixed(1)}" cy="${Y(s.cost).toFixed(1)}" r="3" fill="${s.c}"/>`).join('')}<text x="${pl}" y="${Y(mx) - 4}" class="t">${fmt(mx)}</text><text x="${pl}" y="${Y(mn) - 4}" class="t">${fmt(mn)}</text><text x="${pl}" y="${H - 3}" class="t">${hm(t0).slice(9, 14)} ${hm(t0).slice(0, 5)}</text><text x="${W - pr}" y="${H - 3}" text-anchor="end" class="t">Bây giờ</text></svg>`;
    const best = Math.min(...S.map(s => s.cost));
    const rows = S.map(s => { const v = [s.start, ...s.pts.map(q => q[1])]; return `<tr><td><span class="kh-dot" style="background:${s.c}"></span>${esc(s.name)}</td><td class="num tnum ${s.cost === best ? 'kp-dn' : ''}">${fmt(s.cost)}</td><td class="num tnum">${fmt(Math.min(...v))}</td><td class="num tnum">${fmt(Math.max(...v))}</td><td class="num tnum">${s.pts.length}</td></tr>`; }).join('');
    openDrawer(dwHdr(`${ic('trending-up', 15)}<span class="ellip">${esc(it.product_name || it.title)}</span><span class="muted">${S.length} nguồn</span>`) + `<div class="dw-body kh-hist"><div class="kh-hl"><table class="kh-ht"><thead><tr><th>Nguồn</th><th class="num">Hiện tại</th><th class="num">Thấp</th><th class="num">Cao</th><th class="num">Lần đổi</th></tr></thead><tbody>${rows}</tbody></table></div><div class="kh-hr">${svg}</div></div>`); const dr = document.getElementById('drawer'); if (dr) dr.classList.add('kh-hd');
  };
  const sigOf = l => l.length + ':' + l.map(x => x.id + '.' + x.use + '.' + x.cost + '.' + x.stock).join(',');

  window.supPop = function () { pTab(window.P_TAB && P_TAB !== 'my' ? 'my' : 'cmp'); };
  window.khMount = function () {
    const host = document.getElementById('pKho'); if (!host || document.getElementById('khRoot')) return;
    host.insertAdjacentHTML('beforeend', `<div class="kh-card" id="khRoot"><div class="kh-hd2"><div class="utabs kh-tabs" id="khTabs"></div><div class="kh-chips" id="khChips"></div><div class="kh-tools adm-tools" id="khTools"></div></div><div class="kh-body" id="khBody"></div></div>`);
    draw(); refresh();
  };
  function count(k) {
    if (k === 'nguon') return SUPS.filter(s => s.kind !== 'local').length;
    if (k === 'gia') return K.all ? K.all.length : '';
    if (k === 'so') return K.ledger.n_api + K.ledger.n_manual || '';
    return '';
  }
  function tabs() {
    $('#khTabs').innerHTML = TABS.filter(t => GRP[K.grp].includes(t[0])).map(([k, l, i]) => { return `<button type="button" role="tab" class="${K.tab === k ? 'on' : ''}" onclick="khTab('${k}')">${ic(i, 14)}<span>${l}</span></button>`; }).join('');
  }
  window.supOnly = async function (id) {
    let p; try { p = await API.get(`/api/admin/suppliers/${id}/only`); } catch (e) { toast(e.message, 1); return; }
    const CP = window.CP, nm = l => l.map(x => `<span data-noi18n>${esc(x)}</span>`).join(', '), sec = (i, c, t, l) => l.length ? `<section class="on-s"><h4 class="${c}">${ic(i, 16)}<span>${t}</span><b class="tnum">${l.length}</b></h4><p>${nm(l)}</p></section>` : '', live = p.drop.filter(x => !x.hid), old = p.drop.length - live.length;
    const m = CP.modal('mk-md on-m', `${CP.mhdr(`Chỉ giữ <span data-noi18n>${esc(p.keep.name)}</span>`)}<div class="mk-mb">${sec('trash-2', 'bad', 'Xóa nguồn', p.suppliers.map(s => s.name))}${sec('trash-2', 'bad', 'Xóa sản phẩm', live.map(x => x.name))}${sec('unlink', 'wa', 'Gỡ món gắn nhầm', p.wrong.map(x => `${x.title} khỏi ${x.name}`))}${sec('pen-line', 'bl', 'Đổi tên cho gọn', p.rename.map(x => `${x.old} thành ${x.name}`))}${sec('link', 'ok', 'Gắn vào sản phẩm', p.join.map(x => `${x.title} vào ${x.name}`))}${sec('plus', 'ok', 'Tạo sản phẩm mới', p.make.map(x => x.name))}${sec('package', 'wa', 'Thôi lấy hàng ở Kho riêng', p.local)}<p class="mk-h">${old ? `Dọn luôn ${old} sản phẩm đã xóa trước đây. ` : ''}${p.money ? `Các nguồn bị xóa còn ${fmt(p.money)} trong ví. ` : ''}Có bản lưu trước khi xóa.</p></div><div class="cp-mf"><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><span class="cp-fill"></span><button type="button" class="btn btn-primary" id="onOk">${ic('check', 16)}<span>Xóa và chỉ giữ nguồn này</span></button></div>`), b = m.q('#onOk');
    b.onclick = async () => { b.disabled = true; try { const r = await API.post(`/api/admin/suppliers/${id}/only`); m.close(true); toast(`Đã bỏ ${r.suppliers} nguồn và ${r.drop} sản phẩm`); await Promise.all([loadSuppliers(), loadProducts()]); K.sid = id; draw(); refresh(); } catch (e) { b.disabled = false; toast(e.message, 1); } };
  };
  window.khGroup = function (g) { K.grp = g; if (!GRP[g].includes(K.tab)) K.tab = GRP[g][0]; K.q = ''; K.lim = 80; if (!$('#khRoot')) khMount(); draw(); refresh(); };
  window.khTab = function (k) { K.tab = k; K.grp = GRP.cmp.includes(k) ? 'cmp' : 'led'; K.q = ''; K.lim = 80; draw(); refresh(); if (window.renderRail) renderRail(); };
  window.khCur = () => K.tab; window.KHT = TABS;
  function chipsHtml() {
    const L = SUPS.filter(s => s.kind !== 'local');
    return `<button type="button" class="kh-chip ${!K.sid ? 'on' : ''}" onclick="khSrc(0)">Tất cả</button>` + L.map(s => `<button type="button" class="kh-chip ${s.id === K.sid ? 'on' : ''}" onclick="khSrc(${s.id})">${esc(s.name)}${s.status === 'err' && s.enabled ? pill('Lỗi', 'bad', s.last_error || 'Lỗi kết nối') : !s.enabled ? pill('Tắt') : ''}</button>`).join('');
  }
  function actsHtml() {
    const s = SUPS.find(x => x.id === K.sid);
    return `<div class="kh-ra">${s ? `<span class="kh-on">${sw(s.enabled, `khEnable(${s.id},${s.enabled ? 0 : 1})`, 'Bật nguồn')}</span>` : ''}<span class="c-dd kh-rd" id="cfg_route" data-tip="Khi sản phẩm có nhiều nguồn"></span><button type="button" class="btn kh-b ok" onclick="khAll(true)">${ic('check', 14)}Lấy hết</button><button type="button" class="btn kh-b bad" onclick="khAll(false)">${ic('x', 14)}Bỏ hết</button>${s ? `<button type="button" class="btn kh-b ac" onclick="openSup(${s.id})">${ic('edit', 14)}Sửa</button><button type="button" class="btn kh-b bad" onclick="supOnly(${s.id})">${ic('circle-check', 14)}Chỉ giữ nguồn này</button><button type="button" class="btn kh-b bad" onclick="supDel(${s.id})">${ic('trash-2', 14)}Xóa</button>` : ''}</div>`;
  }
  function paintChips() { const c = $('#khChips'); if (c) { c.innerHTML = ''; c.hidden = true; } }
  const tg = (on, fn, lbl) => `<button type="button" class="kh-tg ${on ? 'on' : ''}" aria-pressed="${!!on}" onclick="${fn}">${lbl}</button>`;
  function supDd() {
    const L = SUPS.filter(s => s.kind !== 'local'); if (!$('#khSupDd')) return;
    ddInit('khSupDd', [{ value: '0', label: 'Tất cả nguồn' }].concat(L.map(s => ({ value: String(s.id), label: s.name + (s.status === 'err' && s.enabled ? ' (lỗi)' : !s.enabled ? ' (tắt)' : '') }))), String(K.sid), v => khSrc(+v)); DD.khSupDd.filter = false; ddRender('khSupDd');
  }
  function sortDd() {
    if (!$('#khSortDd')) return;
    ddInit('khSortDd', [{ value: 'margin', label: 'Biên lợi nhuận cao nhất' }, { value: 'cost', label: 'Giá nhập thấp nhất' }, { value: 'chg', label: 'Đổi giá nhiều nhất' }], K.sort, v => { K.sort = v; rerender(); }); DD.khSortDd.filter = false; ddRender('khSortDd');
  }
  function tools() {
    const t = K.tab, T = $('#khTools');
    const q = t === 'tay' ? '' : `<input id="khQ" class="inp-mini" type="text" placeholder="${t === 'so' ? 'Tìm tài khoản, khách, đơn' : t === 'gia' ? 'Tìm sản phẩm, mã, nguồn' : 'Tìm tên, mã, nguồn'}" value="${esc(t === 'so' ? K.lq : K.q)}" oninput="khSearch(this.value)">`;
    const add = `<span class="c-dd kh-sd" id="khSupDd"></span><button type="button" class="btn btn-primary btn-sm" onclick="openSup(0)">${ic('plus', 14)}Thêm nguồn</button>`;
    if (t === 'gia') T.innerHTML = q + tg(K.multi, 'khFlag(\'multi\')', 'Nhiều nguồn') + tg(K.vol, 'khFlag(\'vol\')', 'Biến động mạnh') + '<span class="c-dd kh-sd" id="khSortDd"></span><div class="kh-ra">' + add + '</div>';
    else if (t === 'nguon') T.innerHTML = q + '<div class="kh-ra">' + add + actsHtml() + '</div>';
    else T.innerHTML = q;
  }
  window.khFlag = function (k) { K[k] = !K[k]; tools(); sortDd(); supDd(); rerender(); };
  function draw() {
    if (!$('#khRoot')) return;
    tabs(); paintChips(); tools(); supDd(); sortDd();
    const f = { nguon: vNguon, gia: vGia, tay: vTay, so: vSo }[K.tab]; $('#khBody').innerHTML = f();
    if (K.tab === 'tay') initUp(); if (K.tab === 'nguon') initRoute();
  }
  window.khRerender = () => { if (document.getElementById('khBody')) rerender(); };
  function rerender() { const b = $('#khBody'); if (!b) return; const w = b.querySelector('.kh-tw'), sc = w ? w.scrollTop : 0; const f = { nguon: vNguon, gia: vGia, so: vSo }[K.tab]; if (!f) return; b.innerHTML = f(); const n = b.querySelector('.kh-tw'); if (n && sc) { n.scrollTop = sc; requestAnimationFrame(() => { const m = $('#khBody .kh-tw'); if (m && Math.abs(m.scrollTop - sc) > 2) m.scrollTop = sc; }); } if (K.tab === 'nguon') paintChips(); tabs(); }
  function initRoute() {
    if (!$('#cfg_route') || typeof DR === 'undefined' || !DR.pricing) return;
    ddInit('cfg_route', [{ value: 'priority', label: 'Theo thứ tự' }, { value: 'cheapest', label: 'Rẻ nhất' }, { value: 'trusted', label: 'Uy tín nhất' }], DR.pricing.routing, v => { DR.pricing.routing = v; cfgChanged('pricing'); }); DD.cfg_route.filter = false; ddRender('cfg_route');
  }

  async function refresh(silent) {
    const t = K.tab; let ch = !silent;
    try {
      if (t === 'nguon' || t === 'gia') {
        const ssg = JSON.stringify(SUPS.map(x => [x.id, x.enabled, x.status, x.n_items])); await loadSuppliers(); if (JSON.stringify(SUPS.map(x => [x.id, x.enabled, x.status, x.n_items])) !== ssg) ch = true; if (K.sid && !SUPS.some(s => s.id === K.sid)) K.sid = 0;
        const a = await API.get('/api/admin/items'), sg = sigOf(a.items); if (K.sig.g !== sg) { ch = true; K.sig.g = sg; if (silent) flash5(K.all, a.items); K.all = a.items; }
      } else if (t === 'gia') {
        const [a, c] = await Promise.all([API.get('/api/admin/items'), API.get('/api/admin/changes?limit=30')]), sg = sigOf(a.items);
        const was = K.sig.g; K.sig.g = sg; K.chg = c.changes; if (was !== sg) { ch = true; const old = K.all; K.all = a.items; if (silent && old) { markFlash(old, a.items); flash5(old, a.items); } }
      } else if (t === 'so') await loadLedger();
      else if (t === 'tay') { if (!PRODUCTS.length) await loadProducts(); await loadSuppliers(); const d = await API.get('/api/admin/ledger?' + qs({ kind: 'manual', state: 'stock', size: 12 })); K.recent = d.rows; }
    } catch (e) { if (!silent) toast(e.message, 1); return; }
    if (K.tab === t && $('#khRoot') && (ch || t === 'tay')) { if (t === 'tay') { tabs(); const r = $('#khRec'); if (r) r.innerHTML = recHtml(); } else rerender(); }
  }
  let FL = {};
  function markFlash(o, n) { const m = {}; o.forEach(x => m[x.id] = x.cost); FL = {}; n.forEach(x => { if (m[x.id] !== undefined && m[x.id] !== x.cost) FL[x.product_id || x.id] = x.cost > m[x.id] ? 'up' : 'dn'; }); }
  window.khLive = async function () { await refresh(true); FL = {}; };
  async function loadLedger(append) {
    const d = await API.get('/api/admin/ledger?' + qs({ q: K.lq, state: K.lk === 'manual' ? K.lst : '', kind: K.lk, page: K.lpage, size: 40 }));
    if (append) d.rows = K.ledger.rows.concat(d.rows); K.ledger = d;
  }

  let st = 0;
  window.khSearch = function (v) {
    if (K.tab === 'so') { K.lq = v; K.lpage = 1; clearTimeout(st); st = setTimeout(async () => { try { await loadLedger(); rerender(); } catch (e) { toast(e.message, 1); } }, 220); return; }
    K.q = v; K.lim = 80; clearTimeout(st); st = setTimeout(rerender, 90);
  };

  const rowsOf = () => (K.all || []).filter(i => i.present && (!K.sid || i.supplier_id === K.sid));
  const rowN = (i, one) => `<tr data-id="${i.id}"><td data-t><div class="kh-pc">${lg(i.title)}<div class="kh-pt"><span class="ellip" data-tip="${esc(i.title)}">${esc(i.title)}</span><small class="muted tnum ellip">${esc(i.code)}</small></div></div></td>${one ? '' : `<td data-l="Nguồn" class="ellip"><span>${esc(i.sup_name)}</span></td>`}<td data-l="Vốn" class="num tnum${fl5(i.id, 'c')}"><span>${delta(i, i.pull_seq)}${fmt(i.cost)}</span></td><td data-l="Biên độ giá" class="kh-rg"><div class="kh-rgw"><span class="kh-rgi" data-sp="${i.id}" onclick="khHist(${i.id})">${spark(i.spark, 84, 24)}</span>${sibs(i).length > 1 ? `<button type="button" class="icon-btn kh-cmp" onclick="khCmp(${i.id})" data-tip="So sánh giá giữa các nguồn" aria-label="So sánh giá giữa các nguồn">${ic('trending-up', 14)}</button>` : ''}</div></td><td data-l="Tồn" class="num${fl5(i.id, 's')}"><span>${stk(i)}</span></td><td data-l="Trong cửa hàng" class="ellip"><span>${i.product_name ? esc(i.product_name) : '<span class="muted">Chưa lấy</span>'}</span></td><td data-k class="act">${sw(i.use, `khUse(${i.id},${i.use ? 0 : 1})`, 'Lấy về')}</td></tr>`;
  function listN() { const all = rowsOf(); let l = K.all ? filterRows(all, K.q, ['title', 'code', 'product_name', 'sup_name'], {}) : []; if (K.sk) { const k = K.sk, d = K.sd; l = l.slice().sort((a, b) => (typeof a[k] === 'string' ? (a[k] || '').localeCompare(b[k] || '', 'vi') : ((a[k] ?? 0) - (b[k] ?? 0))) * d); } return l; }
  function vNguon() {
    const L = SUPS.filter(s => s.kind !== 'local');
    const chips = '';
    const s = SUPS.find(x => x.id === K.sid), all = rowsOf(); let l = K.all ? filterRows(all, K.q, ['title', 'code', 'product_name', 'sup_name'], {}) : []; if (K.sk) { const k = K.sk, d = K.sd; l = l.slice().sort((a, b) => (typeof a[k] === 'string' ? (a[k] || '').localeCompare(b[k] || '', 'vi') : ((a[k] ?? 0) - (b[k] ?? 0))) * d); }
    const one = !!s;
    const head = '';
    const cols = one ? 6 : 7;
    const body = !K.all ? `<tr><td colspan="${cols}"><div class="empty">Đang tải</div></td></tr>` : l.length ? l.slice(0, K.lim).map(i => rowN(i, one)).join('') : `<tr><td colspan="${cols}"><div class="empty">Không có mã hàng</div></td></tr>`;
    return `<div class="kh-main"><div class="tbl-wrap kh-tw"><table class="kh-t kh-tn ${one ? 'one' : 'all'}"><thead><tr><th>Sản phẩm <span class="th-n tnum">${fmtN(all.length)}</span></th>${one ? '' : '<th>Nguồn</th>'}<th class="num">Vốn</th><th>Biên độ giá</th><th class="num">Tồn</th><th>Trong cửa hàng</th><th class="act"><span data-tip="Bật: đưa mã vào tab Sản phẩm. Khác với nút Hiện ở tab Sản phẩm.">Lấy về</span></th></tr></thead><tbody>${body}</tbody></table></div></div>`;
  }
  window.khSrc = function (id) { K.sid = id; K.q = ''; K.lim = 80; draw(); };
  window.khEnable = async function (id, on) {
    const s = SUPS.find(x => x.id === id); if (!s) return; const was = s.enabled; s.enabled = on ? 1 : 0; rerender();
    try { await API.put('/api/admin/suppliers/' + id, { enabled: !!on }); loadSuppliers().then(() => { if (typeof updateSupChips === 'function') updateSupChips(); }).catch(() => { }); }
    catch (e) { s.enabled = was; rerender(); toast(e.message, 1); }
  };
  window.khUse = async function (iid, on) {
    const it = (K.all || []).find(i => i.id === iid); if (!it) return;
    const was = it.use; it.use = on ? 1 : 0; paintRow(iid, it);
    try { await API.post('/api/admin/items/' + iid + '/use', { on: !!on }); K.sig.g = ''; } catch (e) { it.use = was; paintRow(iid, it); toast(e.message, 1); }
  };
  function paintRow(iid, it) {
    const tr = document.querySelector(`.kh-tn tr[data-id="${iid}"]`); if (!tr) return;
    const s = tr.querySelector('.switch'); if (s) { s.classList.toggle('on', !!it.use); s.setAttribute('aria-checked', !!it.use); s.setAttribute('onclick', `khUse(${iid},${it.use ? 0 : 1})`); }
  }
  window.khAll = function (on) {
    const l = filterRows(rowsOf(), K.q, ['title', 'code', 'product_name', 'sup_name'], {}).filter(i => !!i.use !== !!on);
    if (!l.length) { toast('Không có mã nào cần đổi'); return; }
    confirmBox({ title: (on ? 'Lấy về ' : 'Bỏ ') + l.length + ' mã hàng', body: on ? 'Các mã đang lọc sẽ vào tab Sản phẩm.' : 'Sản phẩm không còn nguồn nào và chưa có đơn sẽ bị xóa; đã có đơn thì được lưu trữ.', ok: on ? 'Lấy về' : 'Bỏ', danger: !on, onOk: async () => {
      l.forEach(i => { i.use = on ? 1 : 0; }); rerender();
      const by = {}; l.forEach(i => (by[i.supplier_id] = by[i.supplier_id] || []).push(i.id));
      try { await Promise.all(Object.entries(by).map(([sid, ids]) => API.post('/api/admin/suppliers/' + sid + '/items/use', { ids, on: !!on }))); K.sig.g = ''; } catch (e) { toast(e.message, 1); refresh(); }
    } });
  };

  window.khStock = function (on) { K.stockView = !!on; try { localStorage.setItem('kh_stock', on ? '1' : '0'); } catch (e) { } rerender(); };
  function groups() {
    const l = K.all ? (K.q ? filterRows(K.all, K.q, ['title', 'code', 'product_name', 'sup_name'], {}) : K.all) : [], G = {};
    l.forEach(i => { const k = i.product_id ? 'p' + i.product_id : 't' + i.title.toLowerCase(); (G[k] = G[k] || { id: i.product_id || i.id, name: i.product_name || i.title, rows: [] }).rows.push(i); });
    Object.values(G).forEach(g => { g.rows.sort((a, b) => (b.stock > 0) - (a.stock > 0) || a.cost - b.cost); const live = g.rows.filter(x => x.stock > 0); g.best = live[0] || g.rows[0]; g.min = live.length ? live[0].cost : Infinity; g.stock = g.rows.reduce((n, x) => n + Math.max(0, x.stock), 0); });
    return { list: Object.values(G).sort((a, b) => a.name.localeCompare(b.name, 'vi')), n: l.length };
  }
  const sellOf = (g, cost, cat) => { try { const pr = window.PRODUCTS && g.pid ? PRODUCTS.find(x => x.id === g.pid) : null; return calcPrice(pr ? { ...pr, cost } : { cost, cat }) || 0; } catch (e) { return 0; } };
  const pct1 = n => { const a = Math.abs(n); return (a < 10 ? a.toFixed(1) : String(Math.round(a))).replace('.', ','); };
  const kf = n => n >= 1e6 ? (n / 1e6).toFixed(1).replace('.0', '').replace('.', ',') + 'tr' : Math.round(n / 1000) + 'k';
  function cmpRows() {
    const G = groups(); let L = G.list.map(g => {
      g.pid = g.rows[0].product_id || 0; g.key = g.pid ? 'p' + g.pid : 't' + g.id;
      const b = g.best, max = Math.max(...g.rows.map(x => x.cost)), sell = sellOf(g, b.cost, b.cat), profit = sell - b.cost, mg = sell ? profit * 100 / sell : 0;
      const sp = b.spark || [], ch = Math.max(0, sp.length - 1), lastp = b.prev_cost && b.prev_cost !== b.cost ? (b.cost - b.prev_cost) * 100 / b.prev_cost : 0;
      return Object.assign(g, { max, sell, profit, mg, ch, lastp, taken: g.rows.some(x => x.use) });
    });
    if (K.sid) L = L.filter(g => g.rows.some(x => x.supplier_id === K.sid));
    if (K.multi) L = L.filter(g => g.rows.length >= 2);
    if (K.vol) L = L.filter(g => Math.abs(g.lastp) >= 4 || g.ch >= 3);
    const o = { margin: (a, b) => b.mg - a.mg, cost: (a, b) => a.best.cost - b.best.cost, chg: (a, b) => b.ch - a.ch }[K.sort] || (() => 0);
    L.sort(o); return { L, N: G.list.length };
  }
  function vGia() {
    if (!K.all) return '<div class="kh-main"><div class="empty">Đang tải</div></div>';
    const R = cmpRows(); K.gl = R.L;
    const body = R.L.slice(0, K.lim).map(g => rowG(g)).join('') || '<tr><td colspan="7"><div class="empty">Không có sản phẩm phù hợp bộ lọc</div></td></tr>';
    return `<div class="kh-main"><div class="tbl-wrap kh-tw"><table class="kh-t kh-tc"><thead><tr><th>Sản phẩm</th><th>Nguồn rẻ nhất</th><th class="num">Giá nhập</th><th>Nhịp đổi giá</th><th class="num">Biên lợi nhuận</th><th>Trạng thái</th><th class="act">Hành động</th></tr></thead><tbody>${body}</tbody></table></div><div class="kh-foot tnum muted" id="khFoot">Hiển thị ${Math.min(R.L.length, K.lim)} / ${R.N} nhóm sản phẩm</div></div>`;
  }
  function rowG(g) {
    const b = g.best, up = g.lastp > 0, sp = b.spark || [];
    return `<tr data-g="${g.key}" onclick="khDrawer('${g.key}')"><td data-t><div class="kh-pc">${lg(g.name)}<div class="kh-pt"><span class="ellip" data-tip="${esc(g.name)}">${esc(g.name)}</span><small class="muted tnum ellip">${g.rows.length} nguồn</small></div></div></td><td data-l="Nguồn rẻ nhất" class="ellip"><span>${esc(b.sup_name)}</span><small class="muted tnum">Tồn ${b.stock}</small></td><td data-l="Giá nhập" class="num tnum${fl5(b.id, 'c')}"><b>${fmt(b.cost)}</b>${g.rows.length > 1 ? `<small class="muted">${kf(Math.min(...g.rows.map(x => x.cost)))} đến ${kf(g.max)}</small>` : ''}</td><td data-l="Nhịp đổi giá" class="kh-rg"><div class="kh-rgw"><span class="kh-rgi">${spark(sp, 72, 22)}</span>${g.lastp ? `<span class="kh-pill ${up ? 'bad' : 'ok'} tnum">${up ? '+' : '-'}${pct1(g.lastp)}%</span>` : '<span class="muted tnum">0%</span>'}<small class="muted tnum">${g.ch} lần</small></div></td><td data-l="Biên lợi nhuận" class="num tnum"><b class="${g.mg < 0 ? 'neg' : 'pos'}">${g.sell ? (g.mg >= 0 ? '+' : '-') + pct1(g.mg) + '%' : ''}</b><small class="muted">${g.sell ? (g.profit >= 0 ? '+' : '') + kf(g.profit) + '/đơn' : ''}</small></td><td data-l="Trạng thái">${g.taken ? pill('Đã lấy', 'ok') : pill('Chưa lấy')}</td><td data-k class="act" onclick="event.stopPropagation()"><div class="kh-ac">${sw(b.use, `khUseAll(${b.id},${b.use ? 0 : 1})`, 'Lấy về')}<button type="button" class="btn btn-sm ac" onclick="khDrawer('${g.key}')">So sánh</button></div></td></tr>`;
  }
  function srcOrder(g) {
    const pr = window.PRODUCTS && g.pid ? PRODUCTS.find(x => x.id === g.pid) : null; const ps = pr ? pr.sources.slice().sort((a, b) => a.priority - b.priority) : [];
    return { pr, ps };
  }
  window.khDrawer = function (key) {
    const g = (K.gl || []).find(x => x.key === key) || cmpRows().L.find(x => x.key === key); if (!g) return; K.dk = key;
    const { pr, ps } = srcOrder(g), idx = i => ps.findIndex(s => s.item_id === i.id);
    const rows = g.rows.slice().sort((a, b) => pr ? (idx(a) < 0 ? 99 : idx(a)) - (idx(b) < 0 ? 99 : idx(b)) : a.cost - b.cost), cheap = g.rows.filter(x => x.stock > 0).sort((a, b) => a.cost - b.cost)[0];
    const live = pr ? ps.find(s => s.enabled && s.usable) : null;
    const cards = rows.map((i, n) => {
      const sell = sellOf(g, i.cost, i.cat), pf = sell - i.cost, mg = sell ? pf * 100 / sell : 0, cur = live && live.item_id === i.id, ch = Math.max(0, (i.spark || []).length - 1);
      return `<div class="kh-oc ${cur ? 'cur' : ''}" data-iid="${i.id}" draggable="${pr ? 'true' : 'false'}">${pr ? `<span class="kh-grip" data-tip="Kéo để đổi thứ tự mua" aria-label="Kéo để đổi thứ tự">${ic('grip-vertical', 16)}</span>` : ''}<div class="kh-oc-b"><div class="kh-oc-h"><b class="ellip">${esc(i.sup_name)}</b>${cheap && cheap.id === i.id ? pill('Rẻ nhất', 'ac') : ''}${cur ? pill('Đang chạy', 'ok') : ''}<span class="kh-rgi">${spark(i.spark || [], 64, 20)}</span></div><div class="kh-oc-s muted tnum">Tồn ${i.stock}, đổi ${ch} lần gần nhất</div><div class="kh-oc-g"><div><small>Giá nhập</small><b class="tnum">${fmt(i.cost)}</b></div><div><small>Giá bán dự kiến</small><b class="tnum">${sell ? fmt(sell) : ''}</b></div><div class="num"><small>Biên lợi nhuận</small><b class="tnum ${mg < 0 ? 'neg' : 'pos'}">${sell ? (mg >= 0 ? '+' : '-') + pct1(mg) + '% (' + (pf >= 0 ? '+' : '') + kf(pf) + ')' : ''}</b></div></div><div class="kh-oc-a">${cur ? `<span class="kh-pill ok">Đang làm nguồn chính</span>` : pr ? `<button type="button" class="btn btn-sm" onclick="khPrimary(${g.pid},${i.id})">Đổi nguồn chính</button>` : `<button type="button" class="btn btn-primary btn-sm" onclick="khUseAll(${i.id},1);khDrawer('${key}')">Tích hợp vào web</button>`}</div></div></div>`;
    }).join('');
    openDrawer(dwHdr(`${ic('layers', 15)}<span class="ellip">${esc(g.name)}</span>`) + `<div class="dw-body kh-od"><div class="kh-od-n muted">Giá bán dự kiến tính theo quy tắc giá hiện hành. ${pr ? 'Kéo biểu tượng bên trái để đổi thứ tự mua, nguồn trên cùng chạy trước.' : 'Sản phẩm chưa lấy về cửa hàng.'}</div><div class="kh-ol" id="khOl">${cards}</div></div>`);
    const dr = document.getElementById('drawer'); if (dr) dr.classList.add('kh-od-d'); if (pr) dragInit(g);
  };
  function dragInit(g) {
    const ol = document.getElementById('khOl'); if (!ol) return; let cur = null;
    ol.addEventListener('dragstart', e => { cur = e.target.closest('.kh-oc'); if (cur) { cur.classList.add('drag'); e.dataTransfer.effectAllowed = 'move'; try { e.dataTransfer.setData('text/plain', cur.dataset.iid); } catch (x) { } } });
    ol.addEventListener('dragover', e => { if (!cur) return; e.preventDefault(); const t = e.target.closest('.kh-oc'); if (!t || t === cur) return; const r = t.getBoundingClientRect(); ol.insertBefore(cur, e.clientY < r.top + r.height / 2 ? t : t.nextSibling); });
    ol.addEventListener('dragend', async () => { if (!cur) return; cur.classList.remove('drag'); cur = null; await saveOrder(g, [...ol.querySelectorAll('.kh-oc')].map(x => +x.dataset.iid)); });
  }
  async function saveOrder(g, ids) {
    const pr = PRODUCTS.find(x => x.id === g.pid); if (!pr) return;
    const src = ids.map((iid, n) => { const s = pr.sources.find(x => x.item_id === iid); return s ? { ps_id: s.ps_id, priority: n + 1, enabled: !!s.enabled } : null; }).filter(Boolean);
    try { await API.put('/api/admin/products/' + g.pid, { sources: src }); src.forEach(x => { const s = pr.sources.find(y => y.ps_id === x.ps_id); if (s) s.priority = x.priority; }); toast('Đã lưu thứ tự nguồn'); K.sig.g = ''; if (window.khDrawer) khDrawer(K.dk); } catch (e) { toast(e.message, 1); khDrawer(K.dk); }
  }
  window.khPrimary = function (pid, iid) { const g = (K.gl || []).find(x => x.pid === pid); if (!g) return; const ids = srcOrder(g).ps.map(s => s.item_id).filter(i => i !== iid); ids.unshift(iid); saveOrder(g, ids); };
  window.khUseAll = async function (iid, on) {
    const it = (K.all || []).find(i => i.id === iid); if (!it) return;
    const was = it.use; it.use = on ? 1 : 0; const tr = document.querySelector(`.kh-tg tr[data-id="${iid}"]`), s = tr && tr.querySelector('.switch');
    const paint = () => { if (!tr) return; s.classList.toggle('on', !!it.use); s.setAttribute('onclick', `khUseAll(${iid},${it.use ? 0 : 1})`); }; paint();
    try { await API.post('/api/admin/items/' + iid + '/use', { on: !!on }); K.sig.g = ''; } catch (e) { it.use = was; paint(); toast(e.message, 1); }
  };

  const recHtml = () => (K.recent || []).map(r => `<div class="kh-ev">${lg(r.product)}<div class="kh-et"><b class="ellip tnum" data-tip="${esc(r.acct)}">${esc(r.acct)}</b><small class="muted ellip">${esc(r.product)}, ${esc(r.src)}</small></div><span class="tnum muted">${dtf(r.in_at)}</span></div>`).join('') || '<div class="empty">Chưa có</div>';
  function vTay() {
    return `<div class="kh-split tay"><div class="kh-form">
      <label class="kh-f"><span>Sản phẩm</span><div class="c-dd" id="upPid"></div></label>
      <div class="kh-row"><label class="kh-f"><span data-tip="Nơi bạn đã mua số tài khoản này. Chỉ để thống kê.">Mua từ</span><div class="c-dd" id="upOrg"></div></label>
      <label class="kh-f"><span>Vốn mỗi tài khoản</span><input id="upCost" class="inp no-ico tnum" inputmode="numeric" placeholder="0" value="${esc(K.up.cost)}" oninput="khUp()"></label></div>
      <label class="kh-f grow"><span data-tip="Mỗi dòng một tài khoản. Dòng trùng với kho sẽ bị bỏ.">Danh sách</span><textarea id="upLines" class="inp no-ico tnum" spellcheck="false" oninput="khUp()" placeholder="email|mật khẩu">${esc(K.up.lines)}</textarea></label>
      <div class="kh-fb"><span class="kh-cnt" id="upCnt"></span><button type="button" class="btn btn-primary btn-sm" id="upGo" onclick="khUpGo()">${ic('upload', 14)}Nhập vào kho</button></div></div>
      <aside class="kh-side"><div class="kh-sh" data-tip="Tài khoản nhập tay còn trong kho, mới nhất ở trên">Mới nhập</div><div id="khRec">${recHtml()}</div></aside></div>`;
  }
  function initUp() {
    const ps = PRODUCTS.filter(p => !p.archived).slice().sort((a, b) => a.name.localeCompare(b.name, 'vi'));
    if (!K.up.pid && ps[0]) K.up.pid = ps[0].id;
    ddInit('upPid', ps.map(p => ({ value: String(p.id), label: p.name })), K.up.pid ? String(K.up.pid) : '', v => { K.up.pid = +v; khUp(); });
    ddInit('upOrg', [{ value: '', label: 'Nhập tay' }].concat(SUPS.filter(s => s.kind !== 'local').map(s => ({ value: s.name, label: s.name }))), K.up.origin, v => { K.up.origin = v; });
    khUp();
  }
  let ut = 0;
  window.khUp = function () {
    const L = $('#upLines'), C = $('#upCost'); if (!L) return;
    K.up.lines = L.value; K.up.cost = C.value.replace(/\D/g, ''); C.value = K.up.cost ? fmtN(+K.up.cost) : '';
    const n = L.value.split('\n').filter(x => x.trim()).length; $('#upGo').disabled = !(K.up.pid && n);
    clearTimeout(ut); if (!n || !K.up.pid) { $('#upCnt').innerHTML = n ? `<span class="muted">${n} dòng</span>` : ''; return; }
    ut = setTimeout(async () => { try { const d = await API.post('/api/admin/products/' + K.up.pid + '/stock', { lines: L.value, dry: true }); const e = $('#upCnt'); if (e) e.innerHTML = pill('Hợp lệ ' + d.valid, 'ok') + pill('Trùng ' + d.dupe); } catch (e) { } }, 300);
  };
  window.khUpGo = async function () {
    const b = $('#upGo'); b.disabled = true;
    try { const d = await API.post('/api/admin/products/' + K.up.pid + '/stock', { lines: K.up.lines, cost: +K.up.cost || 0, origin: K.up.origin }); toast('Đã thêm ' + d.added + (d.skipped ? ', bỏ ' + d.skipped + ' trùng' : '')); K.up.lines = ''; draw(); refresh(); loadProducts().catch(() => { }); }
    catch (e) { toast(e.message, 1); b.disabled = false; }
  };

  const cust = r => r.cust ? `<a class="cell-link" onclick="userOpen('${esc(r.cust)}')">${esc(r.cust)}</a>` : '';
  const ord = r => r.order ? `<a class="cell-link tnum" onclick="openOrder('${esc(r.order)}',true)">${esc(r.order)}</a>` : '';
  const acc = a => { const i = a.indexOf('|'); return i < 0 ? esc(a) : esc(a.slice(0, i)) + '<span class="kh-pw">' + esc(a.slice(i + 1)) + '</span>'; };
  function vSo() {
    const d = K.ledger, api = K.lk === 'api';
    if (!d.ok) return '<div class="kh-so"><div class="empty">Đang tải</div></div>';
    const kinds = [['api', 'Bán qua API', d.n_api], ['manual', 'Nhập tay', d.n_manual]].map(([k, l, n]) => `<button type="button" class="${K.lk === k ? 'on' : ''}" onclick="khKind('${k}')"><span>${l}</span></button>`).join('');
    const sts = api ? '' : [['', 'Tất cả'], ['stock', 'Còn'], ['sold', 'Đã bán']].map(([k, l]) => `<button type="button" class="kh-chip ${K.lst === k ? 'on' : ''}" onclick="khSt('${k}')">${l}</button>`).join('');
    const acct = r => `<td data-t><div class="kh-acct tnum" onclick="khCopy(this)" data-v="${esc(r.acct)}" data-tip="Bấm để sao chép">${acc(r.acct)}</div></td>`;
    const prod = r => `<td data-l="Sản phẩm"><div class="kh-pc">${lg(r.product)}<b class="ellip">${esc(r.product)}</b></div></td>`;
    const rows = d.rows.map(r => api
      ? `<tr>${acct(r)}${prod(r)}<td data-l="Nguồn" class="ellip"><span>${esc(r.src)}</span></td><td data-l="Vốn" class="num tnum"><span>${fmt(r.cost)}</span></td><td data-l="Khách"><span>${cust(r)}</span></td><td data-l="Đơn"><span>${ord(r)}</span></td><td data-l="Giờ bán" class="tnum muted"><span>${dtf(r.sold_at)}</span></td></tr>`
      : `<tr>${acct(r)}${prod(r)}<td data-l="Mua từ" class="ellip"><span>${esc(r.src)}</span></td><td data-l="Vốn" class="num tnum"><span>${fmt(r.cost)}</span></td><td data-l="Nhập" class="tnum muted"><span>${dtf(r.in_at)}</span></td><td data-l="Trạng thái"><span>${r.sold ? pill('Đã bán', 'ok') : pill('Còn')}</span></td><td data-l="Bán cho"><span>${r.sold ? `${cust(r)} ${ord(r)} <small class="muted tnum">${dtf(r.sold_at)}</small>` : ''}</span></td></tr>`).join('');
    const head = api ? '<th>Tài khoản</th><th>Sản phẩm</th><th>Nguồn</th><th class="num">Vốn</th><th>Khách</th><th>Đơn</th><th>Giờ bán</th>' : '<th>Tài khoản</th><th>Sản phẩm</th><th>Mua từ</th><th class="num">Vốn</th><th>Nhập</th><th>Trạng thái</th><th>Bán cho</th>';
    return `<div class="kh-so"><div class="kh-sb"><div class="utabs kh-kind">${kinds}</div><div class="kh-sts">${sts}</div><span class="kh-pg tnum muted">${fmtN(d.total)} tài khoản</span></div>
      <div class="tbl-wrap kh-tw"><table class="kh-t kh-tl ${api ? 'a' : 'm'}"><thead><tr>${head}</tr></thead><tbody>${rows || '<tr><td colspan="7"><div class="empty">Không có tài khoản</div></td></tr>'}</tbody></table></div></div>`;
  }
  window.khKind = async function (k) { K.lk = k; K.lst = ''; K.lpage = 1; K.ledger.ok = false; rerender(); try { await loadLedger(); rerender(); } catch (e) { toast(e.message, 1); } };
  window.khSt = async function (k) { K.lst = k; K.lpage = 1; try { await loadLedger(); rerender(); } catch (e) { toast(e.message, 1); } };
  window.khCopy = function (b) { try { navigator.clipboard.writeText(b.dataset.v); toast('Đã sao chép'); } catch (e) { } };
  let busyMore = false;
  document.addEventListener('scroll', async function (e) {
    const w = e.target; if (!w.classList || !w.classList.contains('kh-tw') || busyMore) return;
    if (w.scrollTop + w.clientHeight < w.scrollHeight - 240) return;
    busyMore = true;
    try {
      if (K.tab === 'so') { if (K.ledger.rows.length < K.ledger.total) { K.lpage++; await loadLedger(true); rerender(); } }
      else if (K.tab === 'nguon') { const l = listN(); if (K.lim < l.length) { const from = K.lim; K.lim += 80; const tb = w.querySelector('tbody'), one = !!K.sid; if (tb) tb.insertAdjacentHTML('beforeend', l.slice(from, K.lim).map(i => rowN(i, one)).join('')); else rerender(); } }
      else if (K.tab === 'gia') { const l = K.gl || []; if (K.lim < l.length) { const from = K.lim; K.lim += 80; const tb = w.querySelector('tbody'); if (tb) { tb.insertAdjacentHTML('beforeend', l.slice(from, K.lim).map(g => rowG(g)).join('')); const f = $('#khFoot'); if (f) f.textContent = 'Hiển thị ' + Math.min(l.length, K.lim) + ' / ' + l.length + ' nhóm sản phẩm'; } } }
    } catch (x) { } finally { busyMore = false; }
  }, true);

  paneSup = function () { return ''; };
  if (window.PANES) PANES.sup = paneSup;
})();
