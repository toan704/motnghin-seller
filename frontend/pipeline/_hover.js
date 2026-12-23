// Bọc mọi quy tắc :hover vào @media (hover:hover) để màn cảm ứng không bị kẹt trạng thái hover sau khi chạm.
const postcss = require('/tmp/pc/node_modules/postcss'); const fs = require('fs');
let total = 0;
for (const f of process.argv.slice(2)) {
  const root = postcss.parse(fs.readFileSync(f, 'utf8'));
  root.walkRules(rule => {
    if (rule.parent && rule.parent.type === 'atrule' && /keyframes/.test(rule.parent.name)) return;
    for (let p = rule.parent; p; p = p.parent) if (p.type === 'atrule' && p.name === 'media' && /hover\s*:\s*hover/.test(p.params)) return;
    const sels = rule.selectors, hov = sels.filter(s => /:hover/.test(s)), rest = sels.filter(s => !/:hover/.test(s));
    if (!hov.length) return;
    const clone = rule.clone({ selector: hov.join(', ') });
    const m = postcss.atRule({ name: 'media', params: '(hover: hover)' }); m.append(clone);
    rule.after(m);
    if (rest.length) rule.selector = rest.join(', '); else rule.remove();
    total++;
  });
  fs.writeFileSync(f, root.toString());
}
console.error('hover rules wrapped', total);
