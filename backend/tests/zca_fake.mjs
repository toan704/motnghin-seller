// Bản giả của zca-js để thử cầu nối mà không cần Zalo thật. Tin gửi đi dội về đúng như Zalo làm.
import EventEmitter from 'node:events';
export const ThreadType = { User: 0, Group: 1 }, CloseReason = { DuplicateConnection: 3000, KickConnection: 3003 };
let n = 1000;
const mk = (tid, self, content, x = {}) => ({ type: x.kind || 0, threadId: tid, isSelf: self, data: { msgId: String(++n), cliMsgId: 'c' + n, msgType: 'webchat', uidFrom: self ? '900' : tid, idTo: self ? tid : '900', dName: self ? 'Shop' : 'Khách A', ts: String(Date.now()), content, ttl: 0, ...x } });
class L extends EventEmitter {
  start() { setTimeout(() => { this.emit('connected'); this.emit('cipher_key', 'k'); }, 5); }
  stop() { }
  requestOldMessages(t) { if (t === 0) this.emit('old_messages', [mk('77', false, 'Tin cũ', { ts: '1000', msgId: '5' })], 0); }
}
class Api {
  constructor() { this.listener = new L(); }
  getOwnId() { return '900'; }
  async fetchAccountInfo() { return { profile: { userId: '900', displayName: 'Shop Zalo', avatar: '' } }; }
  getCookie() { return { serialize: async () => ({ cookies: [{ key: 'z', value: '1' }] }) }; }
  async getAllFriends() { return [{ userId: '77', displayName: 'Khách A', phoneNumber: '84912345678', avatar: '' }]; }
  async getAllGroups() { return { gridVerMap: { 555: '1' } }; }
  async getGroupInfo() { return { gridInfoMap: { 555: { name: 'Nhóm thử', totalMember: 3 } } }; }
  async getUserInfo(u) { return { changed_profiles: { [u]: { userId: u, displayName: 'Khách A' } } }; }
  async sendMessage(m, tid, type) {
    if (m.msg === 'LOI') throw new Error('Zalo từ chối');
    const e = m.attachments ? mk(tid, true, { href: 'https://photo.zdn.vn/a.jpg', params: '{}' }, { msgType: 'chat.photo', kind: type }) : mk(tid, true, m.msg, { kind: type, quote: m.quote && { msg: m.quote.content, globalMsgId: m.quote.msgId, fromD: 'Khách A' } });
    setTimeout(() => this.listener.emit('message', e), m.msg === 'CHAM' ? 40 : 0); await new Promise(r => setTimeout(r, 15));
    if (m.msg === 'HOI') setTimeout(() => this.listener.emit('message', mk(tid, false, 'Khách đáp')), 5);
    return m.attachments ? { message: null, attachment: [{ msgId: e.data.msgId }] } : { message: { msgId: e.data.msgId }, attachment: [] };
  }
  async undo() { } async addReaction() { } async sendSeenEvent() { } async sendTypingEvent() { } async sendFriendRequest() { } async acceptFriendRequest() { }
  async findUser(p) { return p === '84999999999' ? null : { uid: '88', display_name: 'Người Mới' }; }
  async getFriendRequestStatus() { return { is_friend: 0 }; }
  async getStickers() { return [1]; } async getStickersDetail() { return [{ id: 1, cateId: 2, type: 3, stickerUrl: 'https://zalo-api.zadn.vn/s.png' }]; }
  async sendSticker(s, tid) { const e = mk(tid, true, { id: s.id, catId: s.cateId, type: s.type }, { msgType: 'chat.sticker' }); this.listener.emit('message', e); return { msgId: e.data.msgId }; }
}
export class Zalo {
  async login(c) { if (c.bad) throw new Error('cookie expired'); return new Api(); }
  async loginQR(_, cb) { cb({ type: 0, data: { image: 'AAAA' }, actions: { abort() { }, retry() { } } }); await new Promise(r => setTimeout(r, 20)); cb({ type: 2, data: { display_name: 'Shop', avatar: '' } }); cb({ type: 4, data: { cookie: [], imei: 'i', userAgent: 'u' } }); return new Api(); }
}
