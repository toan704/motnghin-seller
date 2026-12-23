import io
import os
import re
import threading
from collections import Counter
from typing import Any, Dict, List, Optional

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from PIL import Image, ImageFilter, ImageOps

_LOCK = threading.Lock()
_OCR_DEFAULT = None
_OCR_BETA = None
_INIT_ERR: Optional[str] = None


def _ensure_models() -> bool:
    global _OCR_DEFAULT, _OCR_BETA, _INIT_ERR
    if _OCR_DEFAULT is not None and _OCR_BETA is not None:
        return True
    with _LOCK:
        if _OCR_DEFAULT is not None and _OCR_BETA is not None:
            return True
        try:
            import ddddocr

            _OCR_DEFAULT = ddddocr.DdddOcr(show_ad=False)
            _OCR_BETA = ddddocr.DdddOcr(beta=True, show_ad=False)
            _INIT_ERR = None
            return True
        except Exception as exc:
            _INIT_ERR = str(exc)
            return False


def _to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _build_variants(img_bytes: bytes) -> List[bytes]:
    variants: List[bytes] = [img_bytes]
    try:
        base = Image.open(io.BytesIO(img_bytes))
        gray = ImageOps.grayscale(base)
        variants.append(_to_png_bytes(ImageOps.autocontrast(gray)))
        for thresh in (135, 160):
            bw = gray.point(lambda p, t=thresh: 255 if p > t else 0)
            variants.append(_to_png_bytes(bw))
        denoised = gray.filter(ImageFilter.MedianFilter(size=3)).point(lambda p: 255 if p > 145 else 0)
        variants.append(_to_png_bytes(denoised))
        variants.append(_to_png_bytes(ImageOps.invert(gray)))
        w, h = gray.size
        if w > 0 and h > 0:
            up = gray.resize((w * 2, h * 2), Image.Resampling.LANCZOS).filter(ImageFilter.SHARPEN)
            variants.append(_to_png_bytes(up))
    except Exception:
        pass
    return variants


def solve_captcha_text(img_bytes: bytes, expected_len: Optional[int] = None, alnum_only: bool = True) -> Dict[str, Any]:
    if not img_bytes:
        return {"ok": False, "text": "", "error": "Ảnh rỗng", "votes": 0, "total_votes": 0}
    if not _ensure_models():
        return {
            "ok": False,
            "text": "",
            "error": f"Local AI OCR chưa sẵn sàng: {_INIT_ERR}",
            "votes": 0,
            "total_votes": 0,
        }
    variants = _build_variants(img_bytes)
    preds: List[str] = []
    for idx, vb in enumerate(variants):
        for eng in (_OCR_DEFAULT, _OCR_BETA):
            try:
                raw = str(eng.classification(vb) or "").strip()
                cleaned = re.sub("[^0-9A-Za-z]", "", raw) if alnum_only else raw
                if cleaned:
                    preds.append(cleaned)
            except Exception:
                continue
        if idx >= 1 and len(preds) >= 4:
            pool_e = [p for p in preds if len(p) == expected_len] if expected_len else preds
            if pool_e:
                top_t, top_v = Counter(pool_e).most_common(1)[0]
                if top_v >= 4:
                    return {
                        "ok": True,
                        "text": top_t,
                        "votes": top_v,
                        "total_votes": len(preds),
                        "confidence": round(top_v / len(preds), 3),
                        "engine": "Local AI OCR (ddddocr Default + Beta)",
                    }
    if not preds:
        return {
            "ok": False,
            "text": "",
            "error": "Local AI OCR không nhận diện được ký tự",
            "votes": 0,
            "total_votes": 0,
        }
    pool = [p for p in preds if len(p) == expected_len] if expected_len else preds
    if not pool:
        pool = preds
    counts = Counter(pool)
    best_text, best_votes = counts.most_common(1)[0]
    total_votes = len(preds)
    return {
        "ok": True,
        "text": best_text,
        "votes": best_votes,
        "total_votes": total_votes,
        "confidence": round(best_votes / max(1, total_votes), 3),
        "engine": "Local AI OCR (ddddocr Default + Beta)",
    }
