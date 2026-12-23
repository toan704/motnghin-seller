const fs = require('fs');
const path = require('path');
const acorn = require('./node_modules/acorn');

const ROOT = path.join(__dirname, '..', 'static');

function walk(dir, ext, out = []) {
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    if (fs.statSync(full).isDirectory()) walk(full, ext, out);
    else if (name.endsWith(ext)) out.push(full);
  }
  return out;
}

function stripJs(src) {
  const comments = [];
  acorn.parse(src, { ecmaVersion: 'latest', onComment: comments });
  let out = '';
  let pos = 0;
  for (const c of comments) {
    let start = c.start;
    let end = c.end;
    const lineStart = src.lastIndexOf('\n', start - 1) + 1;
    let lineEnd = src.indexOf('\n', end);
    if (lineEnd < 0) lineEnd = src.length;
    const wholeLine = !src.slice(lineStart, start).trim() && !src.slice(end, lineEnd).trim();
    out += src.slice(pos, wholeLine ? lineStart : start).replace(wholeLine ? /$^/ : /[ \t]+$/, '');
    pos = wholeLine ? Math.min(lineEnd + 1, src.length) : end;
    if (!wholeLine && c.type === 'Block' && c.value.includes('\n')) out += '\n';
  }
  out += src.slice(pos);
  return out.replace(/[ \t]+$/gm, '').replace(/\n{3,}/g, '\n\n');
}

function stripCss(src) {
  return src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/[ \t]+$/gm, '').replace(/\n{3,}/g, '\n\n');
}

function stripHtml(src) {
  return src.replace(/<!--(?!\[if)[\s\S]*?-->/g, '').replace(/[ \t]+$/gm, '').replace(/\n{3,}/g, '\n\n');
}

function tokens(src) {
  return [...acorn.tokenizer(src, { ecmaVersion: 'latest' })].map((t) => t.type.label + ':' + (t.value === undefined ? '' : String(t.value)));
}

const targets = process.argv.slice(2);
const files = targets.length ? targets : [...walk(ROOT, '.js'), ...walk(ROOT, '.css'), path.join(ROOT, 'index.html')];
let saved = 0;
for (const f of files) {
  const src = fs.readFileSync(f, 'utf8');
  let out;
  if (f.endsWith('.js')) {
    out = stripJs(src);
    const a = tokens(src).join('|');
    const b = tokens(out).join('|');
    if (a !== b) throw new Error('token mismatch after stripping: ' + f);
  } else if (f.endsWith('.css')) out = stripCss(src);
  else out = stripHtml(src);
  saved += src.length - out.length;
  if (out !== src) fs.writeFileSync(f, out);
}
console.log('stripped comments, saved', saved, 'bytes');
