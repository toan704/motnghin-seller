'use strict';
(function () {
  const $id = i => document.getElementById(i), p2 = n => String(n).padStart(2, '0'), iso = t => { const d = new Date(t); return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`; }, dm = s => s.slice(8) + '/' + s.slice(5, 7);
  let L = null, mine = false;
  const run = async (p, msg) => { try { L = (await p).tasks; draw(); if (msg) toast(msg); return true; } catch (e) { toast(e.message, 1); return false; } };
  const me = () => (teamMembers().find(m => m.username && window.ME && m.username === ME.username) || {}).id;
  const who = l => l.map(i => teamMembers().find(x => x.id === i)).filter(Boolean), one = t => t.title.split('\n')[0], fresh = t => !t.done_at && kit.isNew('t' + t.id, t.created_at);
  const when = t => { const d0 = iso(Date.now()); return !t.due ? '' : t.due < d0 ? '<span class="tag rd">Quá hạn</span>' : t.due === d0 ? '<span class="tag am">Hôm nay</span>' : `<span class="tnum">${dm(t.due)}</span>`; };
  let F = 'task'; window.workPick = k => { F = k; const w = document.querySelector('#wkBox .wk-l'); if (w) w.scrollTop = 0; draw(); };
  const dd = t => { const d = iso(t * 1000); return dm(d); }, nm = d => d === iso(Date.now()) ? 'Hôm nay' : d === iso(Date.now() + 864e5) ? 'Ngày mai' : dm(d);
  const tick = (id, on, l, fn) => `<label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" ${on ? 'checked' : ''} aria-label="${l}" onchange="${fn}"></label>`;
  const T = t => ({ done: t.done_at, key: t.due || '9999', nw: fresh(t), t: one(t), who: who(t.who).map(m => [m.name, m.pic]), r: t.done_at ? `<span class="tnum">${dd(t.done_at)}</span>` : when(t), l: tick(t.id, t.done_at, `Đã xong: ${esc(one(t))}`, `taskDone(${t.id},this.checked,this)`), f: `taskOpen(${t.id})` });
  const B = r => { const dn = r.status === 'done', t = (r.text || 'Ảnh đính kèm').split('\n')[0]; return { done: dn && r.at, nw: r.status === 'new' && kit.isNew('b' + r.id, r.at), t, who: [[r.name, r.pic]], r: r.status === 'doing' ? `<span class="tag am">${ic('wrench', 13)}Đang sửa</span>` : `<span class="tnum">${dd(r.at)}</span>`, l: tick(r.id, dn, `Đã sửa: ${esc(t)}`, `bugDone(${r.id},this.checked,this)`), f: `bugOpen(${r.id})` }; };
  const line = x => `<tr class="wk-r ${x.done ? 'done' : x.nw ? 'nw' : ''}"><td class="wk-c">${x.l}</td><td><button type="button" class="wk-g" onclick="${x.f}"><span class="wk-t" ${x.t ? 'data-noi18n' : ''}>${esc(x.t || 'Họp nhóm')}</span></button></td><td class="wk-p" ${x.who.length ? `data-tip="${esc(x.who.map(w => w[0]).join(', '))}"` : ''}><span class="wk-a">${x.who.slice(0, 3).map(w => gav(w[1] || '', 24, w[0])).join('')}</span></td><td class="wk-w">${x.r}</td></tr>`;
  function lists() {
    const id = me(), my = mine && id ? L.filter(t => t.who.includes(id)) : L, bug = window.bugRows ? bugRows() : [], a = my.filter(t => !t.done_at), b = bug.filter(r => r.status !== 'done'), dn = [...my.filter(t => t.done_at).map(T), ...bug.filter(r => r.status === 'done').map(B)].sort((x, y) => y.done - x.done);
    const G = { task: [a.map(T), 'Không còn việc nào'], bug: [b.map(B), 'Không có lỗi nào'], done: [dn.slice(0, 100), 'Chưa có gì'], who: [[], ''] }[F];
    const ib = (i, l, f, c) => `<button type="button" class="icon-btn ${c || ''}" onclick="${f}" aria-label="${l}" data-tip="${l}">${ic(i, 16)}</button>`, tool = F === 'bug' && b.length ? `<a class="icon-btn" href="/api/admin/team/bugs/pack" download="bao-loi.zip" aria-label="Tải các lỗi về" data-tip="Tải các lỗi về">${ic('download', 16)}</a>` : F === 'task' && id && L.length ? ib('user', 'Chỉ việc của tôi', `taskMine(${!mine})`, mine ? 'on' : '') : F === 'who' ? ib('user-plus', 'Thêm người', 'workShut();teamWho()') : '';
    const man = m => { const r = m.user && window.roomState ? roomState(m.user) : null; return `<tr class="wk-r"><td class="wk-c"><span class="wk-f ${r && r.on ? '' : 'off'}">${gav(m.pic || '', 26, m.name)}</span></td><td><button type="button" class="wk-g" onclick="workShut();teamPerson(${m.id})"><span class="wk-t" data-noi18n>${esc(m.name)}</span></button></td><td class="wk-p"></td><td class="wk-w">${r && r.live ? `<span class="tag gn">${kit.wave}Đang họp</span>` : r && r.on ? '<span class="tag gn">Đang mở</span>' : m.user ? '' : 'Chưa gắn'}</td></tr>`; };
    return `<div class="wk-top"><div class="utabs bz-t" role="tablist" aria-label="Chọn loại">${[['task', 'Công việc', a.length], ['bug', 'Báo lỗi', b.length], ['done', 'Đã xong', 0], ['who', 'Thành viên', 0]].map(([k, t, n]) => `<button type="button" role="tab" aria-selected="${F === k}" class="${F === k ? 'on' : ''}" onclick="workPick('${k}')"><span>${t}</span>${n ? `<i class="tnum">${n}</i>` : ''}</button>`).join('')}</div>${tool}</div>
    <div class="wk-l"><table class="bz-tb wk-tb"><colgroup><col class="wk-c"><col><col class="wk-p"><col class="wk-w"></colgroup><tbody>${(F === 'who' ? teamMembers().map(man) : G[0].map(line)).join('') || `<tr><td colspan="4" class="wk-0">${G[1]}</td></tr>`}</tbody></table></div>`;
  }
  function draw() {
    if (L && window.workCount) workCount(L.filter(t => !t.done_at).length, window.bugOpenN ? bugOpenN() : null);
    const b = $id('wkBox'); if (b && L) kit.keep(b, lists());
  }
  window.workDraw = draw;
  window.taskLoad = async () => { await teamNeed(); return run(API.get('/api/admin/team/tasks')); };
  let P = null; const shut = () => { if (P) { const p = P; P = null; p.close(true); } };
  window.workShut = shut; window.workWho = () => { if (P && F === 'who') draw(); };
  window.workOpen = k => { F = k || F; if (P && $id('wkBox')) { draw(); return; } P = CP.modal('wk-pop', `${CP.mhdr('Việc của nhóm')}<div id="wkBox">${CP.skel(6)}</div>`, () => { P = null; }); draw(); taskLoad(); bugLoad(); };
  window.workLive = w => { if (P) { w === 'task' ? taskLoad() : bugLoad(); } else if (window.chatSide) chatSide(); };
  window.taskMine = k => { mine = k; draw(); };
  window.taskEdit = i => { shut(); const t = L.find(x => x.id === i); chatMode('task', { id: i, who: t.who, text: t.title, day: t.due ? new Date(t.due + 'T00:00').getTime() : 0 }); };
  window.taskDone = async (i, on, el) => { const r = on && el && el.closest('.wk-r'); if (r) { r.classList.add('go'); await new Promise(f => setTimeout(f, 380)); } const ok = await run(API.post(`/api/admin/team/tasks/${i}/done`, { on })); if (!ok && r) { r.classList.remove('go'); el.checked = !on; } return ok; };
  window.workGo = async el => { const r = el && el.closest('.wk-r'); if (r) { r.classList.add('go'); await new Promise(f => setTimeout(f, 380)); } };
  window.taskCut = i => confirmBox({ title: 'Xóa việc này?', body: L.find(t => t.id === i).title.split('\n')[0], ok: 'Xóa', danger: true, onOk: () => run(API.del('/api/admin/team/tasks/' + i), 'Đã xóa') });
})();
