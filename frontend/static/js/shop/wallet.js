(function () {
  const TYPES = [['', 'Loại'], ['topup', 'Nạp tiền'], ['order', 'Mua hàng'], ['refund', 'Hoàn tiền'], ['adjust', 'Điều chỉnh']];
  const LBL = { topup: 'Nạp tiền', bonus: 'Thưởng', order: 'Mua hàng', refund: 'Hoàn tiền', adjust: 'Điều chỉnh' };
  var fetched = 0;
  const KIND = { topup: ['banknote', 'Nạp tiền'], bonus: ['gift', 'Thưởng'], order: ['receipt', 'Mua hàng'], refund: ['rotate-ccw', 'Hoàn tiền'], adjust: ['pen-line', 'Điều chỉnh'] };
  window.walKind = k => { const o = KIND[k] || ['wallet', k]; return `<span class="wk wk-${KIND[k] ? k : 'adjust'}">${ic(o[0], 13)}${o[1]}</span>`; };
  window.walAmt = n => `<span class="wk-amt ${n > 0 ? 'in' : n < 0 ? 'out' : ''}">${n > 0 ? '+' : n < 0 ? '\u2212' : ''}${fmt(Math.abs(n))}</span>`;
  window.walTopupBal = ref => { const L = (window.MYW && MYW.ledger) || [], t = L.find(x => x.kind === 'topup' && x.ref === ref); if (!t) return null; const b = L.find(x => x.kind === 'bonus' && x.ref === ref); return { before: t.balance_after - t.amount, after: b ? b.balance_after : t.balance_after }; };

  function rows() {
    const L = ((window.MYW && MYW.ledger) || []).slice(), out = [];
    for (let i = 0; i < L.length; i++) {
      const x = L[i], nx = L[i + 1];
      if (x.kind === 'bonus' && nx && nx.kind === 'topup' && nx.ref === x.ref) {
        out.push({ ts: ms(nx.created_at), kind: 'topup', ref: x.ref, note: 'Gồm thưởng ' + fmt(x.amount), amt: nx.amount + x.amount, before: nx.balance_after - nx.amount, after: x.balance_after }); i++; continue;
      }
      out.push({ ts: ms(x.created_at), kind: x.kind, ref: x.ref || '', note: x.note || '', amt: x.amount, before: x.balance_after - x.amount, after: x.balance_after });
    }
    return out;
  }
  function body() {
    const f = kit.tstate('hTF'), l = rows().filter(r => (!f.st || r.kind === f.st) && kit.inRange(r.ts, f.rg) && (!f.q || (r.ref + ' ' + r.note + ' ' + (LBL[r.kind] || '') + ' ' + Math.abs(r.amt)).toLowerCase().includes(f.q)));
    kit.tcount('hTF', l.length, 'biến động');
    const th = document.querySelector('#tBody') && document.querySelector('#tBody').closest('table').querySelector('thead tr');
    if (th && !th.dataset.w) { th.dataset.w = 1; th.innerHTML = '<th>Thời gian</th><th>Loại</th><th>Nội dung</th><th class="num">Thay đổi</th><th class="num">Số dư trước</th><th class="num">Số dư sau</th>'; }
    $('#tBody').innerHTML = l.length ? l.map(r => {
      const code = /^MN/.test(r.ref) ? `<button class="cell-link tnum" onclick="openOrder('${esc(r.ref)}',false)">${esc(r.ref)}</button>` : (r.ref ? `<span class="tnum">${esc(r.ref)}</span>` : '');
      return `<tr><td class="tnum muted nowrap">${dt(r.ts)}</td><td class="nowrap">${walKind(r.kind)}</td><td>${code}${r.note ? ` <span class="muted">${esc(r.note)}</span>` : ''}</td><td class="num nowrap">${walAmt(r.amt)}</td><td class="num tnum muted wk-bf">${fmt(r.before)}</td><td class="num tnum wk-af">${fmt(r.after)}</td></tr>`;
    }).join('') : emptyRow(6, "Chưa có biến động ví");
  }
  async function refresh() { if (!ME || Date.now() - fetched < 4000) return; fetched = Date.now(); try { const w = await API.get('/api/wallet'); MYW = w; body(); } catch (e) { } }
  function wrap() {
    if (typeof renderHist !== 'function' || renderHist._wal) return;
    const orig = renderHist;
    renderHist = function () {
      if (ME && LOAD.mine) {
        const tf = $('#hTF'); if (tf && !tf.dataset.wal) { tf.dataset.wal = 1; tf.dataset.on = 1; kit.tbarInit('hTF', 'Tìm nội dung, số tiền', TYPES, renderHist); }
        const h2 = document.querySelector('#histTopups .card-hdr h2'); if (h2) h2.textContent = 'Biến động ví';
        document.querySelectorAll('.adm-tab').forEach(b => { if (/histTab\('topups'/.test(b.getAttribute('onclick') || '')) { const t = [...b.childNodes].find(n => n.nodeType === 3); if (t) t.textContent = 'Ví'; } });
      }
      orig.apply(this, arguments);
      if (ME && LOAD.mine) { body(); refresh(); }
    };
    renderHist._wal = 1;
  }
  wrap(); document.addEventListener('DOMContentLoaded', wrap);
})();
