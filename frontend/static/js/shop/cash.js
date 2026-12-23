(function () {
  let CF = null;
  const sgn = v => (v > 0 ? '+' : v < 0 ? '-' : '') + fmt(Math.abs(v));
  const okChip = ok => ok ? `<span class="biz-ok" data-tip="Khớp">${ic('check', 14)}</span>` : `<span class="biz-bad" data-tip="Lệch">${ic('alert', 14)}</span>`;
  window.cashLoad = async function () {
    CF = await API.get('/api/admin/cashflow?' + qs({ from: secs(RANGE.from), to: secs(RANGE.to) }));
    return CF;
  };
  window.cashData = () => CF;
  window.cashHead = () => ['Hạng mục đối soát', 'Số liệu đơn hàng', 'Sổ ví', 'Chênh lệch', 'Kết quả'];
  window.cashRows = function () {
    if (!CF) return '';
    const r = CF.range, a = CF.all, n = CF.now, inAll = a.topup + a.bonus + a.adjust;
    const row = (l, x, y, ok, note) => { const d = x - y; return `<tr><td data-t="1">${l}${note ? `<div class="muted" style="font-size:12px;font-weight:400">${note}</div>` : ''}</td><td class="num tnum">${fmt(x)}</td><td class="num tnum">${fmt(y)}</td><td class="num tnum${d ? ' neg' : ''}">${d ? sgn(d) : '0'}</td><td class="num">${okChip(ok)}</td></tr>`; };
    let h = row('Doanh thu trong kỳ', r.revenue, r.ledger_revenue, r.ledger_revenue === r.revenue, 'Mua trừ hoàn so với dòng ghi trong sổ ví');
    h += row('Tiền khách còn trong ví', inAll - a.revenue, n.balance, inAll - a.revenue === n.balance, 'Nạp, thưởng, điều chỉnh trừ doanh thu so với số dư thực');
    h += CF.checks.map(x => row(x.k, x.a, x.b, x.ok)).join('');
    return h;
  };
  window.cashBalanced = () => !!CF && CF.balanced && CF.range.ledger_revenue === CF.range.revenue;
})();
