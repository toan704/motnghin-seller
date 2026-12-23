'use strict';
(function () {
  if (!ADM.some(x => x[0] === 'biz')) { const i = ADM.findIndex(x => x[0] === 'tx'); ADM.splice(i < 0 ? ADM.length : i + 1, 0, ['biz', 'Kinh doanh', 'trend']); }
  if (!RANGE_TABS.includes('biz')) RANGE_TABS.push('biz');
  let R = null, RC = {}, view = 'ov', met = 'rev', q = '', F = { prod: '', user: '' }, sortBy = { prod: 'profit', user: 'rev', sup: 'cost' };
  const TABS = [['ov', 'Tổng quan'], ['prod', 'Sản phẩm'], ['user', 'Khách hàng'], ['sup', 'Nguồn hàng'], ['cash', 'Dòng tiền']];
  const OLD = { trend: 'ov', issue: 'ov', inc: 'sup', src: 'sup', hist: 'sup', price: 'prod', bonus: 'cash', aud: 'user' };
  const $1 = s => document.querySelector('#adm-biz ' + s), pct = v => v == null ? '—' : fmtPct(v), n0 = v => fmtN(v || 0);
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + fmt(Math.abs(v)), tone = v => v < 0 ? 'bad' : v > 0 ? 'ok' : '';
  const sh = v => { const a = Math.abs(v), s = v < 0 ? '−' : ''; return a >= 1e9 ? s + (a / 1e9).toFixed(1).replace('.0', '').replace('.', ',') + ' tỷ' : a >= 1e6 ? s + (a / 1e6).toFixed(a >= 1e7 ? 0 : 1).replace('.0', '').replace('.', ',') + 'tr' : a >= 1e3 ? s + Math.round(a / 1e3) + 'k' : s + Math.round(a); };
  const p2 = n => String(n).padStart(2, '0'), day = t => { const d = new Date(t * 1000); return p2(d.getDate()) + '/' + p2(d.getMonth() + 1); }, lab = (t, un) => { const u = un || R.trend.unit, d = new Date(t * 1000); return u === 'hour' ? p2(d.getHours()) + ':00' : u === 'month' ? 'Th ' + (d.getMonth() + 1) : day(t); };
  const ago = t => { if (!t) return 'Chưa mua'; const d = Math.floor((Date.now() / 1000 - t) / 86400); return d < 1 ? 'Hôm nay' : d < 2 ? 'Hôm qua' : d + ' ngày trước'; };
  const dl = (a, b) => { if (!b) return ''; const p = (a - b) * 100 / Math.abs(b); if (Math.abs(p) < .05) return ''; return `<span class="bz-dl ${p > 0 ? 'ok' : 'bad'}">${ic(p > 0 ? 'arrUp' : 'arrDn', 11)}${p >= 300 ? 'gấp ' + (a / b >= 10 ? Math.round(a / b) : (a / b).toFixed(1).replace('.', ',')) + ' lần' : fmtPct(Math.abs(p))}</span>`; };
  const card = (t, body, o) => `<section class="bz-c ${(o && o.c) || ''}"><header><h3>${t}</h3>${(o && o.sub) ? `<small>${o.sub}</small>` : ''}<span class="cp-fill"></span>${(o && o.r) || ''}</header>${body}</section>`;
  const none = t => `<p class="bz-0">${t}</p>`, logo = (n, z) => window.khLg ? khLg(n) : '';
  const line = (kind, id, v) => {
    const x = ((R.lines || {})[kind] || {})[id]; if (!x) return '<span class="bz-sp"></span>'; const p = x.p, sum = l => l.reduce((a, q) => a + q, 0);
    return kit.line(p, x.b ? v >= x.b : 2 * sum(p.slice(0, p.length >> 1)) <= sum(p)) || '<span class="bz-sp"></span>';
  };
  const was = (kind, id, v) => { const x = ((R.lines || {})[kind] || {})[id]; return x && x.b ? dl(v, x.b) : ''; };
  const MET = { rev: ['Doanh thu', 'var(--t-blue)', fmt], after: ['Lãi ròng', 'var(--t-green)', fmt], orders: ['Đơn hàng', 'var(--t-violet)', n0], buyers: ['Khách mua', 'var(--t-teal)', n0] };

  function mount() {
    if (document.getElementById('adm-biz')) return; const ref = document.getElementById('adm-tx'); if (!ref) return;
    ref.insertAdjacentHTML('afterend', `<div class="adm-sub" id="adm-biz"><div class="card bz"><div class="card-hdr"><h2>Kinh doanh</h2><div class="adm-tools"><button class="icon-btn" onclick="bizRules()" data-tip="Ngưỡng cảnh báo" aria-label="Ngưỡng cảnh báo">${ic('settings', 16)}</button></div></div>
      <div class="utabs bz-t" id="bizTabs" role="tablist">${TABS.map(t => `<button type="button" role="tab" data-v="${t[0]}" onclick="bizView('${t[0]}')">${t[1]}</button>`).join('')}</div><div class="bz-m" id="bizMain"></div></div></div>`);
  }

  function area(id, rows, key, prev, color, f, h, un) {
    const box = document.getElementById(id); if (!box) return; if (!rows.some(x => x[key])) { box.innerHTML = `<div class="bz-e">${ic('trend', 20)}<span>Chưa có số liệu trong kỳ này. Chọn khoảng ngày dài hơn để xem.</span></div>`; return; } const W = Math.max(280, box.clientWidth), H = h || 236, l = 46, r = 10, t = 12, b = 26, w = W - l - r, hh = H - t - b, n = rows.length;
    const mx0 = Math.max(1, ...rows.map(x => x[key]), ...(prev || []).map(x => x[key])), mn0 = Math.min(0, ...rows.map(x => x[key])), st = Math.pow(10, Math.floor(Math.log10((mx0 - mn0) / 3 || 1))), step = [1, 2, 2.5, 5, 10].map(k => k * st).find(k => (mx0 - mn0) / k <= 4) || st * 10, S = f === n0 ? Math.max(1, Math.ceil(step)) : step, mx = Math.ceil(mx0 / S) * S, mn = Math.floor(mn0 / S) * S;
    const X = i => l + (n < 2 ? w / 2 : i * w / (n - 1)), Y = v => t + hh - (v - mn) / (mx - mn) * hh, line = d => d.map((x, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(x[key]).toFixed(1)).join('');
    let g = ''; for (let v = mn; v <= mx + 1e-6; v += S) g += `<line x1="${l}" x2="${W - r}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}" class="${Math.abs(v) < 1e-6 ? 'z' : ''}"/><text x="${l - 8}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${f === n0 ? n0(v) : sh(v)}</text>`;
    const ev = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(w / 62)))); let xs = ''; for (let i = 0; i < n; i += ev) xs += `<text x="${X(i).toFixed(1)}" y="${H - 7}" text-anchor="${i === 0 && n > 1 ? 'start' : i > n - 1 - ev / 2 && n > 1 ? 'end' : 'middle'}">${lab(rows[i].t, un)}</text>`;
    const pv = prev && prev.length > 1 ? prev.slice(-n) : null;
    box.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${MET[key] ? MET[key][0] : ''} theo thời gian" style="--c:${color}"><defs><linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".2"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs><g class="gr">${g}${xs}</g>${pv ? `<path class="pv" d="${line(pv)}"/>` : ''}<g class="dr">${n > 1 ? `<path d="${line(rows)}L${X(n - 1).toFixed(1)} ${Y(Math.max(0, mn))}L${X(0).toFixed(1)} ${Y(Math.max(0, mn))}Z" fill="url(#${id}g)"/><path class="ln" d="${line(rows)}"/>` : `<circle cx="${X(0)}" cy="${Y(rows[0] ? rows[0][key] : 0)}" r="4" fill="${color}"/>`}</g><g class="cu" hidden><line y1="${t}" y2="${t + hh}"/><circle r="4.5"/></g></svg><div class="bz-tp" hidden></div>`;
    const sv = box.querySelector('svg'), cu = box.querySelector('.cu'), tp = box.querySelector('.bz-tp');
    const hov = e => { const q = box.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - q.left - l) / (w / Math.max(1, n - 1))))), x = rows[i], y = pv && pv[i]; if (!x) return; cu.removeAttribute('hidden'); tp.hidden = false; cu.querySelector('line').setAttribute('x1', X(i)); cu.querySelector('line').setAttribute('x2', X(i)); cu.querySelector('circle').setAttribute('cx', X(i)); cu.querySelector('circle').setAttribute('cy', Y(x[key])); tp.innerHTML = `<small>${(un || R.trend.unit) === 'hour' ? lab(x.t, un) + ' ' + day(x.t) : (un || R.trend.unit) === 'week' ? 'Tuần đến ' + day(x.t) : lab(x.t, un)}</small><b class="tnum">${f(x[key])}</b>${y ? `<small>Kỳ trước ${f(y[key])}</small>` : ''}`; const tw = tp.offsetWidth; tp.style.transform = `translate(${Math.max(0, Math.min(W - tw, X(i) - tw / 2))}px,${Math.max(0, Y(x[key]) - tp.offsetHeight - 14)}px)`; };
    sv.addEventListener('pointermove', hov); sv.addEventListener('pointerdown', hov); box.onpointerleave = () => { cu.setAttribute('hidden', ''); tp.hidden = true; };
  }
  function donut(parts, mid, sub, f) {
    const tot = parts.reduce((a, x) => a + Math.max(0, x[1]), 0) || 1, r = 58, C = 2 * Math.PI * r; let o = 0;
    return `<div class="bz-dn"><svg viewBox="0 0 148 148" width="148" height="148" aria-hidden="true"><circle cx="74" cy="74" r="${r}" class="bg"/>${parts.filter(x => x[1] > 0).map(x => { const L = x[1] / tot * C, s = `<circle cx="74" cy="74" r="${r}" stroke="${x[2]}" stroke-dasharray="${Math.max(0, L - 2).toFixed(2)} ${(C - L + 2).toFixed(2)}" stroke-dashoffset="${(-o).toFixed(2)}"/>`; o += L; return s; }).join('')}</svg><div class="c"><b class="tnum">${mid}</b><small>${sub}</small></div></div><dl class="bz-lg">${parts.map(x => `<div><dt><i style="background:${x[2]}"></i><span class="ellip">${x[0]}</span></dt><dd class="tnum">${(f || fmt)(x[1])}</dd></div>`).join('')}</dl>`;
  }

  const DO = { loss: ['Sửa giá', p => `bizPick('prod','loss')`], thin: ['Xem giá', () => `bizPick('prod','thin')`], out: ['Xem hàng', () => `bizPick('prod','out')`], claim: ['Xem', t => t.view === 'user' ? `bizPick('user','flag')` : t.view === 'sup' ? `bizView('sup')` : `bizPick('prod','claim')`], err: ['Xem nguồn', () => `bizView('sup')`], low: ['Xem ví', () => `bizView('sup')`], stuck: ['Xem đơn', () => `go('admin','orders')`], failed: ['Xem đơn', () => `go('admin','orders')`] };
  function ov() {
    const k = R.kpi, c = R.cust, x = R.kpi2, p = R.trend.prev || {}, bon = k.profit - k.after, cost = k.revenue - k.profit, V = { rev: [k.revenue, p.revenue], after: [k.after, p.after], orders: [x.orders, p.orders], buyers: [c.buyers, p.buyers] };
    const g = {}; R.tips.forEach(t => { const id = t.view + t.f; (g[id] = g[id] || { ...t, l: [] }).l.push(String(t.s).replace(/(\d)\.(\d{1,2})(?=%| ngày)/g, '$1,$2')); }); const todo = Object.values(g).slice(0, 5), tp = R.products.filter(a => a.profit > 0).sort((a, b) => b.profit - a.profit).slice(0, 5), tu = R.users.filter(a => a.rev > 0).sort((a, b) => b.rev - a.rev).slice(0, 5);
    return `<div class="bz-g ov">${`<section class="bz-c ch"><div class="bz-ms" role="tablist">${Object.keys(MET).map(m => `<button type="button" role="tab" data-m="${m}" class="${m === met ? 'on' : ''}" style="--c:${MET[m][1]}" onclick="bizMet('${m}')"><small>${MET[m][0]}</small><b class="tnum">${MET[m][2](V[m][0])}</b>${dl(V[m][0], V[m][1])}</button>`).join('')}</div><div class="bz-a" id="bzA"></div><footer id="bzF"></footer></section>`}
      ${card('Doanh thu đi đâu', k.revenue ? donut([['Tiền nhập hàng', cost, 'var(--c-cost)'], ['Thưởng nạp', bon, 'var(--c-bonus)'], ['Lãi ròng', Math.max(0, k.after), 'var(--c-net)']], pct(k.after_margin), k.after < 0 ? 'đang lỗ' : 'lãi ròng') : none('Chưa có doanh thu trong kỳ này.'), { c: 'dn' })}
      ${card('Cần xử lý', todo.length ? `<div class="bz-l">${todo.map(t => { const d = DO[t.f] || ['Xem', () => `bizView('${OLD[t.view] || t.view}')`]; return `<div class="bz-td"><span class="${t.lv}">${ic(t.lv === 'bad' ? 'circle-alert' : 'triangle-alert', 17)}</span><div><b>${esc(t.t)}</b><small>${esc(t.l[0])}${t.l.length > 1 ? ` và ${t.l.length - 1} mục khác` : ''}</small></div><button type="button" class="btn btn-ghost btn-sm" onclick="${d[1](t)}">${d[0]}</button></div>`; }).join('')}</div>` : none('Không có việc nào cần xử lý.'), { c: 'td' })}
      ${card('Sản phẩm lãi nhất', tp.length ? `<div class="bz-l">${tp.map(a => `<button type="button" class="bz-r" onclick="bzDrill('prod',${a.id})">${logo(a.name)}<span class="t"><span>${esc(a.name)}</span><small>Bán ${n0(a.sold)}, biên ${pct(a.margin)}</small></span>${line('prod', a.id, a.profit)}<span class="v"><b class="tnum">${sg(a.profit)}</b>${was('prod', a.id, a.profit)}</span></button>`).join('')}</div>` : none('Chưa bán được món nào trong kỳ.'), { r: `<button type="button" class="bz-more" onclick="bizView('prod')">Tất cả${ic('chevron-right', 14)}</button>` })}
      ${card('Khách mua nhiều nhất', tu.length ? `<div class="bz-l">${tu.map(a => `<button type="button" class="bz-r" onclick="bzDrill('user',${a.id})"><span class="t"><span>${esc(a.username)}</span><small>${n0(a.orders)} đơn${tier(a) === 'big' ? ', khách lớn' : tier(a) === 'mid' ? ', khách khá' : ''}</small></span>${line('user', a.id, a.rev)}<span class="v"><b class="tnum">${fmt(a.rev)}</b>${was('user', a.id, a.rev)}</span></button>`).join('')}</div>` : none('Chưa có khách mua trong kỳ.'), { r: `<button type="button" class="bz-more" onclick="bizView('user')">Tất cả${ic('chevron-right', 14)}</button>` })}</div>`;
  }
  const foot = (rows, key, f, un, pv) => { if (rows.length < 2 || !rows.some(x => x[key])) return ''; const s = rows.slice().sort((a, b) => a[key] - b[key]), lo = s[0], hi = s[s.length - 1], av = rows.reduce((a, x) => a + x[key], 0) / rows.length; return `<span>Cao nhất <b class="tnum">${f(hi[key])}</b> ${lab(hi.t, un)}</span><span>Thấp nhất <b class="tnum">${f(lo[key])}</b> ${lab(lo.t, un)}</span><span>Trung bình <b class="tnum">${f(Math.round(av))}</b></span>${pv ? '<span class="pvk"><i class="d"></i>Kỳ liền trước</span>' : ''}`; };
  window.bzChart = (box, ft, d, key, f, h) => { area(box, d.rows, key, null, { profit: 'var(--t-green)', qty: 'var(--t-violet)', bal: 'var(--t-amber)' }[key] || 'var(--t-blue)', f, h || 220, d.unit); const e = document.getElementById(ft); if (e) e.innerHTML = foot(d.rows, key, f, d.unit); };
  const ovMount = () => { area('bzA', R.trend.rows, met, R.trend.prev_rows, MET[met][1], MET[met][2]); const e = document.getElementById('bzF'); if (e) e.innerHTML = foot(R.trend.rows, met, MET[met][2], null, R.trend.prev_rows.length); };
  window.bizMet = m => { met = m; document.querySelectorAll('#adm-biz .bz-ms button').forEach(b => b.classList.toggle('on', b.dataset.m === m)); ovMount(); };

  const tb = (cols, rows, empty) => rows.length ? `<div class="bz-tw"><table class="bz-tb"><thead><tr>${cols.map(c => `<th class="${c.n ? 'num ' : ''}${c.h ? 'h ' : ''}${c.c || ''}">${c.s ? `<button type="button" onclick="bizSort('${c.s}')" class="${sortBy[view] === c.s ? 'on' : ''}">${c.t}${sortBy[view] === c.s ? ic('arrDn', 11) : ''}</button>` : c.t}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr ${r.a ? `class="clickable" onclick="${r.a}"` : ''}>${cols.map((c, i) => `<td class="${c.n ? 'num tnum ' : ''}${c.h ? 'h ' : ''}${c.c || ''}">${r.v[i]}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : none(empty);
  const chips = (k, l) => `<div class="bz-ch" role="group">${l.filter(x => !x[0] || x[2]).map(x => `<button type="button" class="${F[k] === x[0] ? 'on' : ''}" onclick="bizPick('${k}','${x[0]}')">${x[1]}<span class="tnum">${x[2]}</span></button>`).join('')}</div>`;
  const find = ph => `<div class="cp-search bz-q1">${ic('search', 16)}<input id="bizQ" type="text" placeholder="${ph}" aria-label="${ph}" value="${esc(q)}" oninput="bizFind(this.value)" autocomplete="off"></div>`;
  const hit = s => !q || nrm(s).includes(nrm(q)), nrm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();

  const PF = { '': () => true, loss: p => p.st === 'loss', thin: p => p.st === 'thin', out: p => p.enabled && p.avail != null && p.avail <= 0, dead: p => p.enabled && !p.sold && p.avail > 0, claim: p => p.flag };
  const pst = p => PF.loss(p) ? ['bad', 'Đang lỗ'] : PF.claim(p) ? ['bad', 'Bảo hành cao'] : PF.out(p) ? ['bad', 'Hết hàng'] : PF.thin(p) ? ['wa', 'Lãi mỏng'] : PF.dead(p) ? ['mu', 'Chưa bán được'] : ['ok', 'Ổn'];
  function prodRows() {
    const s = sortBy.prod, l = R.products.filter(p => PF[F.prod](p) && hit(p.name)).sort((a, b) => (b[s] || 0) - (a[s] || 0) || b.sold - a.sold);
    return tb([{ t: 'Sản phẩm', c: 'nm' }, { t: 'Giá nhập', n: 1, h: 1 }, { t: 'Giá bán', n: 1, h: 1, s: 'price' }, { t: 'Biên lãi', n: 1, s: 'margin' }, { t: 'Đã bán', n: 1, s: 'sold' }, { t: 'Doanh thu', n: 1, h: 1, s: 'rev' }, { t: 'Lãi', n: 1, s: 'profit', c: 'br' }, { t: 'Tình trạng', c: 'st' }],
      l.map(p => { const st = pst(p); return { a: `bzDrill('prod',${p.id})`, v: [`<span class="bz-n">${logo(p.name)}<span>${esc(p.name)}${p.enabled ? '' : '<small>Đang tắt bán</small>'}<small class="mo ${pst(p)[0]}">${pst(p)[1]}</small></span></span>`, fmt(p.cost), fmt(p.price), `<span class="${p.st === 'loss' ? 'bad' : p.st === 'thin' ? 'wa' : ''}">${pct(p.margin)}</span>`, p.sold || '—', p.rev ? fmt(p.rev) : '—', p.profit ? `<span class="${tone(p.profit)}">${sg(p.profit)}</span>${line('prod', p.id, p.profit)}` : '—', `<span class="bz-st ${st[0]}">${st[1]}</span>${p.fix ? `<button type="button" class="bz-fx" onclick="event.stopPropagation();bizFix(${p.id},${p.fix})">Đặt ${fmt(p.fix)}</button>` : ''}`] }; }), 'Không có sản phẩm phù hợp.');
  }
  const prod = () => { const n = k => R.products.filter(PF[k]).length; return `<div class="bz-bar">${find('Tìm sản phẩm')}${chips('prod', [['', 'Tất cả', R.products.length], ['loss', 'Đang lỗ', n('loss')], ['thin', 'Lãi mỏng', n('thin')], ['claim', 'Bảo hành cao', n('claim')], ['out', 'Hết hàng', n('out')], ['dead', 'Chưa bán được', n('dead')]])}</div><div id="bzT">${prodRows()}</div>`; };

  const T = [['big', 'Khách lớn'], ['mid', 'Khách khá'], ['small', 'Khách nhỏ'], ['new', 'Chưa mua']];
  const tier = u => { if (!u.life) return 'new'; const w = CFG.wallet || {}; return u.life >= (w.custBig || 5e6) ? 'big' : u.life >= (w.custMid || 1e6) ? 'mid' : 'small'; };
  const tag = u => { const k = tier(u); return k === 'big' || k === 'mid' ? `<em class="bz-tr ${k}">${k === 'big' ? 'Khách lớn' : 'Khách khá'}</em>` : ''; };
  const UF = { '': () => true, big: u => tier(u) === 'big', mid: u => tier(u) === 'mid', small: u => tier(u) === 'small', new: u => tier(u) === 'new', cold: u => u.life > 0 && Date.now() / 1000 - u.last > 30 * 86400, flag: u => u.flag };
  function userRows() {
    const s = sortBy.user, l = R.users.filter(u => UF[F.user](u) && hit(u.username)).sort((a, b) => (b[s] || 0) - (a[s] || 0) || b.life - a.life);
    return tb([{ t: 'Khách', c: 'nm' }, { t: 'Đơn', n: 1, h: 1, s: 'orders' }, { t: 'Mua trong kỳ', n: 1, s: 'rev', c: 'br' }, { t: 'Lãi mang về', n: 1, s: 'profit' }, { t: 'Tổng đã mua', n: 1, h: 1, s: 'life' }, { t: 'Còn trong ví', n: 1, h: 1, s: 'bal' }, { t: 'Mua gần nhất', c: 'st', s: 'last' }],
      l.slice(0, 200).map(u => ({ a: `bzDrill('user',${u.id})`, v: [`<span class="bz-n"><span>${esc(u.username)}${tag(u)}${u.flag ? '<small class="bad">Bảo hành nhiều</small>' : ''}<small class="mo">${ago(u.last)}</small></span></span>`, u.orders || '—', u.rev ? fmt(u.rev) + line('user', u.id, u.rev) : '—', u.profit ? `<span class="${tone(u.profit)}">${sg(u.profit)}</span>` : '—', u.life ? fmt(u.life) : '—', u.bal ? fmt(u.bal) : '—', `<span class="${UF.cold(u) ? 'wa' : 'mu'}">${ago(u.last)}</span>`] })), 'Không có khách phù hợp.');
  }
  function user() {
    const U = R.users, c = R.cust, G = T.map(t => { const l = U.filter(u => tier(u) === t[0]); return { k: t[0], n: t[1], q: l.length, rev: l.reduce((a, u) => a + u.life, 0) }; }), tr = G.reduce((a, g) => a + g.rev, 0) || 1, cell = (l, v, h) => `<div><small>${l}</small><b class="tnum">${v}</b>${h ? `<small>${h}</small>` : ''}</div>`;
    const big = G[0], cn = U.filter(UF.cold).length;
    return `<div class="bz-g us">${card('Ai nuôi cửa hàng', `<div class="bz-tg">${G.map(g => `<button type="button" onclick="bizPick('user','${g.k}')" class="${F.user === g.k ? 'on' : ''}"><span>${g.n}</span><b class="tnum">${g.q}</b><small class="tnum">${g.k === 'new' ? 'Chưa có đơn' : pct(100 * g.rev / tr) + ' tiền mua'}</small></button>`).join('')}</div>`, { sub: big.q && big.rev / tr > .5 ? `${big.q} khách lớn mang về hơn nửa số tiền` : 'Tính theo tổng đã mua từ trước đến nay' })}
      ${card('Trong kỳ này', `<div class="bz-ks">${cell('Khách mua', c.buyers, 'trên ' + c.total + ' khách')}${cell('Khách mới', c.new)}${cell('Mua từ hai lần', pct(c.repeat_rate))}${cell('Mỗi khách chi', fmt(c.arpu))}</div>`)}</div>
      <div class="bz-bar">${find('Tìm khách')}${chips('user', [['', 'Tất cả', U.length], ['big', 'Khách lớn', G[0].q], ['mid', 'Khách khá', G[1].q], ['small', 'Khách nhỏ', G[2].q], ['cold', 'Hơn 30 ngày chưa quay lại', cn], ['flag', 'Bảo hành nhiều', U.filter(UF.flag).length], ['new', 'Chưa mua', G[3].q]])}</div><div id="bzT">${userRows()}</div>`;
  }

  function sup() {
    const S = R.suppliers.slice(), inc = {}, C = (R.costlog || {}).sources || []; (R.incidents || []).forEach(i => { inc[i.supplier_id] = (inc[i.supplier_id] || 0) + 1; });
    const own = s => s.kind === 'local', used = s => s.orders || s.parts || s.wal.nap || s.balance > 0, days = v => v < 10 ? String(v).replace('.', ',') : Math.floor(v);
    const st = s => !s.enabled ? ['mu', 'Đang tắt'] : s.status === 'err' ? ['bad', 'Không phản hồi'] : s.days != null && s.days < 2 ? ['bad', 'Ví sắp hết'] : s.flag ? ['bad', 'Bảo hành cao'] : s.fail_rate >= 15 ? ['wa', 'Hay lỗi giao'] : s.days != null && s.days < 7 ? ['wa', 'Nên nạp thêm'] : !own(s) && !s.balance ? ['mu', 'Ví trống'] : ['ok', 'Ổn'];
    const by = { cost: s => s.cost, nap: s => s.wal.nap, dung: s => s.wal.dung, bal: s => own(s) ? -1 : s.balance, profit: s => s.profit, buyers: s => s.oshare, trust: s => s.trust == null ? -1 : s.trust }, key = by[sortBy.sup] || by.cost;
    const L = S.filter(used).sort((a, b) => key(b) - key(a)), idle = S.filter(s => !used(s)), sum = f => S.reduce((a, s) => a + f(s), 0), nap = sum(s => s.wal.nap), dung = sum(s => s.wal.dung), left = R.kpi.sup_balance, dy = R.kpi.sup_days, cost = sum(s => s.cost), pro = sum(s => s.profit);
    const AI = { best: ['ok', 'circle-check'], low: ['wa', 'wallet'], err: ['bad', 'circle-alert'], bad: ['bad', 'triangle-alert'] }, byId = new Map(S.map(s => [s.id, s]));
    const adv = (R.advice || []).filter(a => byId.has(a.id)).map(a => { const s = byId.get(a.id); return `<button type="button" class="sa-i" onclick="bzDrill('sup',${a.id})">${kit.src(a.id, 32, s)}<span><b>${esc(s.name)}<em class="${AI[a.k][0]}">${a.t}</em></b><small>${esc(a.s)}</small></span></button>`; }).join('');
    const mv = C.map(x => ({ ...x, d: x.first ? 100 * (x.last - x.first) / x.first : 0 })).filter(x => Math.abs(x.d) >= .5), up = mv.filter(x => x.d > 0).sort((a, b) => b.d - a.d).slice(0, 5), dn = mv.filter(x => x.d < 0).sort((a, b) => a.d - b.d).slice(0, 5);
    const ml = (l, c) => l.length ? `<div class="bz-l">${l.map(x => `<button type="button" class="bz-r" data-cost="${x.item_id}"><span class="t"><span>${esc(x.prod || x.title)}</span><small>${esc(x.sup)}</small></span><span class="tnum bz-pv">${fmt(x.first)}${ic('arrow-right', 12)}<b>${fmt(x.last)}</b></span><b class="tnum ${c}">${ic(c === 'bad' ? 'arrUp' : 'arrDn', 12)}${pct(Math.abs(x.d))}</b></button>`).join('')}</div>` : none('Không có thay đổi trong kỳ.');
    const sell = L.filter(s => s.orders).sort((a, b) => b.orders - a.orders).slice(0, 5);
    return `<div class="kpi-row ks5">${kit.tile('banknote', 'Đã nạp', fmt(nap), '', 'vào ' + S.filter(s => s.wal.nap).length + ' nguồn', '', 'blue') + kit.tile('shopping-cart', 'Đã mua hàng', fmt(dung), '', nap ? pct(100 * dung / nap) + ' số tiền đã nạp' : 'Chưa mua', '', 'violet') + kit.tile('wallet', 'Còn trong ví', fmt(left), '', dy != null ? 'Đủ mua khoảng ' + days(dy) + ' ngày' + ic('chevR', 12) : 'Xem từng nguồn' + ic('chevR', 12), 'srcWallets()', 'amber') + kit.tile('truck', 'Tiền nhập trong kỳ', fmt(cost), '', n0(sum(s => s.orders)) + ' đơn', '', 'grey') + kit.tile('trend', 'Lãi trong kỳ', sg(pro), '', cost + pro ? 'Giữ lại ' + pct(100 * pro / (cost + pro)) + ' doanh thu' : '', '', pro < 0 ? 'red' : 'green')}</div>`
      + (adv ? `<div class="sa">${adv}</div>` : '')
      + tb([{ t: 'Nguồn', c: 'nm' }, { t: 'Đã nạp', n: 1, h: 1, s: 'nap' }, { t: 'Đã mua', n: 1, h: 1, s: 'dung' }, { t: 'Còn trong ví', n: 1, s: 'bal' }, { t: 'Nhập trong kỳ', n: 1, c: 'br', s: 'cost' }, { t: 'Lãi trong kỳ', n: 1, c: 'pf', s: 'profit' }, { t: 'Biên lãi', n: 1, h: 1, c: 'xl' }, { t: 'Khách chọn', n: 1, h: 1, s: 'buyers' }, { t: 'Lỗi giao', n: 1, h: 1, c: 'xl' }, { t: 'Bảo hành', n: 1, h: 1, c: 'xl' }, { t: 'Uy tín', n: 1, h: 1, s: 'trust' }, { t: 'Tình trạng', c: 'st' }],
        L.map(s => { const z = st(s), o = own(s), w = s.wal; return { a: `bzDrill('sup',${s.id})`, v: [`<span class="bz-n">${kit.src(s.id, 28, s)}<span>${esc(s.name)}</span></span>`, o ? '—' : fmt(w.nap) + (w.top_at ? `<small>gần nhất ${day(w.top_at)}</small>` : ''), o ? '—' : fmt(w.dung), o ? '—' : `${fmt(s.balance)}${s.days != null ? `<small>đủ ${days(s.days)} ngày</small>` : ''}`, s.cost ? fmt(s.cost) + line('sup', s.id, s.cost) : '—', s.orders ? `<span class="${tone(s.profit)}">${sg(s.profit)}</span>` : '—', s.rev ? pct(s.margin) : '—', s.orders ? `${pct(s.oshare)}<small>${s.buyers} khách</small>` : '—', s.parts ? `<span class="${s.fail_rate >= 15 ? 'bad' : ''}">${pct(s.fail_rate)}</span>` : '—', s.sold ? `<span class="${s.flag ? 'bad' : ''}">${pct(s.rate)}</span>` : '—', CP.trust(s.trust), `<span class="bz-st ${z[0]}">${z[1]}</span>${inc[s.id] ? `<small>${inc[s.id]} lần gián đoạn</small>` : ''}`] }; }), 'Chưa có nguồn nào phát sinh giao dịch.')
      + (idle.length ? `<div class="si"><span>Chưa dùng</span>${idle.map(s => `<button type="button" onclick="bzDrill('sup',${s.id})">${kit.src(s.id, 20, s)}${esc(s.name)}</button>`).join('')}</div>` : '')
      + `<div class="bz-g s3">${card('Khách mua qua nguồn nào', sell.length ? donut(srcTones(sell).map(([s, c]) => [esc(s.name), s.orders, c]), n0(sell.reduce((a, s) => a + s.orders, 0)), 'đơn', n0) : none('Chưa có đơn trong kỳ.'), { c: 'dn' })}${card('Giá nhập tăng', ml(up, 'bad'), { sub: up.length ? 'Kiểm tra giá bán' : '' })}${card('Giá nhập giảm', ml(dn, 'ok'), { sub: dn.length ? 'Có thể hạ giá hút khách' : '' })}</div>`;
  }

  function cash() {
    const D = window.cashData && cashData(); if (!D) return CP.skel(6); const r = D.range, n = D.now, cost = r.cost, ok = window.cashBalanced(), row = (l, v, c, h) => `<div class="bz-f ${c || ''}"><span>${l}${h ? `<small>${h}</small>` : ''}</span><b class="tnum">${v}</b></div>`;
    return `<div class="bz-g cs"><section class="bz-c ch"><header><h3>Tiền khách nạp và tiền nhập hàng</h3></header><div class="bz-a" id="bzC"></div><footer><span><i class="s" style="background:var(--t-green)"></i>Khách nạp</span><span><i class="s" style="background:var(--c-cost)"></i>Nhập hàng</span></footer></section>
      ${card('Tiền trong kỳ', row('Khách nạp', '+' + fmt(r.topup)) + row('Trả tiền nhập hàng', '−' + fmt(cost)) + row('Còn lại', sg(r.topup - cost), 'sum ' + tone(r.topup - cost)))}
      ${card('Ví khách', row('Nạp và thưởng', '+' + fmt(r.topup + r.bonus + Math.max(0, r.adjust)), '', r.bonus ? 'Trong đó thưởng ' + fmt(r.bonus) : '') + row('Khách đã mua', '−' + fmt(r.buy)) + (r.refund ? row('Hoàn cho khách', '+' + fmt(r.refund)) : ''))}
      ${card('Đang giữ lúc này', row('Tiền khách gửi trong ví', fmt(n.balance), '', n.holders + ' khách, bạn cần giao hàng cho số tiền này') + row('Tiền ở ví các nguồn', fmt(n.supplier), '', R.kpi.sup_days != null ? 'Đủ mua khoảng ' + Math.floor(R.kpi.sup_days) + ' ngày' : ''))}
      <section class="bz-c ck"><details ${ok ? '' : 'open'}><summary><span class="${ok ? 'ok' : 'bad'}">${ic(ok ? 'circle-check' : 'circle-alert', 17)}</span><b>${ok ? 'Sổ sách khớp' : 'Có số liệu lệch'}</b><small>${ok ? 'Đơn hàng và ví khách trùng nhau' : 'Mở để xem hạng mục lệch'}</small><span class="cp-fill"></span>${ic('chevron-down', 16)}</summary><div class="bz-tw"><table class="bz-tb"><thead><tr><th>Hạng mục</th><th class="num">Đơn hàng</th><th class="num">Sổ ví</th><th class="num">Chênh lệch</th><th class="num"></th></tr></thead><tbody>${window.cashRows()}</tbody></table></div></details></section></div>`;
  }
  function cashMount() {
    const box = document.getElementById('bzC'); if (!box) return; const d = R.trend.rows, W = Math.max(280, box.clientWidth), H = 236, l = 46, r = 8, t = 12, b = 26, w = W - l - r, hh = H - t - b, mx = Math.max(1, ...d.map(x => Math.max(x.topup, x.cost))) * 1.08, Y = v => t + hh - v / mx * hh, g = w / d.length, bw = Math.max(2, Math.min(16, g * .34)), ev = Math.max(1, Math.ceil(d.length / Math.max(2, Math.floor(w / 62))));
    box.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Tiền khách nạp và tiền nhập hàng theo thời gian"><g class="gr">${[0, .25, .5, .75, 1].map(k => `<line x1="${l}" x2="${W - r}" y1="${Y(mx * k)}" y2="${Y(mx * k)}"/><text x="${l - 8}" y="${Y(mx * k) + 4}" text-anchor="end">${sh(mx * k)}</text>`).join('')}${d.map((x, i) => i % ev ? '' : `<text x="${l + g * (i + .5)}" y="${H - 7}" text-anchor="middle">${lab(x.t)}</text>`).join('')}</g>${d.map((x, i) => { const c = l + g * (i + .5), rc = (v, o, f) => v > 0 ? `<rect x="${(c + o).toFixed(1)}" y="${Y(v).toFixed(1)}" width="${bw.toFixed(1)}" height="${(Y(0) - Y(v)).toFixed(1)}" rx="${Math.min(3, bw / 2)}" fill="${f}"/>` : ''; return `<g class="cg" data-i="${i}"><rect x="${l + g * i}" y="${t}" width="${g}" height="${hh}" fill="transparent"/>${rc(x.topup, -bw - 1, 'var(--t-green)')}${rc(x.cost, 1, 'var(--c-cost)')}</g>`; }).join('')}</svg><div class="bz-tp" hidden></div>`;
    const tp = box.querySelector('.bz-tp'); box.onpointermove = box.onpointerdown = e => { const q = e.target.closest('.cg'); if (!q) return; const i = +q.dataset.i, x = d[i]; tp.hidden = false; tp.innerHTML = `<small>${lab(x.t)}</small><span>Nạp <b class="tnum">${fmt(x.topup)}</b></span><span>Nhập <b class="tnum">${fmt(x.cost)}</b></span>`; tp.style.transform = `translate(${Math.max(0, Math.min(W - tp.offsetWidth, l + g * (i + .5) - tp.offsetWidth / 2))}px,0)`; }; box.onpointerleave = () => { tp.hidden = true; };
  }

  const V = { ov: [ov, ovMount], prod: [prod], user: [user], sup: [sup], cash: [cash, cashMount] };
  function draw(anim) {
    const T1 = document.getElementById('bizTabs'), m = document.getElementById('bizMain'); if (!T1 || !m) return;
    T1.querySelectorAll('button').forEach(b => { const on = b.dataset.v === view; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); }); if (!R) { m.innerHTML = CP.skel(7); return; }
    const y = m.scrollTop; m.dataset.v = view; m.innerHTML = V[view][0](); V[view][1] && V[view][1](); if (anim) { m.scrollTop = 0; m.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 140, easing: 'ease-out' }); } else m.scrollTop = y;
  }
  const table = () => { const t = document.getElementById('bzT'); if (t) t.innerHTML = view === 'prod' ? prodRows() : userRows(); };
  window.bizDraw = () => { if (R) draw(); };
  window.bizFind = v => { q = v; table(); };
  window.bizSort = k => { sortBy[view] = k; view === 'sup' ? draw() : table(); };
  window.bizPick = (v, f) => { const same = view === v; F[v] = same && F[v] === f ? '' : f; if (!same) { q = ''; view = v; } draw(!same); if (same) return; };
  window.bizFilter = f => { F.prod = f; draw(); };
  window.bizView = (v, f) => { v = OLD[v] || v; if (!V[v]) v = 'ov'; const ch = v !== view; if (ch) q = ''; view = v; if (f != null && F[v] != null && (v === 'prod' ? PF : UF)[f]) F[v] = f; draw(ch); };
  window.bizQs = () => qs({ from: secs(RANGE.from), to: secs(RANGE.to) });
  let seq = 0;
  async function load() {
    mount(); const my = ++seq; if (!R) draw(); const [d] = await Promise.all([API.get('/api/admin/biz?' + bizQs()), window.cashLoad().catch(() => { })]); if (my !== seq) return;
    R = d; RC = { ...R.cfg }; window.RC = RC; if (document.activeElement && document.activeElement.id === 'bizQ') table(); else draw();
  }
  window.bizReload = () => { if (R) load().catch(() => { }); };
  const reload = () => load().catch(e => toast(e.message, 1));
  const act = (fn, msg) => async () => { try { await fn(); toast(msg || 'Đã cập nhật'); await load(); } catch (e) { toast(e.message, 1); } };
  window.bizFix = (id, price) => confirmBox({ title: 'Đổi giá bán', body: 'Đặt giá bán ' + fmt(price) + '.', ok: 'Áp giá', onOk: act(() => API.put('/api/admin/products/' + id, { retail_mode: 'fixed', retail_fixed: price })) });
  window.bizSup = (id, on) => on ? act(() => API.put('/api/admin/suppliers/' + id, { enabled: 1 }))() : confirmBox({ title: 'Tạm dừng nguồn hàng', body: 'Ngừng lấy hàng từ nguồn hàng này. Đơn đang xử lý không bị ảnh hưởng.', ok: 'Tạm dừng', onOk: act(() => API.put('/api/admin/suppliers/' + id, { enabled: 0 })) });
  function ensureRules() {
    if (document.getElementById('modalBizRule')) return;
    document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalBizRule" onclick="if(event.target===this)closeModal('modalBizRule')"><div class="modal" style="max-width:480px"><div class="modal-hdr"><span>Quy tắc cảnh báo</span>${kit.close("closeModal('modalBizRule')")}</div><div class="modal-body" id="bizRuleB" style="display:flex;flex-direction:column;gap:12px"></div><div class="modal-foot" style="display:flex;justify-content:flex-end;gap:8px;padding:12px 16px;border-top:1px solid var(--border)">${kit.actions("closeModal('modalBizRule')", "bizSave()")}</div></div></div>`);
  }
  window.bizRules = function () {
    ensureRules(); const c = RC;
    const n = (k, l) => `<div class="fg" style="margin:0"><label>${l}</label><input class="inp no-ico tnum" inputmode="numeric" maxlength="3" value="${c[k]}" oninput="this.value=this.value.replace(/\\D/g,'');RC.${k}=+this.value||0"></div>`;
    const t = (k, l, i) => `<div class="opt-row line" data-biz="${k}" onclick="RC.${k}=!RC.${k};setSw(this.querySelector('.switch'),RC.${k})"><span class="ol">${ic(i, 14)}${l}</span><span class="switch ${c[k] ? 'on' : ''}" role="switch" tabindex="0"></span></div>`;
    $('#bizRuleB').innerHTML = `<div class="biz-rh">Lãi và bảo hành</div><div class="row2">${n('min_margin', 'Lãi tối thiểu sau thưởng, %')}</div>
      <div class="row2">${n('prod_rate', 'Sản phẩm, bảo hành tối đa, %')}${n('prod_min', 'Sản phẩm, số yêu cầu từ')}</div>
      <div class="row2">${n('sup_rate', 'Nguồn hàng, bảo hành tối đa, %')}${n('sup_min', 'Nguồn hàng, số yêu cầu từ')}</div>
      <div class="row2">${n('user_claims', 'Khách, số yêu cầu từ')}${n('user_rate', 'Khách, bảo hành tối đa, %')}</div>
      <div class="biz-rh">Tự động</div>${t('auto_hide', 'Ẩn sản phẩm khi vượt ngưỡng', 'eye')}${t('auto_user', 'Khoá bảo hành của khách vượt ngưỡng', 'shield')}
`;
    openModal('modalBizRule');
  };
  window.bizSave = async () => { try { await API.put('/api/admin/settings', { risk: Object.fromEntries(Object.entries(window.RC).filter(([k]) => !k.startsWith('src_'))) }); closeModal('modalBizRule'); toast('Đã lưu'); await load(); } catch (e) { toast(e.message, 1); } };

  const _as = admShow;
  admShow = async function (s) { mount(); await _as.apply(this, arguments); if (s !== 'biz') return; if (R) draw(); await reload(); };
  window.bizRefresh = reload;
  let rs = 0; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(() => { if (R && S.tab === 'admin' && S.adm === 'biz' && V[view][1]) V[view][1](); }, 160); });
  function costPop(id) {
    const C = R.costlog || { rows: [], sources: [] }, rows = C.rows.filter(x => x.item_id === id).slice(0, 14), s = C.sources.find(x => x.item_id === id) || {};
    return `<div class="pc-h"><b>${esc(s.prod || s.title || '')}</b><span>${esc(s.sup || '')}</span></div>` + rows.map(x => { const d = x.new_cost - x.old_cost, p = x.old_cost ? 100 * d / x.old_cost : 0; return `<div class="pc-r"><span class="tnum muted">${day(x.at)} ${p2(new Date(x.at * 1000).getHours())}:${p2(new Date(x.at * 1000).getMinutes())}</span><span class="tnum">${fmt(x.old_cost)} → <b>${fmt(x.new_cost)}</b></span><span class="tnum ${d > 0 ? 'biz-bad' : 'biz-ok'}">${(d > 0 ? '+' : '−') + fmtPct(Math.abs(p))}</span></div>`; }).join('');
  }
  document.addEventListener('click', e => {
    const q = e.target.closest && e.target.closest('.bz-q, #adm-biz [data-cost]'), o = document.getElementById('bzPop'); if (o) o.remove(); if (!q) return; e.stopPropagation();
    const p = document.createElement('div'); p.id = 'bzPop'; p.className = 'bz-pop on'; p.setAttribute('role', 'tooltip'); if (q.dataset.cost) { p.classList.add('bz-pc'); p.innerHTML = costPop(+q.dataset.cost); } else p.textContent = q.dataset.help || ''; document.body.appendChild(p);
    const r = q.getBoundingClientRect(), w = p.offsetWidth; p.style.left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), innerWidth - w - 8) + 'px'; p.style.top = (r.bottom + 8 + p.offsetHeight > innerHeight ? Math.max(8, r.top - p.offsetHeight - 8) : r.bottom + 8) + 'px'; MOTION.menu(p, q);
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { const o = document.getElementById('bzPop'); if (o) o.remove(); } });
})();
