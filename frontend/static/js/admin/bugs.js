'use strict';
(function () {
  const $id = i => document.getElementById(i), P = '/api/admin/team/bugs', ST = { new: ['circle-alert', 'Chờ sửa', 'bad'], doing: ['wrench', 'Đang sửa', 'wa'], done: ['circle-check', 'Đã sửa', 'ok'] }, im = n => /\.(png|jpe?g|gif|webp)$/i.test(n);
  let L = null; const ERR = [];
  addEventListener('error', e => { ERR.push(`${e.message} (${String(e.filename || '').split('/').pop().split('?')[0]}:${e.lineno})`); ERR.splice(0, ERR.length - 5); });
  const spots = () => [['', 'Lỗi ở đâu'], ...ADM.map(a => [a[1], a[1]]), ['Trang khách', 'Trang khách'], ['Khác', 'Khác']];
  const env = () => { const u = navigator.userAgent, b = (/(Edg|OPR|CriOS|Chrome|FxiOS|Firefox|Version)\/([\d.]+)/.exec(u) || [])[0] || ''; return [`${innerWidth}x${innerHeight}`, /iPhone|iPad/.test(u) ? 'iPhone, iPad' : /Android/.test(u) ? 'Android' : /Windows/.test(u) ? 'Windows' : /Mac/.test(u) ? 'Mac' : '', b.replace('/', ' '), ERR.length ? 'Lỗi gần nhất: ' + ERR.join('; ') : ''].filter(Boolean).join(', '); };
  const run = async (p, msg) => { try { const d = await p; L = d.rows; draw(); if (msg) toast(msg); return true; } catch (e) { toast(e.message, 1); return false; } };
  window.bugOpen = i => { kit.saw('b' + i); draw(); const r = L.find(x => x.id === i), m = CP.modal('wk-v', `${CP.mhdr('Báo lỗi')}<div class="modal-body">${r.text ? `<p class="wk-b" data-noi18n>${esc(r.text).replace(/\n/g, '<br>')}</p>` : ''}${r.files.length ? `<div class="bg-f">${r.files.map(f => im(f) ? `<button type="button" data-im="${P}/${r.id}/${f}" onclick="bugSee(this)" aria-label="Xem ảnh"><img src="${P}/${r.id}/${f}" alt="" loading="lazy"></button>` : `<a href="${P}/${r.id}/${f}" download>${ic('file-text', 15)}${esc(f)}</a>`).join('')}</div>` : ''}<dl class="wk-k"><dt>Người báo</dt><dd>${kit.adm(r.name, 22, 1)}<span class="tnum">${dt(r.at * 1000)}</span></dd>${r.place ? `<dt>Ở đâu</dt><dd>${esc(r.place)}</dd>` : ''}</dl></div><div class="modal-foot"><button type="button" class="icon-btn bad" data-a="cut" aria-label="Xóa báo lỗi" data-tip="Xóa">${ic('trash-2', 16)}</button><span class="cp-fill"></span>${Object.entries(ST).filter(([k]) => k !== r.status).map(([k, s]) => `<button type="button" class="btn ${k === 'done' ? 'btn-primary' : 'btn-ghost'} btn-sm" data-a="${k}">${ic(s[0], 15)}${s[1]}</button>`).join('')}</div>`); m.box.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return; m.close(true); b.dataset.a === 'cut' ? bugCut(i) : run(API.put(`${P}/${i}`, { status: b.dataset.a })); }); };
  const draw = () => { if (window.workDraw) workDraw(); };
  window.bugRows = () => L || [];
  window.bugOpenN = () => L ? L.filter(r => r.status !== 'done').length : null;
  window.bugDone = async (i, on, el) => { if (on) await workGo(el); return run(API.put(`${P}/${i}`, { status: on ? 'done' : 'new' })); };
  window.bugSpots = spots; window.bugEnv = env;
  window.bugLoad = () => run(API.get(P));
  window.bugStep = (e, i, was) => { const v = was || L.find(x => x.id === i).status; rowMenu(e, Object.entries(ST).filter(([k]) => k !== v).map(([k, s]) => ({ i: s[0], l: s[1], f: () => run(API.put(`${P}/${i}`, { status: k })) }))); };
  window.bugCut = i => confirmBox({ title: 'Xóa báo lỗi này?', body: (L.find(r => r.id === i).text || 'Ảnh đính kèm').split('\n')[0].slice(0, 120), ok: 'Xóa', danger: true, onOk: () => run(API.del(`${P}/${i}`), 'Đã xóa') });
  window.bugSee = b => { const m = CP.modal('zl-vw', `${kit.close('')}<img src="${esc(b.dataset.im)}" alt="Ảnh báo lỗi">`); m.q('.icon-btn').onclick = () => m.close(true); };
})();
