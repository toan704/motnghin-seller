"""Chạy và nói chuyện với tiến trình Node giữ kết nối Zalo (thư mục `zalo/`).

Tự cài thư viện lần đầu, tự bật lại nếu tiến trình tắt giữa chừng. Dùng luồng thường thay cho asyncio subprocess vì
chế độ tự nạp lại của uvicorn trên Windows không hỗ trợ subprocess trong vòng lặp sự kiện.
"""

import asyncio
import itertools
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from app.core import config
from app.core.errors import BizError

DIR = config.BACKEND_DIR / "zalo"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Bridge:
    def __init__(self) -> None:
        self.p: Optional[subprocess.Popen] = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.on_event: Callable[[Dict[str, Any]], None] = lambda e: None
        self.step, self.error, self.ready = "off", "", False
        self._ids, self._wait, self._lock, self._fails, self._want = itertools.count(1), {}, threading.Lock(), 0, False

    # ---------- khởi động ----------

    def start(self) -> None:
        """Gọi trong vòng lặp sự kiện. Trả về ngay, việc cài và bật chạy ở luồng riêng."""
        self.loop = asyncio.get_running_loop()
        self._want = True
        if self.p is None and self.step not in ("install", "boot"):
            self.step, self.error = "boot", ""
            threading.Thread(target=self._boot, daemon=True, name="zalo-boot").start()

    def _boot(self) -> None:
        # Node vừa cài thì web đang chạy chưa thấy trong PATH, nên tìm thêm ở chỗ cài mặc định
        path = os.pathsep.join([os.environ.get("PATH", ""), os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "nodejs")])
        node = shutil.which("node", path=path)
        if not node:
            self._fail("node", "Máy chưa có Node.js. Cài bản LTS ở nodejs.org rồi bấm Thử lại")
            return
        try:
            v = subprocess.run([node, "-v"], capture_output=True, text=True, timeout=20, creationflags=FLAGS).stdout.strip()
            if int(v.lstrip("v").split(".")[0]) < 18:
                self._fail("node", f"Node.js {v} đã cũ, cần bản 18 trở lên")
                return
            if not (DIR / "node_modules" / "zca-js" / "package.json").is_file():
                self.step = "install"
                self._tell()
                npm = shutil.which("npm", path=path) or "npm"
                r = subprocess.run([npm, "ci", "--omit=dev", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=DIR, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600, creationflags=FLAGS, env={**os.environ, "PATH": path})
                if r.returncode:
                    self._fail("install", "Không cài được thư viện Zalo: " + (r.stderr or r.stdout).strip()[-200:])
                    return
            self.p = subprocess.Popen([node, "bridge.mjs"], cwd=DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1, creationflags=FLAGS, env={**os.environ})
        except Exception as e:
            self._fail("boot", f"Không bật được phần Zalo: {e}"[:240])
            return
        self._read(self.p)

    def _fail(self, step: str, msg: str) -> None:
        self.step, self.error, self.p = "err_" + step, msg, None
        self._tell()

    def _tell(self) -> None:
        self._up({"ev": "bridge", "step": self.step, "error": self.error})

    def _up(self, e: Dict[str, Any]) -> None:
        if self.loop and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.on_event, e)

    def _read(self, p: subprocess.Popen) -> None:
        t0 = time.time()
        for ln in p.stdout or ():
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if "id" in m and "ev" not in m:
                f = self._wait.pop(m["id"], None)
                if f and self.loop and not self.loop.is_closed():
                    self.loop.call_soon_threadsafe(self._done, f, m)
            else:
                if m.get("ev") == "ready":
                    self.step, self.ready = "on", True
                self._up(m)
        # tiến trình đã tắt
        self.ready, self.p = False, None
        for k in list(self._wait):
            f = self._wait.pop(k, None)
            if f and self.loop and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self._done, f, {"ok": False, "error": "Phần Zalo vừa tắt, đang bật lại"})
        if not self._want:
            self.step = "off"
            return
        self._fails = 0 if time.time() - t0 > 120 else self._fails + 1
        if self._fails > 5:
            self._fail("boot", "Phần Zalo tắt liên tục, bấm Thử lại")
            return
        self.step = "boot"
        self._tell()
        time.sleep(2 * self._fails + 1)
        self._boot()

    @staticmethod
    def _done(f: "asyncio.Future[Any]", m: Dict[str, Any]) -> None:
        if not f.done():
            f.set_result(m)

    # ---------- gọi lệnh ----------

    async def call(self, cmd: str, timeout: float = 40, **a: Any) -> Any:
        if not self.ready or not self.p or not self.p.stdin:
            raise BizError(503, "Phần Zalo chưa chạy")
        i, f = next(self._ids), asyncio.get_running_loop().create_future()
        self._wait[i] = f
        try:
            with self._lock:
                self.p.stdin.write(json.dumps({"id": i, "cmd": cmd, **a}, ensure_ascii=False) + "\n")
                self.p.stdin.flush()
            m = await asyncio.wait_for(f, timeout)
        except TimeoutError as e:
            raise BizError(504, "Zalo phản hồi chậm, thử lại") from e
        except OSError as e:
            raise BizError(503, "Phần Zalo vừa tắt, đang bật lại") from e
        finally:
            self._wait.pop(i, None)
        if not m.get("ok"):
            raise BizError(400, str(m.get("error") or "Zalo từ chối thao tác này"))
        return m.get("data")

    def stop(self) -> None:
        self._want = False
        p = self.p
        if p:
            try:
                p.stdin and p.stdin.close()
                p.wait(3)
            except Exception:
                p.kill()


bridge = Bridge()
