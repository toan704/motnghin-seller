# Stress report

5000 khach, 30000 don, 60000 giao dich vi, 30k audit, 20k tin nhan. Nguong: {'api_p95': 400, 'kb': 1500, 'render': 1500, 'dom_page': 4500, 'dom_total': 12000, 'longtask': 300}

## API
| endpoint | code | p50 ms | p95 ms | KB |
|---|---|---|---|---|
| /api/admin/overview | 200 | 33 | 33 | 3 |
| /api/admin/users | 200 | 358 | 380 | 1417 |
| /api/admin/orders | 200 | 11 | 12 | 7 |
| /api/admin/products | 200 | 285 | 302 | 15 |
| /api/admin/warranty | 200 | 9 | 10 | 6 |
| /api/admin/biz | 200 | 1671 | 1700 | 884 |
| /api/admin/bank | 200 | 29 | 31 | 100 |
| /api/admin/audit | 200 | 14 | 14 | 38 |
| /api/admin/cashflow | 200 | 225 | 250 | 420 |
| /api/admin/risk | 200 | 328 | 372 | 381 |
| /api/admin/settings | 200 | 3 | 4 | 3 |
| /api/admin/users?q=big_12 | 200 | 262 | 262 | 1417 |
| /api/admin/orders?q=BG0000 | 200 | 12 | 12 | 7 |
| /api/admin/audit?limit=50 | 200 | 10 | 10 | 38 |

## Render
| khung | trang | ms | DOM (tang) | long-task ms | hang | heap MB |
|---|---|---|---|---|---|---|
| pc | dash | 1005 | 2534 (+242) | 0 | 3 | 10 |
| pc | users | 622 | 4663 (+2129) | 0 | 44 | 10 |
| pc | orders | 897 | 4763 (+100) | 0 | 47 | 10 |
| pc | products | 1108 | 5254 (+491) | 0 | 61 | 10 |
| pc | sup | 418 | 6366 (+1112) | 0 | 61 | 10 |
| pc | biz | 458 | 6469 (+103) | 0 | 63 | 10 |
| pc | tx | 257 | 6485 (+16) | 0 | 64 | 10 |
| pc | cfg | 1147 | 7901 (+1416) | 0 | 84 | 10 |
| mobile | dash | 1398 | 2528 (+238) | 124 | 3 | 10 |
| mobile | users | 2580 | 4657 (+2129) | 155 | 44 | 10 |
| mobile | orders | 870 | 4757 (+100) | 0 | 47 | 10 |
| mobile | products | 724 | 5248 (+491) | 106 | 61 | 10 |
| mobile | sup | 438 | 6104 (+856) | 136 | 61 | 10 |
| mobile | biz | 782 | 6207 (+103) | 55 | 63 | 10 |
| mobile | tx | 317 | 6223 (+16) | 0 | 64 | 10 |
| mobile | cfg | 1606 | 7639 (+1416) | 236 | 84 | 10 |

## Tai dong thoi
- {'sse': 150, 'prod_p50': 36, 'prod_p95': 74, 'prod_err': 0, 'prod_rps': 84, 'adm_p95': 679, 'adm_err': 0}

## Cuon
- pc: 62 khung/giay
- mobile: 63 khung/giay

## Loi
khong co
