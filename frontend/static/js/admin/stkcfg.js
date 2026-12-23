(function () {
  var T = 0;
  function cur() { return Object.assign({}, (window.PUB && PUB.stk) || {}); }
  function pane() {
    const K = window.stkKinds || {};
    return '<div id="stkSec">' + SEC('sparkles', 'Sticker bảo hành', `<div class="muted" style="font-size:13px;margin-bottom:12px">Hiện trong yêu cầu hỗ trợ khi nhận và khi đóng yêu cầu.</div><div class="stk-cfg">${Object.keys(K).map(k => {
      const c = stkCfg(k);
      return `<div class="stk-cfg-i" data-k="${k}">${stkHtml(k, '')}<small>${esc(K[k].name)}</small><input class="inp no-ico" maxlength="28" value="${esc(c.text)}" placeholder="${esc(K[k].text)}" oninput="stkSet('${k}','text',this.value)" aria-label="Chữ sticker"><div class="stk-cfg-a"><button type="button" class="btn btn-ghost btn-sm" onclick="stkPick('${k}')">${ic('upload', 13)}Đổi hình</button>${c.img ? `<button type="button" class="btn btn-ghost btn-sm" onclick="stkSet('${k}','img','')">Mặc định</button>` : ''}</div></div>`;
    }).join('')}</div>`) + '</div>';
  }
  window.stkSet = function (k, f, v) {
    const s = cur(); s[k] = Object.assign({ text: '', img: '' }, s[k] || {}); s[k][f] = v; PUB.stk = s;
    clearTimeout(T); T = setTimeout(async () => { try { await API.put('/api/admin/settings', { stk: PUB.stk }); } catch (e) { toast(e.message, 1); } }, 600);
    if (f === 'img') { const el = document.getElementById('stkSec'); if (el) el.outerHTML = pane(); }
    else { const i = document.querySelector('.stk-cfg-i[data-k="' + k + '"] .sp-stk2 > b'); if (i) i.textContent = v || stkKinds[k].text; }
  };
  window.stkPick = function (k) {
    const f = document.createElement('input'); f.type = 'file'; f.accept = 'image/png,image/jpeg,image/webp';
    f.onchange = () => {
      const file = f.files[0]; if (!file) return; const r = new FileReader();
      r.onload = () => { const im = new Image(); im.onload = async () => {
        const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), sc = Math.min(n / im.width, n / im.height), w = im.width * sc, h = im.height * sc; x.drawImage(im, (n - w) / 2, (n - h) / 2, w, h);
        try { const d = await API.post('/api/admin/upload', { data: c.toDataURL('image/png') }); stkSet(k, 'img', d.url); } catch (e) { toast(e.message, 1); }
      }; im.onerror = () => toast('Không đọc được ảnh', 1); im.src = r.result; };
      r.readAsDataURL(file);
    }; f.click();
  };
  if (window.PANES && PANES.shop) { const o = PANES.shop; PANES.shop = function () { return o() + pane(); }; }
})();

(function () {
  var R = null, T = 0;
  const F = [['cost_alert_pct', 'Giá nhập đổi từ', '%', 1, 90, 'Báo khi giá nhập tăng hoặc giảm từ mức này.'], ['cost_drop_pct', 'Giảm sâu từ', '%', 5, 90, 'Báo kèm gợi ý đẩy hàng: hạ giá bán, đưa lên khuyến mãi.'], ['cost_fast_n', 'Đổi dồn dập', 'lần', 2, 20, 'Số lần đổi giá của một mã trong khoảng thời gian bên dưới.'], ['cost_fast_hours', 'Trong vòng', 'giờ', 1, 168, '']];
  function box() {
    const r = R || {};
    return '<div id="pwBox">' + SEC('trending-up', 'Cảnh báo giá nhập', `<div class="opt-row line" onclick="pwSet('cost_watch',${r.cost_watch === false})"><span class="ol">Báo khi giá nhập đổi bất thường</span><span class="switch ${r.cost_watch === false ? '' : 'on'}" role="switch" tabindex="0" aria-checked="${r.cost_watch !== false}"></span></div>
      <div class="row2">${F.map(([k, l, u, , , d]) => `<div class="fg"><label for="pw_${k}">${l}</label><div class="sfx"><input id="pw_${k}" class="inp no-ico tnum" inputmode="numeric" value="${esc(r[k] ?? '')}" oninput="pwSet('${k}',this.value)"><span>${u}</span></div></div>`).join('')}</div>`) + '</div>';
  }
  window.pwSet = function (k, v) {
    R = Object.assign({}, R || {}); R[k] = k === 'cost_watch' ? !!v : (parseInt(String(v).replace(/\D/g, ''), 10) || 0);
    clearTimeout(T); T = setTimeout(async () => { try { const b = { cost_watch: R.cost_watch !== false }; F.forEach(([x]) => { if (R[x]) b[x] = R[x]; }); await API.put('/api/admin/settings', { risk: b }); } catch (e) { toast(e.message, 1); } }, 700);
    if (k === 'cost_watch') { const e = document.getElementById('pwBox'); if (e) e.outerHTML = box(); window.cfgPick && cfgPick(); }
  };
  window.pwLoad = async function () { try { const d = await API.get('/api/admin/settings'); R = d.settings.risk; const e = document.getElementById('pwBox'); if (e) e.outerHTML = box(); window.cfgPick && cfgPick(); } catch (e) { } };
  if (window.PANES && PANES.tg) { const o = PANES.tg; PANES.tg = function () { setTimeout(pwLoad, 50); return o() + box(); }; }
})();

(function () {
  function put() {
    const b = document.getElementById('btnSync'); if (!b || document.getElementById('btnStock')) return !!b;
    const n = document.createElement('button'); n.type = 'button'; n.className = 'btn btn-ghost btn-sm'; n.id = 'btnStock';
    n.innerHTML = `${ic('plus', 13)}Thêm sản phẩm`;
    n.onclick = () => prodAdd();
    b.parentNode.insertBefore(n, b); return true;
  }
  let t = 0; const iv = setInterval(() => { if (put() || ++t > 40) clearInterval(iv); }, 250);
})();
