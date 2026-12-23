"""Hau xu ly CSS: chieu cao control cung (px) -> token thang bac; easing bounce -> --ease-apple."""

import re

p = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "static" / "css" / "app.css")
css = open(p, encoding="utf-8").read()
SEL = re.compile(r"(^|[\s>,.#])(btn|button|input|select|inp|ctrl|control|tb-ic|icon-btn|c-dd-btn|drp-btn)\b")
SKIP = re.compile(r"checkbox|radio|textarea|thumb|\bfeat\b|range|social")
TOK = {18: "xs", 26: "sm", 28: "sm", 30: "sm", 32: "ctrl", 34: "ctrl", 36: "lg", 40: "xl", 42: "xl", 44: "xl"}
VAR = {
    "xs": "var(--h-ctrl-xs)",
    "sm": "var(--h-ctrl-sm)",
    "ctrl": "var(--h-ctrl)",
    "lg": "var(--h-ctrl-lg)",
    "xl": "var(--h-ctrl-xl)",
}
H = re.compile(r"(?<![-\w])(height|min-height)(\s*:\s*)(\d+)px")


def fix_block(m):
    sel, body = m.group(1), m.group(2)
    if sel.lstrip().startswith("@") or not SEL.search(sel) or SKIP.search(sel):
        return m.group(0)
    hs = {int(x.group(3)) for x in H.finditer(body)}

    def rh(x):
        n = int(x.group(3))
        k = TOK.get(n)
        return x.group(1) + x.group(2) + VAR[k] if k else x.group(0)

    nb = H.sub(rh, body)
    for n in hs:
        k = TOK.get(n)
        if k:
            nb = re.sub(r"(?<![-\w])(width|min-width)(\s*:\s*)%dpx" % n, lambda x: x.group(1) + x.group(2) + VAR[k], nb)
    return sel + "{" + nb + "}"


css = re.sub(r"([^{}]*?)\{([^{}]*)\}", fix_block, css)
css = css.replace("--ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);", "--ease-spring: var(--ease-apple);")
css = css.replace("var(--ease-spring)", "cubic-bezier(.22, 1, .36, 1)").replace(
    "  --ease-spring: var(--ease-apple);\n", ""
)
open(p, "w", encoding="utf-8").write(css)
