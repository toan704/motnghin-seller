// Cầu nối giữa web (Python) và Zalo cá nhân (thư viện zca-js, không chính thức).
// Nói chuyện qua stdin và stdout, mỗi dòng một JSON, nên không mở cổng mạng nào.
//   vào:  {id, cmd, uid, ...}            ra: {id, ok, data | error}
//   sự kiện tự phát ra: {ev, uid, ...}
// Web tắt thì stdin đóng và tiến trình này tự thoát.
import fs from 'node:fs';
import readline from 'node:readline';

const { Zalo, ThreadType, CloseReason } = await import(process.env.ZCA_MODULE || 'zca-js');
const out = process.stdout.write.bind(process.stdout);
console.log = console.info = console.warn = console.error = (...a) => process.stderr.write(a.join(' ') + '\n'); // stdout chỉ dành cho JSON
const say = o => out(JSON.stringify(o) + '\n');
const wait = ms => new Promise(r => setTimeout(r, ms));
const GAP = Number(process.env.ZALO_GAP || 600); // nghỉ giữa hai lệnh gửi của một tài khoản, gửi dồn dễ bị Zalo khóa
const RETRY = [10, 30, 60, 180, 300];

// Kích thước ảnh đọc từ phần đầu file, khỏi cần thư viện ảnh
function size(b) {
  if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b.length > 10 && b.toString('latin1', 0, 3) === 'GIF') return [b.readUInt16LE(6), b.readUInt16LE(8)];
  if (b.length > 30 && b.toString('latin1', 8, 12) === 'WEBP') {
    const k = b.toString('latin1', 12, 16);
    if (k === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
    if (k === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
    if (k === 'VP8L') { const v = b.readUInt32LE(21); return [(v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1]; }
  }
  if (b.length > 4 && b[0] === 0xff && b[1] === 0xd8) {
    for (let i = 2; i + 9 < b.length;) {
      if (b[i] !== 0xff) { i++; continue; }
      const m = b[i + 1];
      if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
      i += m === 0xff || (m >= 0xd0 && m <= 0xd9) ? 1 + (m !== 0xff) : 2 + b.readUInt16BE(i + 2);
    }
  }
  return [800, 800];
}
const imageMetadataGetter = async path => { const b = await fs.promises.readFile(path), [width, height] = size(b); return { width, height, size: b.length }; };
const make = () => new Zalo({ selfListen: true, checkUpdate: false, logging: false, imageMetadataGetter });

const ACC = new Map(); // uid -> { api, cred, tail, stop, tries, timer, known }
const QR = new Map(); // mã phiên -> hàm hủy
const T = k => (k ? ThreadType.Group : ThreadType.User);
const err = e => String((e && e.message) || e || 'Lỗi không rõ').slice(0, 300);

function pack(m) { const d = m.data; return { kind: m.type === ThreadType.Group ? 1 : 0, tid: String(m.threadId), self: !!m.isSelf, d }; }
const person = u => ({ uid: String(u.userId || u.uid || u.id || ''), name: u.displayName || u.zaloName || u.display_name || u.zalo_name || u.username || '', real: u.zaloName || u.zalo_name || '', avatar: u.avatar || '', phone: u.phoneNumber || '', friend: u.isFr === undefined ? undefined : u.isFr === 1 ? 1 : 0, gender: u.gender });

async function sticker(a, m) { // nhãn dán chỉ có mã, tra thêm đường dẫn ảnh
  const c = m.d.content; if (m.d.msgType !== 'chat.sticker' || !c || !c.id) return m;
  try { a.st ||= new Map(); if (!a.st.has(c.id)) { const [s] = await a.api.getStickersDetail(c.id); a.st.set(c.id, s && (s.stickerUrl || s.stickerWebpUrl)); } m.sticker = a.st.get(c.id) || ''; } catch { /* thiếu ảnh thì web hiện chữ */ }
  return m;
}

function profile(uid, a, kind, tid) {
  const k = kind + ':' + tid; if (a.known.has(k)) return; a.known.add(k);
  (async () => {
    try {
      if (kind) { const g = (await a.api.getGroupInfo(tid)).gridInfoMap[tid]; if (g) say({ ev: 'groups', uid, list: [{ tid, name: g.name, avatar: g.fullAvt || g.avt || '', total: g.totalMember || 0 }] }); }
      else { const r = await a.api.getUserInfo(tid), u = Object.values(r.changed_profiles || {})[0]; if (u) say({ ev: 'people', uid, list: [{ ...person(u), uid: tid }] }); }
    } catch (e) { a.known.delete(k); }
  })();
}

function listen(uid, a) {
  const L = a.api.listener;
  L.on('connected', () => { a.tries = 0; say({ ev: 'status', uid, status: 'on' }); });
  // có khóa giải mã rồi mới xin tin cũ, để bù những tin đến lúc web tắt
  L.on('cipher_key', () => { for (const k of [ThreadType.User, ThreadType.Group]) try { L.requestOldMessages(k, null); } catch { /* lần nối sau sẽ xin lại */ } });
  L.on('message', async m => { const x = await sticker(a, pack(m)); say({ ev: 'msg', uid, ...x }); profile(uid, a, x.kind, x.tid); });
  L.on('old_messages', async l => { const r = []; for (const m of l) r.push(await sticker(a, pack(m))); if (r.length) say({ ev: 'old', uid, list: r }); new Set(r.map(x => x.kind + ':' + x.tid)).forEach(k => profile(uid, a, +k[0], k.slice(2))); });
  L.on('undo', u => say({ ev: 'undo', uid, msg: String(u.data.content.globalMsgId), cli: String(u.data.content.cliMsgId), tid: String(u.threadId) }));
  L.on('reaction', r => { const t = (r.data.content.rMsg || [])[0] || {}; say({ ev: 'react', uid, msg: String(t.gMsgID), cli: String(t.cMsgID), from: String(r.isSelf ? uid : r.data.uidFrom), icon: r.data.content.rIcon || '', name: r.data.dName || '' }); });
  L.on('typing', t => say({ ev: 'typing', uid, tid: String(t.threadId), kind: t.type === ThreadType.Group ? 1 : 0 }));
  L.on('seen_messages', l => { for (const s of l) if (!s.isSelf) say({ ev: 'seen', uid, tid: String(s.threadId), msg: String(s.data.realMsgId && s.data.realMsgId !== '0' ? s.data.realMsgId : s.data.msgId) }); });
  L.on('friend_event', f => say({ ev: 'friend', uid, type: f.type, data: f.data, tid: String(f.threadId || ''), self: !!f.isSelf }));
  L.on('error', e => process.stderr.write(err(e) + '\n'));
  L.on('closed', code => {
    if (a.stop) return;
    if (code === CloseReason.DuplicateConnection || code === CloseReason.KickConnection) { a.stop = true; ACC.delete(uid); say({ ev: 'status', uid, status: 'taken' }); return; } // không giành phiên với người đang mở Zalo Web
    again(uid, a);
  });
  L.start({ retryOnClose: true });
}
function again(uid, a) {
  if (a.stop || a.timer) return; const s = RETRY[Math.min(a.tries++, RETRY.length - 1)]; say({ ev: 'status', uid, status: 'wait', after: s });
  a.timer = setTimeout(async () => { a.timer = 0; if (a.stop) return; try { a.api = await make().login(a.cred); listen(uid, a); } catch (e) { if (/cookie|login|expired|-?\b(216|102)\b/i.test(err(e)) && a.tries > 2) { a.stop = true; ACC.delete(uid); say({ ev: 'status', uid, status: 'expired', error: err(e) }); } else again(uid, a); } }, s * 1000);
}
function drop(uid) { const a = ACC.get(uid); if (!a) return; a.stop = true; clearTimeout(a.timer); ACC.delete(uid); try { a.api.listener.stop(); } catch { /* đã đóng */ } }

async function adopt(api, cred) {
  const uid = String(api.getOwnId()); drop(uid); const a = { api, cred, tail: Promise.resolve(), stop: false, tries: 0, timer: 0, known: new Set() }; ACC.set(uid, a);
  let me = {}; try { const i = await api.fetchAccountInfo(); me = person(i.profile || i); } catch { /* tên lấy sau */ }
  try { cred.cookie = (await api.getCookie().serialize()).cookies; } catch { /* giữ cookie cũ */ }
  say({ ev: 'login', uid, name: me.name || '', avatar: me.avatar || '', phone: me.phone || '', cred }); listen(uid, a); book(uid, a); return uid;
}
async function book(uid, a) {
  try { say({ ev: 'people', uid, full: true, list: (await a.api.getAllFriends()).map(u => ({ ...person(u), friend: 1 })) }); } catch (e) { process.stderr.write('friends ' + err(e) + '\n'); }
  try {
    const ids = Object.keys((await a.api.getAllGroups()).gridVerMap || {});
    for (let i = 0; i < ids.length; i += 50) { const m = (await a.api.getGroupInfo(ids.slice(i, i + 50))).gridInfoMap || {}; say({ ev: 'groups', uid, list: Object.entries(m).map(([tid, g]) => ({ tid, name: g.name, avatar: g.fullAvt || g.avt || '', total: g.totalMember || 0 })) }); await wait(GAP); }
  } catch (e) { process.stderr.write('groups ' + err(e) + '\n'); }
}

// Các lệnh gửi của một tài khoản xếp hàng, mỗi lệnh cách nhau GAP
const line = (a, fn) => { const p = a.tail.then(fn); a.tail = p.catch(() => { }).then(() => wait(GAP)); return p; };
const need = uid => { const a = ACC.get(String(uid)); if (!a) throw new Error('Tài khoản Zalo này chưa kết nối'); return a; };
const quote = q => q && ({ content: q.content, msgType: q.msgType, propertyExt: q.propertyExt, uidFrom: q.uidFrom, msgId: q.msgId, cliMsgId: q.cliMsgId, ts: q.ts, ttl: q.ttl || 0 });

const CMD = {
  ping: async () => ({ accounts: [...ACC.keys()] }),
  async login({ cred }) { return { uid: await adopt(await make().login(cred), cred) }; },
  async qr({ sess }) {
    let cred = null, dead = false;
    make().loginQR({ qrPath: process.env.ZALO_QR || undefined }, e => {
      if (e.type === 0) { QR.set(sess, () => { dead = true; e.actions.abort(); }); say({ ev: 'qr', sess, step: 'show', image: e.data.image.replace(/^(?!data:)/, 'data:image/png;base64,') }); }
      else if (e.type === 1) { say({ ev: 'qr', sess, step: 'expired' }); if (!dead) e.actions.retry(); }
      else if (e.type === 2) say({ ev: 'qr', sess, step: 'scanned', name: e.data.display_name, avatar: e.data.avatar });
      else if (e.type === 3) { dead = true; say({ ev: 'qr', sess, step: 'declined' }); e.actions.abort(); }
      else if (e.type === 4) cred = { cookie: e.data.cookie, imei: e.data.imei, userAgent: e.data.userAgent };
    }).then(async api => { QR.delete(sess); if (dead || !api) return; const uid = await adopt(api, cred); say({ ev: 'qr', sess, step: 'done', uid }); }).catch(e => { QR.delete(sess); if (!dead) say({ ev: 'qr', sess, step: 'error', error: err(e) }); });
    return {};
  },
  async qr_cancel({ sess }) { const f = QR.get(sess); QR.delete(sess); f && f(); return {}; },
  async stop({ uid }) { drop(String(uid)); return {}; },
  async book({ uid }) { const a = need(uid); await book(String(uid), a); for (const k of [ThreadType.User, ThreadType.Group]) a.api.listener.requestOldMessages(k, null); return {}; },
  async send({ uid, tid, kind, text, reply, files }) {
    const a = need(uid), r = await line(a, () => a.api.sendMessage({ msg: text || '', quote: quote(reply), attachments: files && files.length ? files : undefined }, tid, T(kind)));
    return { ids: [r.message, ...(r.attachment || [])].filter(Boolean).map(x => String(x.msgId)) };
  },
  async sticker({ uid, tid, kind, st }) { const a = need(uid), r = await line(a, () => a.api.sendSticker(st, tid, T(kind))); return { ids: [String(r.msgId)] }; },
  async react({ uid, tid, kind, msg, cli, icon }) { const a = need(uid); await line(a, () => a.api.addReaction(icon, { data: { msgId: msg, cliMsgId: cli }, threadId: tid, type: T(kind) })); return {}; },
  async undo({ uid, tid, kind, msg, cli }) { const a = need(uid); await line(a, () => a.api.undo({ msgId: msg, cliMsgId: cli }, tid, T(kind))); return {}; },
  async seen({ uid, kind, list }) { await need(uid).api.sendSeenEvent(list, T(kind)); return {}; },
  async typing({ uid, tid, kind }) { await need(uid).api.sendTypingEvent(tid, T(kind)); return {}; },
  async stickers({ uid, q }) { const a = need(uid), ids = (await a.api.getStickers(q || 'hi')).slice(0, 24); return { list: ids.length ? (await a.api.getStickersDetail(ids)).map(s => ({ id: s.id, cateId: s.cateId, type: s.type, url: s.stickerUrl || s.stickerWebpUrl })) : [] }; },
  async find({ uid, phone }) { const a = need(uid), u = await line(a, () => a.api.findUser(phone)); if (!u || !u.uid) return { user: null }; const s = await a.api.getFriendRequestStatus(String(u.uid)).catch(() => ({})); return { user: { ...person(u), friend: s.is_friend ? 1 : 0, asked: s.is_requested ? 1 : 0, asking: s.is_requesting ? 1 : 0 } }; },
  async friend({ uid, who, act, text }) { const a = need(uid), f = { add: () => a.api.sendFriendRequest(text || '', who), accept: () => a.api.acceptFriendRequest(who), reject: () => a.api.rejectFriendRequest(who) }[act]; if (!f) throw new Error('Không có thao tác này'); await line(a, f); return {}; },
  async history({ uid, tid }) { const a = need(uid), r = await a.api.getGroupChatHistory(tid, 50), l = []; for (const m of r.groupMsgs || []) l.push(await sticker(a, pack(m))); if (l.length) say({ ev: 'old', uid: String(uid), list: l }); return { n: l.length }; },
};

const rl = readline.createInterface({ input: process.stdin });
rl.on('line', async s => { let m; try { m = JSON.parse(s); } catch { return; } try { const f = Object.hasOwn(CMD, m.cmd) && CMD[m.cmd]; if (!f) throw new Error('Không có lệnh ' + m.cmd); say({ id: m.id, ok: true, data: await f(m) }); } catch (e) { say({ id: m.id, ok: false, error: err(e), code: e && e.code }); } });
rl.on('close', () => { for (const u of [...ACC.keys()]) drop(u); setTimeout(() => process.exit(0), 200); });
process.on('uncaughtException', e => process.stderr.write('uncaught ' + err(e) + '\n'));
process.on('unhandledRejection', e => process.stderr.write('unhandled ' + err(e) + '\n'));
say({ ev: 'ready' });
