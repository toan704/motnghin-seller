#!/usr/bin/env python3
"""Kiem ke agent trong .claude/agents: chi phi uoc tinh va vi pham chinh sach token.
Dung: python ai/kit/agent_audit.py [thu_muc_du_an]   (thoat 1 neu co vi pham)
Uoc tinh token = so byte / 4 (cung mot thuoc do cho moi lan so sanh)."""
import os, re, sys
root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..'))
ad = os.path.join(root, '.claude', 'agents')
ALLOWED = {'haiku', 'sonnet'}
tok = lambda s: len(s.encode('utf-8')) // 4
rows, bad, eager = [], [], 0
for f in sorted(os.listdir(ad)) if os.path.isdir(ad) else []:
    if not f.endswith('.md'): continue
    t = open(os.path.join(ad, f), encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', t, re.S)
    if not m: bad.append(f'{f}: thieu frontmatter'); continue
    fm = dict(re.findall(r'^(\w+):\s*(.*)$', m.group(1), re.M)); body = m.group(2)
    d = fm.get('description', ''); e = tok(fm.get('name', '') + d) + 10; eager += e
    rows.append((f[:-3], fm.get('model', '?'), e, tok(t)))
    if fm.get('model') not in ALLOWED: bad.append(f"{f}: model '{fm.get('model')}' (chi haiku/sonnet)")
    if re.search(r'PROACTIVELY|MUST BE USED|Automatically activated', d, re.I): bad.append(f'{f}: mo ta tu goi (PROACTIVELY/MUST BE USED)')
    if 'maxTurns' not in fm: bad.append(f'{f}: thieu maxTurns')
    if tok(t) > 1200: bad.append(f'{f}: than {tok(t)} token (> 1200)')
print(f"{'agent':22}{'model':8}{'mo ta':>7}{'ca file':>9}   (token uoc tinh)")
for r in rows: print(f'{r[0]:22}{r[1]:8}{r[2]:>7}{r[3]:>9}')
print(f'{len(rows)} agent | luon nap vao moi phien (mo ta): ~{eager} token | tong than neu goi het: ~{sum(r[3] for r in rows)} token')
for b in bad: print('VI PHAM', b)
sys.exit(1 if bad else 0)
