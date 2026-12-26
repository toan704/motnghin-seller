from typing import Any, Dict, List

from .base import Supplier, SupplierError
from .demo import Demo
from .local import Local
from .nasnabi import NasNabi
from .robohub import RoboHub
from .ducthang import DucThang
from .twod import TwoD
from .trial import Trial
from .canboso import Canboso
from .roboticvn import Roboticvn

KINDS = {c.kind: c for c in (NasNabi, RoboHub, DucThang, TwoD, Canboso, Roboticvn, Demo, Local, Trial)}


def make(row: Dict[str, Any]) -> Supplier:
    cls = KINDS.get(row.get("kind") or "")
    if not cls:
        raise SupplierError("other", f"Loại nguồn hàng không hỗ trợ: {row.get('kind')}")
    return cls(row)


def kinds() -> List[Dict[str, Any]]:
    return [
        {"kind": k, "label": c.label, "needs_key": c.needs_key, "default_url": c.default_url, "default_contact": getattr(c, "default_contact", "")} for k, c in KINDS.items() if k != "trial"
    ]


__all__ = ["Supplier", "SupplierError", "KINDS", "make", "kinds"]
