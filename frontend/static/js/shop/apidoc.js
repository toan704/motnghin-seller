'use strict';
(function () {
  const VER = '5.36.0', DIR = '/static/vendor/swagger/';
  let keys = null, fresh = '', ui = null, lib = null, sig = '', drawing = 0;

  function spec() {
    const t = s => (window.T ? T(s) : s);
    const S = (type, description, example, more) => ({ type, ...(description ? { description: t(description) } : {}), ...(example === undefined ? {} : { example }), ...more }), R = n => ({ $ref: '#/components/schemas/' + n });
    const O = (properties, required) => ({ type: 'object', properties, ...(required ? { required } : {}) }), A = items => ({ type: 'array', items }), ok = { ok: { type: 'boolean', example: true } };
    const ERR = { 400: 'Dữ liệu gửi chưa đúng, hoặc ví không đủ tiền', 401: 'Thiếu khóa hoặc khóa không đúng', 403: 'Khóa không có quyền này', 404: 'Không tìm thấy', 409: 'Mã ref này đã dùng cho một đơn khác', 429: 'Gọi quá nhanh, thử lại sau ít giây' };
    const res = (schema, codes) => ({ 200: { description: t('Thành công'), content: { 'application/json': { schema } } }, ...Object.fromEntries([401, ...codes, 429].sort().map(c => [c, { description: t(ERR[c]), content: { 'application/json': { schema: R('Error') } } }])) });
    const q = (name, schema, description, where) => ({ name, in: where || 'query', required: where === 'path', schema, description: t(description) }), PAGE = [q('page', { type: 'integer', default: 1, minimum: 1 }, 'Trang'), q('limit', { type: 'integer', default: 20, minimum: 1, maximum: 100 }, 'Số dòng mỗi trang')];
    const send = schema => ({ required: true, content: { 'application/json': { schema } } }), op = (tag, operationId, summary, description, responses, more) => ({ tags: [t(tag)], operationId, summary: t(summary), ...(description ? { description: t(description) } : {}), ...more, responses });
    const list = (key, item) => O({ ...ok, total: S('integer', 'Tổng số dòng', 128), page: S('integer', '', 1), ...(key === 'entries' ? { balance: S('integer', '', 1250000) } : {}), [key]: A(R(item)) });
    const ord = { code: S('string', 'Mã đơn', 'MN2612237387'), ref: S('string', 'Mã riêng bạn đã gửi', 'don-1001'), status: S('string', 'processing: đang lấy hàng. completed: đã giao. failed: không giao được, tiền đã hoàn vào ví', 'completed', { enum: ['processing', 'completed', 'failed'] }), product_id: S('integer', '', 3), product_name: S('string', '', 'CapCut Pro 30 ngày'), qty: S('integer', '', 1), delivered: S('integer', 'Số tài khoản đã giao', 1), unit_price: S('integer', '', 10000), total: S('integer', 'Tiền đã trừ', 10000), refund: S('integer', 'Tiền đã hoàn', 0), email: S('string', '', ''), created_at: S('integer', 'Giây Unix', 1798093666), warranty_until: S('integer', 'Hết bảo hành, giây Unix', 1800685666), error: S('string', 'Lý do khi đơn lỗi', '') };
    return {
      openapi: '3.0.3',
      info: { title: 'motnghin API', version: '1' },
      servers: [...new Set([SITE(), location.origin])].map(url => ({ url })),
      tags: ['Ví', 'Sản phẩm', 'Đơn hàng', 'Nạp tiền'].map(n => ({ name: t(n) })),
      paths: {
        '/api/v1/balance': { get: op('Ví', 'balance', 'Số dư', '', res(O({ ...ok, username: S('string', '', 'khach01'), balance: S('integer', 'Số tiền còn trong ví', 1250000) }), [])) },
        '/api/v1/wallet': { get: op('Ví', 'wallet', 'Lịch sử ví', '', res(list('entries', 'WalletEntry'), []), { parameters: PAGE }) },
        '/api/v1/products': { get: op('Sản phẩm', 'products', 'Danh sách sản phẩm', 'Giá trả về là giá theo hạng thành viên của bạn.', res(O({ ...ok, products: A(R('Product')) }), []), { parameters: [q('q', { type: 'string' }, 'Tìm theo tên hoặc sku'), q('in_stock', { type: 'boolean' }, 'Chỉ lấy hàng đang còn')] }) },
        '/api/v1/products/{id}': { get: op('Sản phẩm', 'product', 'Một sản phẩm', '', res(O({ ...ok, product: R('Product') }), [404]), { parameters: [q('id', { type: 'integer' }, 'Mã sản phẩm', 'path')] }) },
        '/api/v1/orders': {
          post: op('Đơn hàng', 'order', 'Mua hàng', 'Trừ tiền trong ví và trả tài khoản ngay. Bấm Execute ở đây là mua thật. Gửi lại cùng ref sẽ nhận đơn cũ, không trừ tiền hai lần.', res(O({ ...ok, duplicated: S('boolean', 'true khi ref đã có đơn từ trước', false), balance: S('integer', 'Số tiền còn trong ví', 1240000), order: R('Order') }), [400, 403, 404, 409]), { requestBody: send(R('NewOrder')) }),
          get: op('Đơn hàng', 'orders', 'Danh sách đơn', 'Không kèm tài khoản đã giao, muốn lấy thì xem từng đơn.', res(list('orders', 'OrderRow'), []), { parameters: [...PAGE, q('status', { type: 'string', enum: ['processing', 'completed', 'failed'] }, 'Lọc theo trạng thái'), q('ref', { type: 'string' }, 'Tìm theo mã riêng của bạn')] })
        },
        '/api/v1/orders/{code}': { get: op('Đơn hàng', 'get', 'Xem đơn', 'Đơn đang processing thì gọi lại mỗi 5 giây cho đến khi có kết quả.', res(O({ ...ok, order: R('Order') }), [404]), { parameters: [q('code', { type: 'string' }, 'Mã đơn', 'path')] }) },
        '/api/v1/topups': { post: op('Nạp tiền', 'topup', 'Tạo mã nạp', 'Trả về tài khoản nhận, nội dung chuyển khoản và ảnh QR.', res(O({ ...ok, topup: R('Topup') }), [400, 403]), { requestBody: send(O({ amount: S('integer', 'Số tiền muốn nạp', 100000) }, ['amount'])) }) },
        '/api/v1/topups/{code}': { get: op('Nạp tiền', 'topupGet', 'Xem mã nạp', '', res(O({ ...ok, balance: S('integer', '', 1350000), topup: R('Topup') }), [404]), { parameters: [q('code', { type: 'string' }, 'Mã nạp', 'path')] }) }
      },
      components: {
        schemas: {
          Product: O({ id: S('integer', 'Mã sản phẩm, dùng khi mua', 3), sku: S('string', '', 'CAPCUT-30'), name: S('string', '', 'CapCut Pro 30 ngày'), category: S('string', '', 'CapCut'), description: S('string', '', ''), image: S('string', '', ''), price: S('integer', 'Giá một tài khoản', 10000), stock: S('integer', 'Số mua được ngay', 64), max_qty: S('integer', 'Tối đa mỗi đơn', 20), need_email: S('boolean', 'true thì phải gửi email khi mua', false), warranty_days: S('integer', 'Số ngày bảo hành', 30) }),
          NewOrder: O({ product_id: S('integer', 'Mã sản phẩm', 3), qty: S('integer', 'Số lượng', 1, { default: 1, minimum: 1 }), ref: S('string', 'Mã riêng của bạn cho đơn này', 'don-1001', { maxLength: 64 }), email: S('string', 'Chỉ cần khi sản phẩm có need_email', '') }, ['product_id', 'ref']),
          Order: O({ ...ord, accounts: { type: 'array', description: t('Tài khoản đã giao'), items: { type: 'string' }, example: ['taikhoan@mail.com|matkhau'] } }), OrderRow: O(ord),
          Topup: O({ code: S('string', 'Mã nạp', 'K7M2QX9P4A'), status: S('string', 'pending: chờ chuyển khoản. paid: đã vào ví. expired: hết hạn', 'pending', { enum: ['pending', 'paid', 'expired'] }), amount: S('integer', '', 100000), bonus: S('integer', 'Tiền thưởng', 0), credited: S('integer', 'Số tiền đã vào ví', 0), bank: S('string', '', 'Vietcombank'), account: S('string', '', '0988100001'), owner: S('string', '', 'NGUYEN VAN A'), content: S('string', 'Nội dung chuyển khoản, ghi đúng từng chữ', 'K7M2QX9P4A'), qr: S('string', 'Ảnh QR', ''), created_at: S('integer', 'Giây Unix', 1798093666), expires_at: S('integer', 'Giây Unix', 1798093966), paid_at: S('integer', 'Giây Unix', 0) }),
          WalletEntry: O({ amount: S('integer', 'Âm là tiền ra', -10000), balance_after: S('integer', 'Số dư sau giao dịch', 1240000), kind: S('string', '', 'order'), ref: S('string', 'Mã đơn hoặc mã nạp', 'MN2612237387'), created_at: S('integer', 'Giây Unix', 1798093666) }),
          Error: O({ ok: { type: 'boolean', example: false }, error: S('string', 'Lý do, đọc được ngay', 'Khóa API không đúng hoặc đã bị xóa'), code: S('string', 'Mã lỗi để bot xử lý', 'bad_key') })
        }
      }
    };
  }

  function keyBox() {
    const k = keys && keys[0], b = (c, t, i, f) => `<button type="button" class="btn ${c} btn-sm" ${f}>${ic(i, 14)}${t}</button>`;
    const act = !ME ? b('btn-primary', 'Đăng nhập để tạo khóa', 'login', `onclick="openAuth('login')"`) : !keys || fresh ? '' : !k ? b('btn-primary', 'Tạo khóa API', 'key', 'id="akGo" onclick="apiNew()"')
      : `<span class="ap-k1"><code>${esc(k.hint)}</code><small class="tnum">${k.last_at ? 'Dùng ' + dt(k.last_at * 1000) : 'Chưa dùng'}</small></span>${b('btn-ghost', 'Đổi khóa', 'refresh-cw', 'id="akGo" onclick="apiSwap()"')}<button type="button" class="icon-btn" onclick="apiDel()" aria-label="Xóa khóa" data-tip="Xóa khóa">${ic('trash-2', 15)}</button>`;
    return `<div class="ap-h"><div><h1>Tài liệu API</h1><p>Xem sản phẩm, mua hàng, nạp ví từ web hoặc bot của bạn.</p></div><div class="ap-a">${act}</div></div>${fresh ? `<div class="ap-key"><code id="akVal">${esc(fresh)}</code>${b('btn-primary', 'Sao chép', 'copy', `onclick="copyTxt(document.getElementById('akVal').textContent)"`)}</div><p class="ap-w">Cất khóa ngay, rời trang là không xem lại được.</p>` : ''}`;
  }
  const keyDraw = () => { const b = document.getElementById('apKeys'); if (b) b.innerHTML = keyBox(); };
  const js = () => new Promise((ok, no) => { if (window.SwaggerUIBundle) return ok(); const s = document.createElement('script'); s.src = DIR + 'swagger-ui-bundle.js?v=' + VER; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  const load = () => lib || (lib = Promise.all([js(), fetch(DIR + 'swagger-ui.css?v=' + VER).then(r => { if (!r.ok) throw r; return r.text(); })]).then(x => x[1]).catch(e => { lib = null; throw e; }));
  const theme = () => { const w = document.getElementById('apSw'), r = w && w.shadowRoot && w.shadowRoot.querySelector('.sw-t'); if (r) r.classList.toggle('dark-mode', document.documentElement.getAttribute('data-theme') === 'dark'); };
  new MutationObserver(theme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  const FIT = `:host{display:block}.sw-t{min-height:100%}.swagger-ui,.swagger-ui :is(.info .title,.info p,.info li,.opblock-tag,.opblock-summary-description,.opblock-description-wrapper p,.btn,table thead tr td,table thead tr th,.parameter__name,.parameter__type,.response-col_status,.response-col_links,.tab li,.scheme-container,.servers>label,select,label,.dialog-ux .modal-ux-header h3,.dialog-ux .modal-ux-content p,.dialog-ux .modal-ux-content h4,.opblock-section-header h4,.responses-inner h4,.responses-inner h5,section.models h4,.model-title,.renderedMarkdown p,.auth-container,input){font-family:Inter,system-ui,sans-serif}.swagger-ui .wrapper{max-width:1200px;margin:0;padding:0 28px}.swagger-ui .info{margin:28px 0 20px}.swagger-ui .info .title{font-size:26px}.swagger-ui :is(.scheme-container,.try-out){display:none}.swagger-ui .information-container.wrapper{padding:0;max-width:none}.swagger-ui .opblock-tag{font-size:18px}.swagger-ui .opblock .opblock-summary-path{max-width:none}.swagger-ui .dialog-ux .modal-ux{border-radius:12px}slot{display:block}@media(max-width:900px){.swagger-ui .wrapper{padding:0 16px}.swagger-ui .opblock .opblock-summary{flex-wrap:wrap}.swagger-ui .opblock .opblock-summary-method{min-width:64px;padding:6px 0}.swagger-ui .opblock .opblock-summary-path{font-size:13px;overflow-wrap:anywhere}.swagger-ui .info{margin:18px 0 14px}.swagger-ui .info .title{font-size:22px}.swagger-ui .opblock-body :is(table,.table-container){max-width:100%}}@media(max-width:600px){.swagger-ui .opblock .opblock-summary-description{display:none}}@media(min-width:601px) and (max-width:1500px){.swagger-ui .wrapper{padding-right:92px}}`;
  const SLOT = sys => ({ wrapComponents: { InfoContainer: () => () => sys.React.createElement('slot', { name: 'keys' }) } });
  const send = r => { if (/\/api\/v1\//.test(r.url)) r.headers.Authorization = 'Bearer ' + (fresh || 'KHOA_CUA_BAN'); return r; };
  let sure = false;
  const ask = e => {
    const b = e.target.closest && e.target.closest('.execute'); if (!b || sure || !b.closest('[id$="-order"]')) return; e.stopPropagation(); e.preventDefault();
    confirmBox({ title: 'Mua thật?', body: 'Lệnh này trừ tiền trong ví và giao tài khoản thật.', ok: 'Mua', onOk: () => { sure = true; b.click(); sure = false; } });
  };

  window.apiDraw = async function () {
    const h = document.getElementById('apBody'); if (!h) return; const n = ++drawing, s = [window.LANG ? LANG() : 'vi', (PUB && PUB.public_url) || ''].join('|');
    if (!document.getElementById('apSw') || sig !== s) {
      ui = null; sig = s; h.innerHTML = `<div id="apSw"><section id="apKeys" slot="keys">${keyBox()}</section><div class="sw-sk" aria-hidden="true">${'<i class="skl"></i>'.repeat(9)}</div></div>`;
      let css; try { css = await load(); } catch (e) { sig = ''; toast('Chưa tải được tài liệu API, thử lại sau ít giây', 1); return; }
      const w = document.getElementById('apSw'); if (n !== drawing && w.shadowRoot) return;
      const r = w.shadowRoot || w.attachShadow({ mode: 'open' }); r.addEventListener('click', ask, true); r.innerHTML = `<style>${css.replace(/html\.dark-mode/g, '.dark-mode')}</style><style>${FIT}</style><div class="sw-t"><div></div></div>`; theme();
      ui = SwaggerUIBundle({ spec: spec(), domNode: r.querySelector('.sw-t > div'), plugins: [SLOT], docExpansion: 'list', defaultModelsExpandDepth: 0, displayRequestDuration: true, tryItOutEnabled: true, requestInterceptor: send, validatorUrl: null });
    }
    keyDraw(); if (ME) { try { keys = (await API.get('/api/me/keys')).keys; keyDraw(); } catch (e) { toast(e.message, 1); } }
  };
  document.addEventListener('pointerover', e => { if (!lib && e.target.closest && e.target.closest('.rl[onclick*="\'api\'"]')) load().catch(() => {}); });
  window.apiTo = id => { const w = document.getElementById('apSw'), b = w && w.shadowRoot && w.shadowRoot.querySelector(`[id^="operations-"][id$="-${id}"]`); if (!b) return false; if (!b.classList.contains('is-open')) b.querySelector('.opblock-summary-control').click(); b.scrollIntoView({ block: 'start' }); return true; };
  let busy = false;
  window.apiNew = async swap => {
    if (busy) return; busy = true; const go = document.getElementById('akGo'); if (go) go.disabled = true;
    try { const d = await API.post('/api/me/keys', { replace: !!swap }); keys = d.keys; fresh = d.key; } catch (e) { toast(e.message, 1); }
    busy = false; keyDraw();
  };
  window.apiSwap = () => confirmBox({ title: 'Đổi khóa?', body: 'Khóa cũ ngừng ngay, web hoặc bot đang nối phải dán khóa mới.', ok: 'Đổi khóa', danger: true, onOk: () => apiNew(true) });
  window.apiDel = () => confirmBox({ title: 'Xóa khóa này?', body: 'Web hoặc bot đang dùng khóa này sẽ ngừng kết nối ngay.', ok: 'Xóa', danger: true, onOk: async () => { try { for (const k of keys) keys = (await API.del('/api/me/keys/' + k.id)).keys; fresh = ''; keyDraw(); toast('Đã xóa khóa'); } catch (e) { toast(e.message, 1); } } });
  const _go = go; go = window.go = function (tab) { if (fresh && tab !== 'api') fresh = ''; return _go.apply(this, arguments); };
})();
