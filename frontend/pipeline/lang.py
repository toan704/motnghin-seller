"""Dựng gói ngôn ngữ từ lang.tsv (vi, en, th). Sửa bản dịch ở lang.tsv rồi chạy lại. ¤ là chỗ điền số hoặc tên."""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent / "static" / "js" / "lang"
OUT.mkdir(exist_ok=True)
rows = [x.split("\t") for x in (HERE / "lang.tsv").read_text(encoding="utf-8").splitlines()[1:] if x.strip()]
assert all(len(r) == 3 and all(r) for r in rows), "lang.tsv có dòng thiếu cột"
sp = lambda s: re.sub(r"\s+", " ", s).strip()
for i, c in ((1, "en"), (2, "th")):
    ex, pat = {}, []
    for r in rows:
        if "¤" not in r[0]:
            ex[sp(r[0])] = r[i]
        elif re.sub(r"[¤\s\W]", "", r[0]):
            assert r[0].count("¤") == r[i].count("¤"), r
            pat.append([sp(r[0]), r[i]])
    pat.sort(key=lambda p: -len(p[0].replace("¤", "")))
    f = OUT / f"{c}.js"
    f.write_text(f"window.LANG_PACK = Object.assign(window.LANG_PACK || {{}}, {{ {c}: " + json.dumps([ex, pat], ensure_ascii=False, separators=(",", ":")) + " });\n", encoding="utf-8")
    print(c, len(ex), "câu,", len(pat), "mẫu,", f.stat().st_size, "byte")
