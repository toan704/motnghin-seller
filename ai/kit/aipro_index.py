#!/usr/bin/env python3
"""Chi muc re cho DECISIONS.md va REGRESSIONS.md (agent khong can doc nguyen file).
  python ai/kit/aipro_index.py                 ghi ai/rules/INDEX.md (1 dong/muc, co so dong)
  python ai/kit/aipro_index.py --find tu1 tu2  in day du chi cac muc khop (toi da 8)
Khong dau, khong phan biet hoa thuong. Chay lai sau khi sua DECISIONS.md hoac REGRESSIONS.md."""
import os, re, sys, unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FILES = ['DECISIONS.md', 'REGRESSIONS.md']

def fold(s):
    s = unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D'))
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()

def entries():
    out = []
    for fn in FILES:
        p = os.path.join(ROOT, 'ai', 'rules', fn)
        if not os.path.exists(p): continue
        L = open(p, encoding='utf-8').read().split('\n')
        i = 0
        while i < len(L):
            ln = L[i]
            if ln.startswith('## '):
                j = i + 1
                while j < len(L) and not L[j].startswith('## '): j += 1
                body = '\n'.join(L[i:j]).rstrip()
                m = re.match(r'## ([DR]-[\w-]+)\s*(.*)', ln)
                out.append(dict(file=fn, a=i + 1, b=i + len(body.split('\n')), id=m.group(1) if m else '#', title=(m.group(2) if m else ln[3:]).strip(), text=body))
                i = j; continue
            if ln.startswith('|') and not re.match(r'^\|\s*(-|ID|Ngay|Ngày)', ln):
                cells = [c.strip() for c in ln.strip('|').split('|')]
                if len(cells) >= 2 and cells[0]:
                    ident = cells[0] if re.match(r'[DR]-\d+', cells[0]) else cells[0] + ' ' + cells[1][:0]
                    title = cells[1] if re.match(r'[DR]-\d+', cells[0]) else cells[1]
                    out.append(dict(file=fn, a=i + 1, b=i + 1, id=ident, title=title, text=ln))
            i += 1
    return out

def short(s, n): s = re.sub(r'\s+', ' ', s); return s if len(s) <= n else s[:n - 1] + '…'

def write_index(es):
    lines = ['# INDEX (tao tu dong boi aipro_index.py; khong sua tay). Doc muc can: `python ai/kit/aipro_index.py --find tu_khoa`', '']
    for e in es:
        tag = 'D' if e['file'].startswith('D') else 'R'
        lines.append(f"{tag}:{e['a']} {short(e['id'], 14)} {short(e['title'], 62)}")
    p = os.path.join(ROOT, 'ai', 'rules', 'INDEX.md')
    open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    n = os.path.getsize(p)
    srcs = sum(os.path.getsize(os.path.join(ROOT, 'ai', 'rules', f)) for f in FILES if os.path.exists(os.path.join(ROOT, 'ai', 'rules', f)))
    print(f'INDEX.md: {len(es)} muc, {n} byte (nguon {srcs} byte)')

def find(words):
    ws = [fold(w) for w in words]
    scored = []
    for e in entries():
        t = fold(e['id'] + ' ' + e['text'])
        hits = sum(1 for w in ws if w in t)
        if hits: scored.append((hits, e))
    scored.sort(key=lambda x: -x[0])
    if not scored: print('Khong muc nao khop'); return
    for hits, e in scored[:8]:
        txt = e['text'] if e['a'] == e['b'] else short(e['text'], 700)
        print(f"[{e['file']}:{e['a']}-{e['b']}] {txt}\n")
    if len(scored) > 8: print(f'... con {len(scored) - 8} muc khop, them tu khoa de thu hep')

if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if a and a[0] == '--find': find(a[1:])
        else: write_index(entries())
    except BrokenPipeError:
        pass
