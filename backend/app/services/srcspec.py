"""Nguồn chuyên món gì, đã thử ra sao (D-224). Gõ tên dạng "Kho A_capcut,canva" thì phần sau dấu gạch dưới thành danh sách chuyên.
Kết quả thử lấy theo thứ tự: người ghi tay ở nguồn, rồi tới lần thử mới nhất cùng tên nguồn trong Quỹ thử nguồn."""

import json
import re
from typing import Any, Dict, List, Tuple

from app.core import database as db
from app.core.text import normalize

RESULTS = ("wait", "good", "weak", "scam")
MAX = 12
KNOWN = [(key_, names) for key_, names in (("capcut", ("capcut",)), ("canva", ("canva",)), ("chatgpt", ("chatgpt", "gpt")), ("claude", ("claude",)), ("gemini", ("gemini",)), ("netflix", ("netflix",)), ("spotify", ("spotify",)), ("youtube", ("youtube",)), ("adobe", ("adobe",)), ("figma", ("figma",)), ("microsoft365", ("microsoft365", "office365")), ("notion", ("notion",)), ("grammarly", ("grammarly",)), ("duolingo", ("duolingo",)), ("quizlet", ("quizlet",)), ("perplexity", ("perplexity",)), ("midjourney", ("midjourney",)), ("cursor", ("cursor",)), ("zoom", ("zoom",)))]


def key(s: Any) -> str:
    return normalize(str(s or "")).lower()[:24]


def split(name: str) -> Tuple[str, List[str]]:
    """Kho A_capcut,canva -> (Kho A, [capcut, canva]). Tên có gạch dưới mà phía sau trống thì chỉ bỏ dấu gạch."""
    a, sep, b = str(name or "").partition("_")
    if not sep or not a.strip():
        return str(name or "").strip(), []
    return a.strip(), list(dict.fromkeys(k for k in (key(x) for x in re.split(r"[,;/+]", b)) if k))


def clean(v: Any) -> List[Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for x in v if isinstance(v, list) else []:
        x = {"p": x} if isinstance(x, str) else x if isinstance(x, dict) else {}
        k = key(x.get("p"))
        if k and k not in out and len(out) < MAX:
            out[k] = {"p": k, "r": x.get("r") if x.get("r") in RESULTS else "", "note": str(x.get("note") or "").strip()[:160]}
    return list(out.values())


def merge(tags: Any, names: List[str]) -> List[Dict[str, Any]]:
    return clean(clean(tags) + [{"p": k} for k in names])


def tests() -> Dict[str, List[Dict[str, Any]]]:
    """Các lần mua thử, mới nhất trước, gom theo tên nguồn."""
    if not db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fund_moves'"):
        return {}
    out: Dict[str, List[Dict[str, Any]]] = {}
    for r in db.q("SELECT src, item, result, note, at FROM fund_moves WHERE kind='test' ORDER BY at DESC, id DESC"):
        out.setdefault(key(split(r["src"])[0]), []).append(r)
    return out


def view(name: str, raw: Any, T: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    try:
        tags = clean(json.loads(raw or "[]"))
    except ValueError:
        tags = []
    L = T.get(key(name), [])
    for r in L:  # mua thử thấy ngon thì tự thành món chuyên, khỏi điền tay
        k = kind(r["item"]) if r["result"] == "good" else ""
        if k and len(tags) < MAX and not any(x["p"] == k or kind(x["p"]) == k for x in tags):
            tags.append({"p": k, "r": "", "note": ""})
    for x in tags:
        t = next((r for r in L if x["p"] in key_full(r["item"])), None)
        x["at"] = int(t["at"]) if t else 0
        if t and not x["r"]:
            x["r"], x["auto"] = t["result"], 1
        if t and not x["note"]:
            x["note"] = t["note"]
    return tags


def kind(s: Any) -> str:
    t = key_full(s)
    return next((k for k, ns in KNOWN if any(n in t for n in ns)), "")


def key_full(s: Any) -> str:
    return normalize(str(s or "")).lower()
