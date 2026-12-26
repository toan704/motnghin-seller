"""Nghe thư tới theo thời gian thực: mỗi Gmail đang dùng giữ một kết nối IMAP ở chế độ chờ (IDLE).

Có thư mới Gmail tự báo, web đọc ngay thay vì đợi tới lượt quét mỗi phút. Mất mạng thì tự nối lại, càng hỏng nhiều lần càng thưa.
Luồng chạy nền, tắt web là tắt theo. Vòng quét định kỳ vẫn chạy nên đường nghe hỏng cũng không mất thư.
"""

import contextlib
import threading
import time
from typing import Any, Callable, Dict, List

RENEW, QUIET = 540, 720  # 9 phút hỏi lại một lần trên chính kết nối đó; quá 12 phút không thấy gì là coi như đứt
_on: Dict[int, "Ear"] = {}


class Ear(threading.Thread):
    def __init__(self, row: Dict[str, Any], ring: Callable[[Dict[str, Any]], None]) -> None:
        super().__init__(name=f"mail-{row['id']}", daemon=True)
        self.row, self.ring, self.end, self.m = row, ring, threading.Event(), None
        self.since = 0.0  # lúc bắt đầu chờ, 0 là không ở lệnh chờ
        self.lock = threading.Lock()

    def stop(self) -> None:
        self.end.set()
        if self.m:
            with contextlib.suppress(Exception):
                self.m.sock.close()

    def done(self) -> None:
        """Kết thúc lệnh chờ, mỗi lệnh đúng một lần."""
        with self.lock:
            if self.since and self.m:
                self.since = 0.0
                self.m.send(b"DONE\r\n")

    def run(self) -> None:
        from app.services.marketing import mailbox

        bad = 0
        while not self.end.is_set():
            at = time.time()
            try:
                self.m = mailbox._imap(self.row)
                self.m.select("INBOX", readonly=True)
                self.ring(self.row)  # thư tới lúc chưa nghe
                while not self.end.is_set():
                    if self.wait():
                        self.ring(self.row)
            except Exception:
                bad = 0 if time.time() - at > 120 else bad + 1
            finally:
                if self.m:
                    with contextlib.suppress(Exception):
                        self.m.shutdown()
                self.m = None
            self.end.wait(min(1800, 15 * 2 ** min(bad, 7)))

    def wait(self) -> bool:
        """Một lượt chờ. True khi Gmail báo có thư mới."""
        m = self.m
        tag, new = m._new_tag(), False
        m.sock.settimeout(QUIET)
        m.send(tag + b" IDLE\r\n")
        try:
            while True:
                ln = m.readline()
                if not ln:
                    raise OSError("đứt")
                if ln.startswith(b"+"):
                    self.since = time.time()
                    if new:
                        self.done()
                    continue
                if ln.startswith(tag):
                    if b" OK" not in ln[: len(tag) + 4]:
                        raise OSError("không hỗ trợ")
                    return new
                new = new or b" EXISTS" in ln
                if new or self.end.is_set():
                    self.done()
        finally:
            self.since = 0.0


def keep(rows: List[Dict[str, Any]], ring: Callable[[Dict[str, Any]], None]) -> int:
    """Mở đường nghe cho Gmail mới, đóng của Gmail đã tạm dừng, đã xóa hoặc vừa đổi mật khẩu."""
    want = {r["id"]: r for r in rows}
    for i, e in list(_on.items()):
        r = want.get(i)
        if not r or not e.is_alive() or r["credentials_encrypted"] != e.row["credentials_encrypted"]:
            e.stop()
            del _on[i]
    for e in _on.values():  # chờ lâu thì hỏi lại, không phải đăng nhập lại
        if e.since and time.time() - e.since > RENEW:
            with contextlib.suppress(Exception):
                e.done()
    for i, r in want.items():
        if i not in _on:
            _on[i] = Ear(r, ring)
            _on[i].start()
    return len(_on)
