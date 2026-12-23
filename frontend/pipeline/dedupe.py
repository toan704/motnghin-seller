import re

p = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "static" / "css" / "app.css")
css = open(p).read()
chunks = []
depth = 0
cur = ""
for ch in css:
    cur += ch
    if ch == "{":
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth == 0:
            chunks.append(cur)
            cur = ""
tail = cur


def parse(chunk):
    sel, body = chunk.split("{", 1)
    return sel, body.rsplit("}", 1)[0]


decl_re = re.compile(r"\s*([-\w]+)\s*:([^;]+);?")
info = {}
for i, c in enumerate(chunks):
    if c.lstrip().startswith("@") or "{" in c.split("{", 1)[1]:
        continue
    sel, body = parse(c)
    sel = " ".join(sel.split())
    info[i] = (sel, [(m.group(1), m.group(2).strip()) for m in decl_re.finditer(body)])
last = {}
for i, (sel, ds) in info.items():
    for k, v in ds:
        last.setdefault((sel, k), []).append((i, v))
removed = 0
newchunks = list(chunks)
for i, (sel, ds) in info.items():
    keep = []
    for k, v in ds:
        occ = last[(sel, k)]
        later = [(j, vv) for j, vv in occ if j > i]
        drop = False
        if later:
            imp = v.endswith("!important")
            if not imp or any(vv.endswith("!important") for j, vv in later):
                drop = True
        if drop:
            removed += 1
        else:
            keep.append((k, v))
    if len(keep) != len(ds):
        s0 = chunks[i].split("{", 1)[0]
        newchunks[i] = (
            (s0 + "{ " + "; ".join(f"{k}: {v}" for k, v in keep) + ("; " if keep else "") + "}\n") if keep else ""
        )
open(p, "w").write("".join(newchunks) + tail)
print("removed declarations:", removed)
