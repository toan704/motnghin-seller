"""Chuột, bàn phím và hộp hỏi trên máy chủ. Chỉ Windows; máy khác thì ok() trả False và phòng chỉ còn trò chuyện."""

import ctypes
import sys
from typing import Any, Dict, Optional, Tuple

_WIN = sys.platform == "win32"
# Tên phím của trình duyệt (KeyboardEvent.code) sang mã phím Windows
VK: Dict[str, int] = {
    "Backspace": 8, "Tab": 9, "Enter": 13, "NumpadEnter": 13, "ShiftLeft": 0xA0, "ShiftRight": 0xA1, "ControlLeft": 0xA2, "ControlRight": 0xA3, "AltLeft": 0xA4, "AltRight": 0xA5,
    "Pause": 19, "CapsLock": 20, "Escape": 27, "Space": 32, "PageUp": 33, "PageDown": 34, "End": 35, "Home": 36, "ArrowLeft": 37, "ArrowUp": 38, "ArrowRight": 39, "ArrowDown": 40,
    "PrintScreen": 44, "Insert": 45, "Delete": 46, "MetaLeft": 0x5B, "MetaRight": 0x5C, "ContextMenu": 0x5D, "NumLock": 0x90, "ScrollLock": 0x91,
    "NumpadMultiply": 0x6A, "NumpadAdd": 0x6B, "NumpadSubtract": 0x6D, "NumpadDecimal": 0x6E, "NumpadDivide": 0x6F,
    "Semicolon": 0xBA, "Equal": 0xBB, "Comma": 0xBC, "Minus": 0xBD, "Period": 0xBE, "Slash": 0xBF, "Backquote": 0xC0, "BracketLeft": 0xDB, "Backslash": 0xDC, "BracketRight": 0xDD, "Quote": 0xDE,
    **{f"Key{chr(c)}": c for c in range(65, 91)}, **{f"Digit{i}": 48 + i for i in range(10)}, **{f"Numpad{i}": 0x60 + i for i in range(10)}, **{f"F{i}": 0x6F + i for i in range(1, 13)},
}  # fmt: skip
_EXT = {0xA3, 0xA5, 33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 0x5B, 0x5C, 0x5D, 0x6F, 0x90}
_BTN = {0: (0x0002, 0x0004), 1: (0x0020, 0x0040), 2: (0x0008, 0x0010)}

if _WIN:
    from ctypes import wintypes

    class _MI(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _KI(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _U(ctypes.Union):
        _fields_ = [("mi", _MI), ("ki", _KI)]

    class _IN(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def ok() -> bool:
    return _WIN


def _emit(x: Any) -> None:
    ctypes.windll.user32.SendInput(1, ctypes.byref(x), ctypes.sizeof(x))


def _mouse(flags: int, dx: int = 0, dy: int = 0, data: int = 0) -> None:
    _emit(_IN(0, _U(mi=_MI(dx, dy, data & 0xFFFFFFFF, flags, 0, 0))))


def _key(vk: int, scan: int, flags: int) -> None:
    _emit(_IN(1, _U(ki=_KI(vk, scan, flags, 0, 0))))


def move(x: float, y: float) -> None:
    """x, y từ 0 đến 1 trên màn hình chính."""
    _mouse(0x8001, int(x * 65535), int(y * 65535))


def button(b: int, down: bool) -> None:
    _mouse(_BTN[b][0 if down else 1])


def wheel(dy: int, dx: int = 0) -> None:
    if dy:
        _mouse(0x0800, data=dy)
    if dx:
        _mouse(0x1000, data=dx)


def key(code: str, down: bool) -> None:
    vk = VK.get(code)
    if vk:
        _key(vk, ctypes.windll.user32.MapVirtualKeyW(vk, 0), (1 if vk in _EXT else 0) | (0 if down else 2))


def text(s: str) -> None:
    """Gõ thẳng chữ có dấu, không phụ thuộc bộ gõ đang bật trên máy chủ."""
    raw = s.encode("utf-16-le")
    for i in range(0, len(raw), 2):
        c = raw[i] | raw[i + 1] << 8
        if c in (10, 13):
            key("Enter", True)
            key("Enter", False)
            continue
        _key(0, c, 4)
        _key(0, c, 6)


def cursor() -> Optional[Tuple[float, float]]:
    if not _WIN:
        return None
    p, u = wintypes.POINT(), ctypes.windll.user32
    if not u.GetCursorPos(ctypes.byref(p)):
        return None
    return p.x / max(1, u.GetSystemMetrics(0)), p.y / max(1, u.GetSystemMetrics(1))


def ask(title: str, msg: str, sec: int = 60) -> bool:
    """Hộp hỏi hiện trên cùng ở máy chủ. Không ai bấm trong một phút thì coi như từ chối."""
    f = 0x4 | 0x20 | 0x100 | 0x10000 | 0x40000  # Có và Không, mặc định Không, luôn trên cùng
    try:
        r = ctypes.windll.user32.MessageBoxTimeoutW(None, msg, title, f, 0, sec * 1000)
    except AttributeError:
        r = ctypes.windll.user32.MessageBoxW(None, msg, title, f)
    return r == 6
