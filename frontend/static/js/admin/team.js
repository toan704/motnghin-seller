'use strict';
(function () {
  const p2 = n => String(n).padStart(2, '0'), iso = d => `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`, day = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); }, dm = s => s.slice(8) + '/' + s.slice(5, 7), $id = i => document.getElementById(i);
  let D = null, Y, M, sub = { lich: 'cal', viec: 'task', dot: 'money' }[LS.get('rs_team', 'chat')] || 'chat', open = '', at = 0; { const n = new Date(); Y = n.getFullYear(); M = n.getMonth(); }
  const on = () => window.S && S.tab === 'admin' && S.adm === 'team' && !!$id('tmMain'), act = () => D.members.filter(m => m.active), mem = id => D.members.find(m => m.id === id) || { id, name: 'Đã rời nhóm' }, today = () => iso(new Date());
  const cells = () => { const o = (new Date(Y, M, 1).getDay() + 6) % 7, n = Math.ceil((o + new Date(Y, M + 1, 0).getDate()) / 7) * 7; return Array.from({ length: n }, (_, i) => new Date(Y, M, 1 - o + i)); };
  const load = async () => { const c = cells(), t = new Date(); let a = c[0], b = c[c.length - 1]; if (t > b || t < a) { a = t < a ? t : a; b = t > b ? t : b; if ((b - a) / 864e5 > 60) { a = c[0]; b = c[c.length - 1]; } } try { D = await API.get(`/api/admin/team?d1=${iso(a)}&d2=${iso(b)}`); at = Date.now(); paint(); if (open && $id('modalTeam')?.classList.contains('open')) dayBody(); } catch (e) { toast(e.message, 1); } };
  const has = d => D.events.filter(e => e.d1 <= d && e.d2 >= d), meets = d => has(d).filter(e => e.kind === 'meet').sort((a, b) => a.at.localeCompare(b.at)), st = (d, id) => has(d).find(e => e.kind !== 'meet' && e.who.includes(id));
  const faces = l => `<span class="tm-fs">${l.slice(0, 4).map(m => gav(m.pic || '', 18, m.name)).join('')}${l.length > 4 ? `<i class="tnum">+${l.length - 4}</i>` : ''}</span>`;
  const one = l => l.length === 1 ? `<span class="x" data-noi18n>${esc(l[0].name)}</span>` : '';
  const send = async (p, msg) => { try { const r = await p; if (msg) toast(msg); return r; } catch (e) { toast(e.message, 1); return null; } };

  const TABS = [['chat', 'message-circle', 'Trao đổi'], ['task', 'circle-check', 'Giao việc'], ['money', 'wallet', 'Góp và chia'], ['cal', 'calendar', 'Lịch họp']];
  const html = () => sub === 'chat' ? '' : sub === 'money' ? `<div class="bk" id="bkBox">${bookHtml()}</div>` : sub === 'task' ? `<div class="tk" id="tkBox">${CP.skel(5)}</div>` : `<div class="tm" id="tmBox">${CP.skel(6)}</div>`;
  function show() {
    const m = $id('tmMain'); if (!m) return; m.dataset.v = sub; m.scrollTop = 0; $id('tmTabs').querySelectorAll('button').forEach(b => { const o = b.dataset.v === sub; b.classList.toggle('on', o); b.setAttribute('aria-selected', o); }); m.innerHTML = html();
    if (sub === 'chat') chatMount(m); else if (sub === 'money') bookMount(); else if (sub === 'task') taskMount(); else { if (D) paint(); if (Date.now() - at > 3000) load(); }
  }
  window.teamSub = (k, x) => { if (!on()) { sub = k; go('admin', 'team'); } else if (sub !== k) { sub = k; show(); } LS.set('rs_team', { cal: 'lich', task: 'viec', money: 'dot' }[k] || 'chat'); try { history.replaceState(null, '', '#admin/team'); } catch (e) { } if (x) x(); };
  window.teamTab = () => sub;
  if (!ADM.some(x => x[0] === 'team')) { const i = ADM.findIndex(x => x[0] === 'zalo'); ADM.splice(i < 0 ? ADM.length : i + 1, 0, ['team', 'Làm việc nhóm', 'users-round']); }
  function mount() { let d = $id('adm-team'); if (d) return d; d = document.createElement('div'); d.className = 'adm-sub'; d.id = 'adm-team'; ($id('adm-zalo') || $id('adm-users')).after(d); d.innerHTML = `<div class="card bz tmp"><div class="card-hdr"><h2>Làm việc nhóm</h2><div class="adm-tools"><button type="button" class="btn btn-ghost" onclick="teamWho()">${ic('users', 16)}<span>Người trong nhóm</span></button></div></div><div class="utabs bz-t" id="tmTabs" role="tablist" aria-label="Làm việc nhóm">${TABS.map(([k, i, t]) => `<button type="button" role="tab" data-v="${k}" onclick="teamSub('${k}')"><span>${t}</span></button>`).join('')}</div><div class="bz-m" id="tmMain"></div></div>`; return d; }
  const prev = window.admShow; window.admShow = admShow = async function (s) { mount(); await prev.apply(this, arguments); if (s !== 'team') return; await need(); if (on()) show(); try { renderAdmTabs(); } catch (e) { } };
  window.teamLive = (w, m) => { at = 0; if (window.chatLive) chatLive(w, m); if (!on() || sub === 'chat') return; if (sub === 'cal') load(); else if (sub === 'task') { if (w === 'task') taskLoad(); } else if (w === 'book') bookLoad(); };

  function paint() {
    const B = $id('tmBox'); if (!on() || sub !== 'cal' || !D || !B) return; const t0 = today(), n = new Date(), L = act();
    if (!B.querySelector('.tm-cal')) B.innerHTML = `<section class="tm-cal"><header><button type="button" class="icon-btn" onclick="teamNav(-1)" aria-label="Tháng trước">${ic('chevL', 16)}</button><h3 class="tnum" id="tmT"></h3><button type="button" class="icon-btn" onclick="teamNav(1)" aria-label="Tháng sau">${ic('chevR', 16)}</button><button type="button" class="btn btn-ghost btn-sm" id="tmNow" onclick="teamNav(0)">Hôm nay</button><span class="cp-fill"></span><span class="tm-lg"><i class="free"></i>Rảnh<i class="busy"></i>Bận<i class="meet"></i>Họp</span></header><div class="tm-wd">${['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].map(x => `<span>${x}</span>`).join('')}</div><div class="tm-g" id="tmG"></div></section>`;
    kit.put($id('tmT'), `Tháng ${M + 1}, ${Y}`); $id('tmNow').style.display = Y === n.getFullYear() && M === n.getMonth() ? 'none' : '';
    kit.patch($id('tmG'), cells().map(d => {
      const s = iso(d), ev = meets(s), f = L.filter(m => (st(s, m.id) || {}).kind === 'free'), b = L.filter(m => (st(s, m.id) || {}).kind === 'busy'), all = L.length > 1 && f.length === L.length;
      return `<button type="button" class="tm-d ${d.getMonth() !== M ? 'out' : ''} ${s === t0 ? 'now' : ''}" onclick="teamDay('${s}')" aria-label="${dm(s)}, ${ev.length} buổi họp, ${f.length} người rảnh, ${b.length} người bận"><b class="tnum">${d.getDate()}</b>${ev.slice(0, 2).map(e => `<span class="tm-e meet"><i class="tnum">${e.at}</i><span class="x" ${e.note ? "data-noi18n" : ""}>${esc(e.note || "Họp nhóm")}</span></span>`).join('')}${all ? '<span class="tm-e free"><span class="x">Cả nhóm rảnh</span></span>' : f.length ? `<span class="tm-e free">${faces(f)}${one(f)}</span>` : ''}${b.length ? `<span class="tm-e busy">${faces(b)}${one(b)}</span>` : ''}</button>`;
    }).join(''));
  }
  window.teamNav = n => { const d = n ? new Date(Y, M + n, 1) : new Date(); Y = d.getFullYear(); M = d.getMonth(); paint(); load(); };

  const box = () => { if (!$id('modalTeam')) document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalTeam" onclick="if(event.target===this)closeModal('modalTeam')"><div class="modal tm-md" role="dialog" aria-modal="true" aria-labelledby="tmMt"><div class="modal-hdr"><span id="tmMt"></span>${kit.close("closeModal('modalTeam')")}</div><div class="modal-body" id="tmMb"></div></div></div>`); };
  function dayBody() {
    const s = open, B = $id('tmMb');
    if (!$id('tmA')) B.innerHTML = `<div class="tm-dl" id="tmDl"></div><div class="tm-mt"><h4>Họp</h4><div id="tmMi"></div><div class="tm-ma"><input id="tmA" class="inp no-ico tnum" inputmode="numeric" maxlength="5" placeholder="20:00" aria-label="Giờ họp" autocomplete="off" oninput="teamHour(this)" onkeydown="if(event.key==='Enter')teamMeet()"><input id="tmO" class="inp no-ico" maxlength="200" placeholder="Họp về việc gì" aria-label="Họp về việc gì" autocomplete="off" onkeydown="if(event.key==='Enter')teamMeet()"><button type="button" class="btn btn-primary btn-sm" onclick="teamMeet()">${ic('plus', 15)}Thêm</button></div></div>`;
    const f = document.activeElement, L = $id('tmDl'); if (!(L.contains(f) && f.matches('input') && L._s === s && f.value !== f.defaultValue)) { const k = L.contains(f) && f.id; kit.put(L, act().map(m => { const e = st(s, m.id), k = e ? e.kind : ''; return `<div class="tm-di">${gav(m.pic || '', 28, m.name)}<b>${esc(m.name)}</b>${k ? `<input class="inp no-ico" maxlength="60" id="tmN${m.id}" value="${esc(e.note)}" placeholder="${k === 'free' ? 'Mấy giờ' : 'Ghi chú'}" aria-label="Ghi chú của ${esc(m.name)}" autocomplete="off" onchange="teamMark(${m.id},'${k}',this.value)">` : '<span></span>'}<span class="tm-pk" role="group" aria-label="${esc(m.name)}">${[['free', 'Rảnh'], ['busy', 'Bận']].map(([v, t]) => `<button type="button" class="${v} ${k === v ? 'on' : ''}" aria-pressed="${k === v}" onclick="teamMark(${m.id},'${k === v ? '' : v}')">${t}</button>`).join('')}</span></div>`; }).join('')); if (k && $id(k)) $id(k).focus(); L._s = s; }
    kit.put($id('tmMi'), meets(s).map(e => `<div class="tm-mi">${ic('users', 16)}<b class="tnum">${e.at || 'Cả ngày'}</b><span>${esc(e.note || 'Họp nhóm')}</span><button type="button" class="icon-btn" onclick="teamCut(${e.id})" aria-label="Hủy buổi họp" data-tip="Hủy buổi họp">${ic('trash-2', 15)}</button></div>`).join(''));
  }
  window.teamDay = s => { if (!act().length) { teamWho(); return; } box(); open = s; ['tmA', 'tmO'].forEach(i => { if ($id(i)) $id(i).value = ''; }); const d = day(s); $id('tmMt').textContent = `${d.getDay() ? 'Thứ ' + ['', 'hai', 'ba', 'tư', 'năm', 'sáu', 'bảy'][d.getDay()] : 'Chủ nhật'}, ${dm(s)}`; dayBody(); openModal('modalTeam'); };
  window.teamMark = async (id, k, note) => { if (await send(API.post('/api/admin/team/mark', { who: id, day: open, kind: k, note: note || '' }))) load(); };
  window.teamHour = i => { const d = i.value.replace(/\D/g, '').slice(0, 4); i.value = d.length > 2 ? d.slice(0, 2) + ':' + d.slice(2) : d; };
  window.teamMeet = async () => { let a = $id('tmA').value.trim(); if (/^\d{1,2}$/.test(a)) a = a.padStart(2, '0') + ':00'; if (!a) { toast('Nhập giờ họp', 1); $id('tmA').focus(); return; } if (await send(API.post('/api/admin/team/meet', { day: open, at: a, note: $id('tmO').value.trim() }), 'Đã báo cả nhóm')) { $id('tmA').value = $id('tmO').value = ''; load(); } };
  window.teamCut = async id => { if (await send(API.del('/api/admin/team/meet/' + id), 'Đã hủy buổi họp')) load(); };

  const need = async () => { if (!D) { const t = today(); D = await send(API.get(`/api/admin/team?d1=${t}&d2=${t}`)); } return D; };
  window.teamMembers = () => (D ? act() : []);
  let tie = 0, seq = 0;
  window.teamWho = async () => {
    if (!await need()) return; box(); open = ''; tie = 0; $id('tmMt').textContent = 'Người trong nhóm';
    $id('tmMb').innerHTML = `<div class="tm-fd">${ic('search', 16)}<input id="tpQ" type="text" class="inp no-ico" maxlength="60" placeholder="Tìm tài khoản để thêm" aria-label="Tìm tài khoản để thêm" autocomplete="off"></div><div id="tpR"></div><div id="tpL"></div>`;
    $id('tpQ').addEventListener('input', CP.debounce(find, 200)); openModal('modalTeam'); who(); find();
  };
  const acc = (x, b) => `<div class="tm-di p">${gav(x.pic || '', 32, x.name)}<span class="tm-ac"><b data-noi18n>${esc(x.name)}</b><small data-noi18n>${esc(x.username && x.username !== x.name ? x.username : x.email || '')}</small></span>${b}</div>`;
  const who = () => { const L = act(); kit.put($id('tpL'), `<h4 class="tm-h4">Trong nhóm<span class="tnum">${L.length}</span></h4>${L.map(m => m.user ? acc(m, `<button type="button" class="icon-btn" onclick="teamPerson(${m.id})" aria-label="Sửa ${esc(m.name)}" data-tip="Phần chia, nơi nhận tin">${ic('pen-line', 15)}</button><button type="button" class="icon-btn" onclick="teamLeave(${m.id})" aria-label="Cho ${esc(m.name)} rời nhóm" data-tip="Rời nhóm">${ic('trash-2', 15)}</button>`) : `<div class="tm-di p ${tie === m.id ? 'on' : ''}">${gav('', 32, m.name)}<span class="tm-ac"><b data-noi18n>${esc(m.name)}</b><small class="wa">Chưa gắn tài khoản</small></span><button type="button" class="icon-btn" onclick="teamTie(${m.id})" aria-label="Gắn tài khoản cho ${esc(m.name)}" data-tip="Gắn tài khoản">${ic('link', 15)}</button><button type="button" class="icon-btn" onclick="teamLeave(${m.id})" aria-label="Cho ${esc(m.name)} rời nhóm" data-tip="Rời nhóm">${ic('trash-2', 15)}</button></div>`).join('') || '<p class="tm-0">Chưa có ai.</p>'}`); };
  const find = async () => {
    const q = $id('tpQ').value.trim(), n = ++seq, d = await send(API.get('/api/admin/team/accounts?q=' + encodeURIComponent(q))); if (!d || n !== seq || !$id('tpR')) return;
    kit.put($id('tpR'), d.rows.length ? `<h4 class="tm-h4">${q ? 'Tìm thấy' : 'Quản trị chưa vào nhóm'}</h4>` + d.rows.map(x => acc(x, `<button type="button" class="btn btn-ghost btn-sm" onclick="teamJoin(${x.id},this)">${ic(tie ? 'link' : 'user-plus', 15)}${tie ? 'Gắn' : 'Thêm'}</button>`)).join('') : q ? '<p class="tm-0">Không có tài khoản nào khớp.</p>' : '');
  };
  const again = async () => { D = null; at = 0; await load(); if (!D) await need(); if (sub === 'money') bookLoad(); if (sub === 'task') taskMount(); if (sub === 'chat' && window.chatSide) chatSide(); };
  window.teamTie = id => { tie = tie === id ? 0 : id; const q = $id('tpQ'); q.placeholder = tie ? `Tìm tài khoản của ${mem(id).name}` : 'Tìm tài khoản để thêm'; q.value = ''; who(); find(); q.focus(); };
  window.teamJoin = async (u, b) => { b.disabled = true; if (!await send(API.post('/api/admin/team/member', { user: u, id: tie }), tie ? 'Đã gắn tài khoản' : 'Đã thêm vào nhóm')) { b.disabled = false; return; } if (tie) teamTie(tie); $id('tpQ').value = ''; await again(); who(); find(); };
  window.teamPerson = id => {
    const m = mem(id), f = (k, l, v, x) => `<div class="fg"><label for="tp${k}">${l}</label><input id="tp${k}" class="inp no-ico" autocomplete="off" value="${esc(v || '')}" ${x || ''}></div>`, V = k => $id('tp' + k).value.trim();
    $id('msgExtra').innerHTML = `<div class="tm-pf">${f('P', 'Số phần khi chia', String(m.part).replace('.', ','), 'inputmode="decimal"')}${f('E', 'Email nhận lịch họp', m.email, 'inputmode="email" placeholder="Không bắt buộc"')}${f('T', 'Chat ID Telegram', m.tg, 'inputmode="numeric" placeholder="Không bắt buộc"')}${m.email || m.tg ? `<button type="button" class="btn btn-ghost btn-sm" onclick="teamPing(${id},this)">${ic('send', 14)}Gửi thử</button>` : ''}</div>`;
    confirmBox({ keepExtra: true, title: m.name, body: '', ok: 'Lưu', onOk: async () => { if (!await send(API.post('/api/admin/team/member', { id, part: V('P'), email: V('E'), tg: V('T') }), 'Đã lưu')) return false; await again(); teamWho(); } });
  };
  window.teamLeave = id => confirmBox({ title: `Cho ${mem(id).name} rời nhóm?`, body: 'Khoản đã góp vẫn được tính khi chia tiền.', ok: 'Rời nhóm', danger: true, onOk: async () => { if (await send(API.del('/api/admin/team/member/' + id), 'Đã rời nhóm')) { await again(); teamWho(); } } });
  window.teamPing = async (id, b) => { b.disabled = true; const d = await send(API.post('/api/admin/team/ping', { id })); if (d) d.sent.forEach(x => toast(x.ok ? `Đã gửi ${x.to}` : `${x.to}: ${x.err || 'chưa gửi được'}`, !x.ok)); b.disabled = false; };
  window.teamNeed = need;
})();
