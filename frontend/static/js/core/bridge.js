'use strict';
window.SITE = () => { const u = (window.PUB && PUB.public_url) || ''; return /^https?:\/\/(localhost|127\.)/.test(u) || !u ? location.origin : u.replace(/\/$/, ''); };

const GETS = new Map();
var API = {
  req(method, url, body) {
    if (method !== 'GET') { GETS.clear(); return API.raw(method, url, body).finally(() => GETS.clear()); }
    const old = GETS.get(url); if (old) return old.then(clone);
    const p = API.raw(method, url); GETS.set(url, p); const done = () => { if (GETS.get(url) === p) GETS.delete(url); }; p.then(done, done); return p.then(clone);
  },
  async raw(method, url, body) {
    let r;
    try {
      r = await fetch(url, { method, credentials: 'same-origin', headers: body !== undefined ? { 'content-type': 'application/json' } : {}, body: body !== undefined ? JSON.stringify(body) : undefined });
    } catch (e) { const er = new Error('Mất kết nối'); er.net = true; throw er; }
    let d = {}; try { d = await r.json(); } catch (e) { }
    if (!r.ok || d.ok === false) { const er = new Error(d.error || (d.detail && String(d.detail)) || 'Có lỗi xảy ra'); er.status = r.status; er.code = d.code; throw er; }
    return d;
  },
  get(u) { return API.req('GET', u); }, post(u, b) { return API.req('POST', u, b || {}); }, put(u, b) { return API.req('PUT', u, b || {}); }, del(u) { return API.req('DELETE', u); }
};
const qs = o => Object.entries(o).filter(([, v]) => v !== '' && v != null).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&');
const secs = t => Math.floor(t / 1000);
const ms = t => (t || 0) * 1000;

var ME = null, PUB = null, SHOP = [], OQ = { rows: [], total: 0, rev: 0, pro: 0, counts: {} }, OV = null, SUPS = [], KINDS = [], RAW = null, BANKS = [], MYKEYS = null, MYW = null;
var LOADED = {}, LOAD = { mine: false };

const STMAP = { completed: 'DONE', processing: 'RUN', failed: 'FAIL', partial: 'PART', refunded: 'REF' };
function aOrd(o) {
  return { id: o.code, ts: ms(o.created_at), user: o.username || '', uname: o.full_name || '', upic: o.picture || '', pid: o.product_id, pname: o.product_name, qty: o.qty, delivered: o.delivered, price: o.unit_price, total: o.total, refund: o.refund || 0,
    costTotal: o.cost_total || 0, pay: 'PAID', st: STMAP[o.status] || 'DONE', via: o.channel || 'web', acc: o.accounts || [], email: o.email || '', err: o.error || '', ref: o.client_ref || '', src: (o.source || [''])[0] || '', srcs: (o.source || ['', []])[1] || [], raw: o };
}
function aShop(p) { return { soon: p.soon || 0, orig: p.orig || 0, id: p.id, sku: p.sku, name: p.name, cat: p.category, price: p.price, retail: p.retail_price, stock: p.stock, maxq: p.max_qty, need: p.need || 0, sold: p.sold || 0, desc: p.description || '', img: p.image || '', badges: p.badges || [], accent: p.accent || '', icon: p.icon || '', guides: p.guides || [], war: p.warranty_days || 0 }; }
function aProd(p) {
  const srcs = p.sources || [], first = srcs.find(s => s.usable) || srcs[0] || {};
  return { id: p.id, war: p.warranty_days || 0, sku: p.sku, name: p.name, cat: p.category, cost: p.cost || 0, prev: (p.cost || 0) - (p.cost_delta || 0), stock: p.stock || 0, show: !!p.enabled && p.status === 'active', isNew: p.status === 'review', gone: !!p.gone && p.status === 'active', archived: p.status === 'archived',
    pct: p.retail_mode === 'pct' ? p.retail_pct : null, fixed: p.retail_mode === 'fixed' ? p.retail_fixed : null,
    rprice: p.retail_price, hist: [p.cost, p.cost], sold: p.sold_real ?? p.sold ?? 0, soldShow: p.sold_show ?? p.sold ?? 0, soldMode: p.sold_mode || 'real', soldBase: p.sold_base || 0, soldMin: p.sold_min || 0, soldMax: p.sold_max || 0, soldRhythm: p.sold_rhythm || 'even', sources: srcs, code: first.code || '', up: first.title || '', maxq: p.max_qty, desc: p.description || '', img: p.image || '', badges: p.badges || '[]', accent: p.accent || '', icon: p.icon || '', low: !!p.low_margin, nsrc: srcs.length, created: ms(p.created_at) };
}
function aUser(u) {
  return { id: u.id, name: u.username, phone: u.phone || '', bal: u.balance, blocked: !!u.blocked, warOff: !!u.war_off, online: !!u.online, seen: ms(u.last_seen || u.last_login), role: u.role, n: u.orders || 0, fail: u.fails || 0, spent: u.spent || 0, dep: u.dep || 0, keys: u.keys || 0, created: ms(u.created_at), last: ms(u.last_order), note: u.note || '', picture: u.picture || '', gname: u.full_name || '', came: u.came || '', cameName: u.came_name || '', email: u.email || '', login: ms(u.last_login) };
}
function aTx(b) {
  const m = b.status === 'matched' ? (!String(b.ref || '').startsWith('MN') ? 'wallet' : 'order') : b.status === 'ignored' ? 'ignored' : 'none';
  return { ts: ms(b.created_at), id: b.tx_id, bid: b.id, gate: b.gate, amt: b.amount, txt: b.content, match: m, ref: b.ref || '' };
}

function promoFromServer(p) { const d = p.ends_at ? new Date(p.ends_at * 1000 - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 16) : ''; return { on: !!p.on, title: p.title || '', text: p.text || '', badge: p.badge || '', pct: p.pct || 0, cat: p.cat || '', tone: p.tone || 'green', ends: d }; }
function cfgFromServer(s) {
  const cats = {}; (s.shop.categories || []).forEach(c => cats[c] = (s.pricing.cats || {})[c] ?? null);
  const b = s.bank, w = s.wallet, t = s.telegram, ml = s.mail || {}, op = s.ops || {};
  return {
    shop: { promo: promoFromServer(s.promo || {}), name: s.shop.name, slogan: s.shop.slogan, zalo: s.shop.zalo || '', tg: s.shop.telegram || '', phone: s.shop.phone || '', maint: !!s.shop.maintenance, noticeOn: !!s.shop.notice_on, noticeTitle: s.shop.notice_title || '', noticeBody: s.shop.notice_body || '', gid: (s.google || {}).client_id || '', categories: [...(s.shop.categories || [])], faq: (s.shop.faq || []).map(x => ({ q: x.q || '', a: x.a || '' })), about: s.shop.about || '', company: s.shop.company || '', taxId: s.shop.tax_id || '', email: s.shop.email || '', address: s.shop.address || '', hours: s.shop.hours || '', view: s.shop.view === 'list' ? 'list' : 'card', group: s.shop.group || '', helpSteps: (s.shop.help_steps || []).join('\n'), glassOn: !!s.shop.glass_on, glass: s.shop.glass ?? 60, heroOn: s.shop.hero_on !== false, heroTitle: s.shop.hero_title || '', heroSub: s.shop.hero_sub || '', heroPerks: (s.shop.hero_perks || []).join('\n'), heroBtn: s.shop.hero_btn || '', heroHelp: s.shop.hero_help || '', platforms: { ...(s.shop.platforms || {}) }, policy: { warranty: '', refund: '', terms: '', privacy: '', ...(s.shop.policy || {}) } },
    pricing: { pct: s.pricing.retail_pct, mode: s.pricing.mode || 'up', step: s.pricing.step, minProfit: s.pricing.min_profit || 0, onCost: s.pricing.on_cost_up || 'auto', routing: s.pricing.routing, cats },
    bank: { bank: b.bank, stk: b.account, owner: b.owner, expire: b.expire_sec, token: b.webhook_token || '', tokenSet: !!b.webhook_token_set, vcbLogin: b.vcb_login || '', vcbPass: b.vcb_pass || '', vcbPassSet: !!b.vcb_pass_set, vcbDevice: b.vcb_device || '', omoKey: '', omoKeySet: !!b.omo_key_set },
    wallet: { minTopup: w.min_topup, maxTopup: w.max_topup, bonusDef: w.bonus_default, custMid: w.cust_mid == null ? 1000000 : w.cust_mid, custBig: w.cust_big == null ? 5000000 : w.cust_big, tiers: (w.tiers || []).map(x => ({ ...x })) },
    acct: (() => { const q = s.acct || {}; return { sep: q.sep || 'auto', c1: q.c1 || 'Tài khoản', c2: q.c2 || 'Mật khẩu', link: q.link !== false }; })(),
    splash: (() => { const q = s.splash || {}; return { on: q.on !== false, sec: (q.ms || 2000) / 1000, effect: q.effect || 'pop', boot: q.boot !== false, login: !!q.login, admin: !!q.admin }; })(),
    ops: { show: op.show || 'wallet', short: op.short || 'wait', holdMin: op.hold_min || 120, shortMsg: op.short_msg || '', refundMsg: op.refund_msg || '', waitOn: op.wait_on !== false, nPopup: op.notif_popup !== false, nSound: op.notif_sound !== false, nVol: op.notif_volume == null ? 60 : op.notif_volume, webEv: { ...(op.web_events || {}) }, popEv: { ...(op.pop_events || {}) }, tmBefore: op.team_before || 30},
    tg: { on: !!t.on, token: '', tokenSet: !!t.token_set, chat: t.chat_id || '', ev: { ...t.events }, mail: { on: !!ml.on, user: ml.user || '', pass: '', passSet: !!ml.pass_set, fromName: ml.from_name || '', owner: ml.owner || '', ev: { welcome: true, order: true, topup: true, warranty: true, restock: true, ...(ml.events || {}) }, oev: { ...(ml.owner_events || {}) } } }
  };
}
function cfgToServer(c, only) {
  const out = {}, want = k => !only || only.includes(k);
  if (want('shop')) { const m = c.shop.promo || {}; out.promo = { on: !!m.on, title: m.title || '', text: m.text || '', badge: m.badge || '', pct: +m.pct || 0, cat: m.cat || '', tone: m.tone || 'green', ends_at: m.ends ? Math.floor(new Date(m.ends).getTime() / 1000) : 0 }; }
  if (want('shop')) out.shop = { name: c.shop.name, slogan: c.shop.slogan, zalo: c.shop.zalo, telegram: c.shop.tg, phone: c.shop.phone, maintenance: c.shop.maint, notice_on: c.shop.noticeOn, notice_title: c.shop.noticeTitle, notice_body: c.shop.noticeBody, categories: c.shop.categories, faq: (c.shop.faq || []).map(x => ({ q: x.q, a: x.a })), about: c.shop.about || '', company: c.shop.company || '', tax_id: c.shop.taxId || '', email: c.shop.email || '', address: c.shop.address || '', hours: c.shop.hours || '', view: c.shop.view === 'list' ? 'list' : 'card', group: c.shop.group || '', help_steps: String(c.shop.helpSteps || '').split('\n').map(x => x.trim()).filter(Boolean).slice(0, 5), glass_on: !!c.shop.glassOn, glass: +c.shop.glass, hero_on: c.shop.heroOn !== false, hero_title: c.shop.heroTitle || '', hero_sub: c.shop.heroSub || '', hero_perks: String(c.shop.heroPerks || '').split('\n').map(x => x.trim()).filter(Boolean).slice(0, 5), hero_btn: c.shop.heroBtn || '', hero_help: c.shop.heroHelp || '', platforms: { ...(c.shop.platforms || {}) }, policy: { ...(c.shop.policy || {}) } };
  if (want('pricing')) { const cats = {}; Object.entries(c.pricing.cats).forEach(([k, v]) => { if (v !== null && v !== '' && v != null) cats[k] = +v; }); out.pricing = { retail_pct: +c.pricing.pct, mode: c.pricing.mode || 'up', step: +c.pricing.step, min_profit: +c.pricing.minProfit || 0, on_cost_up: c.pricing.onCost || 'auto', routing: c.pricing.routing, cats }; }
  if (want('bank')) { const b = c.bank; out.bank = { bank: b.bank, account: b.stk, owner: b.owner, expire_sec: +b.expire, webhook_token: b.token, vcb_login: b.vcbLogin, vcb_pass: b.vcbPass, vcb_device: b.vcbDevice, omo_key: b.omoKey }; }
  if (want('wallet')) out.wallet = { min_topup: +c.wallet.minTopup, max_topup: +c.wallet.maxTopup, bonus_default: +c.wallet.bonusDef, cust_mid: +c.wallet.custMid || 0, cust_big: +c.wallet.custBig || 0, tiers: c.wallet.tiers.map(t => ({ from: +t.from, pct: +t.pct })) };
  if (want('shop') && c.acct) out.acct = { sep: c.acct.sep, c1: c.acct.c1, c2: c.acct.c2, link: !!c.acct.link };
  if (want('shop') && c.splash) out.splash = { on: !!c.splash.on, ms: Math.max(300, Math.min(8000, Math.round((+c.splash.sec || 2) * 1000))), effect: c.splash.effect || 'pop', boot: !!c.splash.boot, login: !!c.splash.login, admin: !!c.splash.admin };
  if (want('ops')) { const o = c.ops; out.ops = { show: o.show, short: o.short, hold_min: +o.holdMin || 120, short_msg: o.shortMsg, refund_msg: o.refundMsg, wait_on: !!o.waitOn, notif_popup: !!o.nPopup, notif_sound: !!o.nSound, notif_volume: Math.max(0, Math.min(100, +o.nVol || 0)), web_events: o.webEv || {}, pop_events: o.popEv || {}, team_before: +o.tmBefore || 30}; }
  if (want('tg')) { const m = c.tg.mail; out.telegram = { on: c.tg.on, token: c.tg.token, chat_id: c.tg.chat, events: c.tg.ev }; out.mail = { on: !!m.on, user: (m.user || '').trim(), pass: m.pass || '', from_name: (m.fromName || '').trim(), owner: (m.owner || '').trim(), events: { ...m.ev }, owner_events: { ...m.oev } }; }
  if (want('shop')) out.google = { client_id: (c.shop.gid || '').trim() };
  return out;
}

async function loadPublic() {
  PUB = await API.get('/api/public/config');
  CATS = PUB.shop.categories || []; GLASS.set(PUB.shop.glass_on, PUB.shop.glass);
  window.ACCT = PUB.acct || { sep: 'auto', c1: 'Tài khoản', c2: 'Mật khẩu', link: true };
  if (PUB.splash) try { localStorage.setItem('rs_splash', JSON.stringify(PUB.splash)); } catch (e) { }
  CFG.shop = { ...CFG.shop, name: PUB.shop.name, slogan: PUB.shop.slogan, zalo: PUB.shop.zalo, tg: PUB.shop.telegram, maint: PUB.shop.maintenance, noticeOn: PUB.shop.notice_on, noticeTitle: PUB.shop.notice_title, noticeBody: PUB.shop.notice_body, faq: (PUB.shop.faq || []).map(x => ({ ...x })), about: PUB.shop.about || '', company: PUB.shop.company || '', taxId: PUB.shop.tax_id || '', email: PUB.shop.email || '', address: PUB.shop.address || '', hours: PUB.shop.hours || '', view: PUB.shop.view === 'list' ? 'list' : 'card', group: PUB.shop.group || '', helpSteps: (PUB.shop.help_steps || []).join('\n'), heroOn: PUB.shop.hero_on !== false, heroTitle: PUB.shop.hero_title || '', heroSub: PUB.shop.hero_sub || '', heroPerks: (PUB.shop.hero_perks || []).join('\n'), heroBtn: PUB.shop.hero_btn || '', heroHelp: PUB.shop.hero_help || '', platforms: { ...(PUB.shop.platforms || {}) }, policy: { ...(PUB.shop.policy || {}) } };
}
async function loadMe() {
  const d = await API.get('/api/me'); ME = d.user;
  S.me = ME ? { id: ME.id, name: ME.username, bal: ME.balance, role: ME.role } : null;
}
async function loadShop() { const d = await API.get('/api/products'); SHOP = d.products.map(aShop); }
async function loadSettings() {
  const d = await API.get('/api/admin/settings'); RAW = d; BANKS = d.banks || [];
  CFG = cfgFromServer(d.settings); DR = clone(CFG); if (window.PUB) PUB.public_url = d.public_url;
  CATS = CFG.shop.categories; GLASS.set(CFG.shop.glassOn, CFG.shop.glass);
}
async function loadSuppliers() {
  const d = await API.get('/api/admin/suppliers'); SUPS = d.suppliers; KINDS = d.kinds || [];
  SUP.list = SUPS; const act = SUPS.filter(s => s.enabled);
  SUP.balance = act.reduce((s, x) => s + x.balance, 0); SUP.latency = act.length ? Math.round(act.reduce((s, x) => s + x.latency_ms, 0) / act.length) : 0;
  SUP.lastSync = Math.max(0, ...SUPS.map(s => ms(s.last_sync))); SUP.err = act.filter(s => s.status === 'err').length;
}
const kr = id => { const g = kit.drpVal(id); return g ? '?' + qs({ from: Math.floor(g.from / 1000), to: Math.floor(g.to / 1000) }) : '?from=0'; };
async function loadProducts() { const d = await API.get('/api/admin/products' + kr('pTm')); PRODUCTS = d.products.map(aProd); LOADED.products = true; }
async function loadUsers() { const d = await API.get('/api/admin/users' + kr('uTm')); USERS = d.users.map(aUser); if (typeof DD !== 'undefined' && DD.oUser) { const cur = DD.oUser.value; DD.oUser.options = [{ value: '', label: 'Tất cả khách' }, ...USERS.filter(u => u.role !== 'admin').map(u => ({ value: u.name, label: u.name }))]; ddRender('oUser'); } }
async function loadTx() {
  const d = await API.get('/api/admin/bank?' + qs({ from: secs(RANGE.from), to: secs(RANGE.to) }));
  TX = d.bank.map(aTx); TXX = { topups: d.topups, ledger: d.ledger }; window.BANKLINK = d.link || null; if (window.bankChip) bankChip();
}
var TXX = { topups: [], ledger: [] };
async function loadOverview() { OV = await API.get('/api/admin/overview?' + qs({ from: secs(RANGE.from), to: secs(RANGE.to) })); }
var OREQ = 0;
async function loadOrders(extra) {
  const my = ++OREQ, sort = ddVal('oSort');
  const base = { from: secs(RANGE.from), to: secs(RANGE.to), q: ($('#oQ')?.value || '').trim(), user: ddVal('oUser'), status: ddVal('oSt'), sort: ({ new: 'new', oldest: 'old', amt: 'amount', pro: 'profit' })[sort] || 'new', ...(extra || {}) };
  const need = oSize * oPage, key = JSON.stringify({ ...base, to: 0 }); let d, rows;
  if (oPage > 1 && OQ && OQ.key === key && OQ.rows.length === oSize * (oPage - 1)) { const have = new Set(OQ.rows.map(o => o.id)); d = await API.get('/api/admin/orders?' + qs({ ...base, page: oPage, size: oSize })); if (my !== OREQ) return null; const add = d.rows.map(aOrd).filter(o => !have.has(o.id)); OQ = { ...OQ, rows: OQ.rows.concat(add), total: d.total, counts: d.counts || OQ.counts }; return OQ; }
  if (need <= 200) { d = await API.get('/api/admin/orders?' + qs({ ...base, page: 1, size: Math.max(10, need) })); rows = d.rows; }
  else { d = await API.get('/api/admin/orders?' + qs({ ...base, page: 1, size: 200 })); rows = d.rows.slice(); for (let p = 2; p <= Math.ceil(need / 200) && rows.length < d.total; p++) { if (my !== OREQ) return null; const n = await API.get('/api/admin/orders?' + qs({ ...base, page: p, size: 200 })); rows = rows.concat(n.rows); } rows = rows.slice(0, need); }
  if (my !== OREQ) return null;
  OQ = { key, rows: rows.map(aOrd), total: d.total, rev: d.revenue, pro: d.profit, counts: d.counts || {}, line: d.line || {}, buyers: d.buyers || 0, refund: d.refund || 0, refunds: d.refunds || 0, sold: d.sold || 0 }; return OQ;
}
async function loadMine() {
  if (!ME && window.MEP) await window.MEP; if (!ME) throw new Error('Chưa đăng nhập');
  const [o, w] = await Promise.all([API.get('/api/orders?limit_=1000'), API.get('/api/wallet')]);
  ORD = o.orders.map(x => ({ ...aOrd(x), user: ME.username })); MYW = w; MYTOP = w.topups.map(t => ({ ts: ms(t.created_at), id: t.code, amt: t.amount, bonus: t.bonus, st: t.status, credited: t.credited, raw: t }));
  if (S.me) { S.me.bal = w.balance; if (ME) ME.balance = w.balance; }
  LOAD.mine = true;
}

var authMode = 'login';
function openAuth(mode) {
  authMode = mode || 'login'; const reg = authMode === 'register';
  $('#auTitle').textContent = reg ? 'Đăng ký' : 'Đăng nhập'; $('#auOkTxt').textContent = reg ? 'Tạo tài khoản' : 'Đăng nhập'; $('#auPhoneRow').style.display = reg ? '' : 'none'; $('#auUser').previousElementSibling.textContent = reg ? 'Gmail' : 'Tài khoản'; $('#auUser').placeholder = reg ? 'ten@gmail.com' : ''; $('#auUser').inputMode = reg ? 'email' : 'text'; $('#auPhone').previousElementSibling.textContent = 'Số điện thoại (không bắt buộc)';
  $('#auSw').innerHTML = reg ? `Đã có tài khoản<button onclick="openAuth('login')">Đăng nhập</button>` : `Chưa có tài khoản<button onclick="openAuth('register')">Đăng ký</button>`;
  $('#auPass').autocomplete = reg ? 'new-password' : 'current-password'; $('#auErr').classList.remove('show'); openModal('modalAuth'); setTimeout(() => $('#auUser').focus(), 60);
}
async function authSubmit() {
  const b = $('#auOk'), er = $('#auErr'); er.classList.remove('show');
  const u = $('#auUser').value.trim(), p = $('#auPass').value;
  if (!u || !p) { er.textContent = authMode === 'register' ? 'Nhập Gmail và mật khẩu' : 'Nhập tài khoản và mật khẩu'; er.classList.add('show'); return; }
  if (authMode === 'register' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(u)) { er.textContent = 'Gmail không hợp lệ'; er.classList.add('show'); return; }
  b.disabled = true;
  try {
    await API.post(authMode === 'register' ? '/api/auth/register' : '/api/auth/login', { username: u, password: p, phone: $('#auPhone').value.trim() });
    closeModal('modalAuth'); $('#auPass').value = ''; await afterAuth(); 0;
  } catch (e) { er.textContent = e.message; er.classList.add('show'); } finally { b.disabled = false; }
}
async function doLogout() {
  window.roomQuit && roomQuit();
  try { await API.post('/api/auth/logout'); } catch (e) { }
  ME = null; S.me = null; ORD = []; LOADED = {}; LOAD.mine = false; MYTOP = []; PRODUCTS = []; USERS = []; MYKEYS = null; applyMe(); await loadShop(); S.sel = S.sel; go('shop'); renderShop(); renderBuy(); 0;
}
async function afterAuth() {
  LOAD.mine = false; await Promise.all([loadMe(), loadShop()]); LOADED = {};
  if (ME && ME.role === 'admin') { await Promise.all([loadSettings(), loadSuppliers()]).catch(() => { }); }
  applyMe(); applyShop(); go(ME && ME.role === 'admin' && S.tab === 'admin' ? 'admin' : 'shop');
}

var es = null, evT = {};
const later = (k, f, ms_ = 400) => { clearTimeout(evT[k]); evT[k] = setTimeout(f, ms_); };
const admRun = () => {
  if (S.tab === 'admin' && S.adm === 'products') { window.CP && CP.kick(); loadOverview().then(renderAdmTabs).catch(() => { }); }
  else if (S.tab === 'admin' && S.adm !== 'cfg' && !$('#drawerBg').classList.contains('open')) admShow(S.adm);
  else {
    loadOverview().then(renderAdmTabs).catch(() => { }); if (S.tab !== 'admin' || S.adm === 'cfg' || admRun.wait) return;
    admRun.wait = 1; const o = new MutationObserver(() => { if ($('#drawerBg').classList.contains('open')) return; o.disconnect(); admRun.wait = 0; later('adm', admRun, 60); }); o.observe($('#drawerBg'), { attributes: true, attributeFilter: ['class'] });
  }
};
let focusHook = 0;
function connectStream() {
  if (!focusHook) { focusHook = 1; const kick = () => { if (!es || !document.hasFocus || document.visibilityState !== 'visible') return; if (es.readyState === 2) connectStream(); else if (es.onmessage) { es.onmessage({ data: '{"type":"me"}' }); if (S.tab === 'shop') es.onmessage({ data: '{"type":"catalog"}' }); if (ME && ME.role === 'admin') es.onmessage({ data: '{"type":"admin"}' }); } }; document.addEventListener('visibilitychange', kick); window.addEventListener('focus', kick); }
  try { if (es) es.close(); es = new EventSource('/api/stream'); } catch (e) { return; }
  let opened = 0; es.onopen = () => { $('#netBanner').classList.remove('show'); if (opened++) { if (window.verLook) verLook(); es.onmessage({ data: '{"type":"me"}' }); es.onmessage({ data: '{"type":"catalog"}' }); if (ME && ME.role === 'admin') { es.onmessage({ data: '{"type":"admin"}' }); if (window.teamLive) ['chat', 'task', 'bug', 'event'].forEach(w => teamLive(w)); } } };
  es.onerror = () => { if (!navigator.onLine) $('#netBanner').classList.add('show'); };
  es.onmessage = ev => {
    let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
    if (document.hidden && (m.type === 'catalog' || m.type === 'admin')) return;
    if (m.type === 'catalog' && ME && ME.role === 'admin' && S.tab === 'admin' && S.adm === 'dash') later('adm', admRun, 300);
    else if (m.type === 'catalog') later('cat', async () => { if (S.tab === 'shop') { await loadShop().catch(() => { }); renderShop(); renderBuy(); } if (ME && ME.role === 'admin') { if (S.tab === 'admin') { if (S.adm === 'products') { window.CP && CP.kick(); } } loadSuppliers().then(updateSupChips).catch(() => { }); } });
    if (m.type === 'me' && m.what === 'topup' && typeof tpCur !== 'undefined' && tpCur && (!m.code || m.code === tpCur.code)) API.get('/api/topups/' + tpCur.code).then(r => { if (r.topup.status === 'paid' && typeof tpDone === 'function') tpDone(r); }).catch(() => { });
    if (m.type === 'me') later('me', async () => { await loadMe().catch(() => { }); applyMe(); renderBuy(); if (S.tab === 'history') { await loadMine().catch(() => { }); renderHist(); } if (S.tab === 'topup') { await loadMine().catch(() => { }); if (typeof tpHist === 'function') tpHist(); } }, 120);
    if (m.type === 'seen') { const u = USERS.find(x => x.id === m.id); if (u) { u.online = m.on; u.seen = Date.now(); if (S.tab === 'admin' && S.adm === 'users') later('seen', () => renderUsers(), 600); } return; }
    if (m.type === 'mail') { if (window.mailLive) mailLive(m); return; }
    if (m.type === 'zalo') { if (window.zaloLive) zaloLive(m); return; }
    if (m.type === 'team' && window.teamLive) later('team' + m.what, () => teamLive(m.what, m), m.what === 'chat' ? 20 : 150);
    if (m.type === 'admin' && ME && ME.role === 'admin') { later('adm', admRun, 300); if (window.ordLive) later('ordl', ordLive, 250); }
  };
}

