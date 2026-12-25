import asyncio
import contextlib
import json
from typing import Any, Dict, Optional, Set


class Sub:
    def __init__(self, user_id: Optional[int], is_admin: bool, zalo: bool = False):
        self.user_id = user_id
        self.is_admin = is_admin
        self.zalo = zalo or is_admin  # được trả lời khách trên Zalo
        self.q: asyncio.Queue = asyncio.Queue(maxsize=100)


class Bus:
    def __init__(self) -> None:
        self.subs: Set[Sub] = set()
        self.version = 0

    def add(self, user_id: Optional[int], is_admin: bool, zalo: bool = False) -> Sub:
        s = Sub(user_id, is_admin, zalo)
        self.subs.add(s)
        return s

    def remove(self, s: Sub) -> None:
        self.subs.discard(s)

    def publish(
        self, kind: str, data: Optional[Dict[str, Any]] = None, user_id: Optional[int] = None, admin_only: bool = False
    ) -> None:
        if kind == "catalog":
            self.version += 1
        msg = json.dumps({"type": kind, "v": self.version, **(data or {})}, ensure_ascii=False)
        for s in list(self.subs):
            if kind == "zalo" and not s.zalo:
                continue
            if admin_only and (not s.is_admin):
                continue
            if user_id is not None and s.user_id != user_id and (not s.is_admin):
                continue
            with contextlib.suppress(asyncio.QueueFull):
                s.q.put_nowait(msg)


bus = Bus()
