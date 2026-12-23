// Chuyển một tệp CSS dùng !important sang lớp cascade: phần thường vào @layer <tên>, phần từng là !important vào @layer imp (giữ nguyên thứ tự và độ cụ thể).
const postcss = require('/tmp/pc/node_modules/postcss'); const fs = require('fs');
const [,, inp, out, name] = process.argv;
const root = postcss.parse(fs.readFileSync(inp, 'utf8'));
const imp = postcss.root();
const chain = r => { const a = []; for (let p = r.parent; p && p.type !== 'root'; p = p.parent) a.unshift(p); return a; };
let moved = 0;
root.walkRules(rule => {
  if (rule.parent && rule.parent.type === 'atrule' && /keyframes/.test(rule.parent.name)) return;
  const ds = rule.nodes.filter(n => n.type === 'decl' && n.important);
  if (!ds.length) return;
  let tgt = imp;
  for (const at of chain(rule)) {
    let last = tgt.nodes && tgt.nodes[tgt.nodes.length - 1];
    if (last && last.type === 'atrule' && last.name === at.name && last.params === at.params && last.__k === at) tgt = last;
    else { const c = postcss.atRule({ name: at.name, params: at.params }); c.__k = at; tgt.append(c); tgt = c; }
  }
  const nr = postcss.rule({ selector: rule.selector }); tgt.append(nr);
  ds.forEach(d => { nr.append(postcss.decl({ prop: d.prop, value: d.value })); d.remove(); moved++; });
});
root.walkRules(r => { if (!r.nodes.length) r.remove(); });
root.walkAtRules(a => { if (a.nodes && !a.nodes.length && a.name !== 'layer') a.remove(); });
const body = root.toString().trim(), ib = imp.toString().trim();
fs.writeFileSync(out, `@layer ${name}{\n${body}\n}\n@layer imp{\n${ib}\n}\n`);
console.error(name, 'moved', moved);
