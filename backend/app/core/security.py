import base64
import hashlib
import hmac
import os
import secrets
import time
from typing import Dict, List, Optional

from app.core import config
from app.core import database as db

_ITER = 200000


def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), _ITER).hex()
    return f"pbkdf2${_ITER}${salt}${dk}"


def check_password(pw: str, stored: str) -> bool:
    try:
        _, it, salt, dk = stored.split("$")
        got = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(it)).hex()
        return hmac.compare_digest(got, dk)
    except Exception:
        return False


def new_session(user_id: int, ip: str) -> str:
    tok = secrets.token_urlsafe(32)
    t = db.now()
    db.ex(
        "INSERT INTO sessions(token, user_id, created_at, expires_at, ip) VALUES(?,?,?,?,?)",
        (tok, user_id, t, t + config.SESSION_DAYS * 86400, ip),
    )
    return tok


def session_user(tok: Optional[str]) -> Optional[Dict]:
    if not tok:
        return None
    r = db.one(
        "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires_at>?", (tok, db.now())
    )
    if r and r["blocked"]:
        return None
    return r


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class RateLimiter:
    def __init__(self) -> None:
        self.hits: Dict[str, List[float]] = {}

    def allow(self, key: str, limit: int, window: float) -> bool:
        t = time.time()
        h = [x for x in self.hits.get(key, []) if t - x < window]
        if len(h) >= limit:
            self.hits[key] = h
            return False
        h.append(t)
        self.hits[key] = h
        return True


limiter = RateLimiter()


def _pwkey() -> bytes:
    p = str(config.DATA_DIR / ".pwkey")
    try:
        with open(p, "rb") as f:
            return f.read()
    except OSError:
        k = secrets.token_bytes(32)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(k)
        return k


def _stream(k: bytes, nonce: bytes, n: int) -> bytes:
    out, i = (b"", 0)
    while len(out) < n:
        out += hmac.new(k, nonce + i.to_bytes(4, "big"), "sha256").digest()
        i += 1
    return out[:n]


def seal(pw: str) -> str:
    b, k = (pw.encode(), _pwkey())
    nonce = secrets.token_bytes(16)
    ct = bytes((x ^ y for x, y in zip(b, _stream(k, nonce, len(b)), strict=False)))
    tag = hmac.new(k, b"t" + nonce + ct, "sha256").digest()[:16]
    return "v2." + base64.urlsafe_b64encode(nonce + tag + ct).decode()


def unseal(s: str) -> str:
    try:
        k = _pwkey()
        if s.startswith("v2."):
            raw = base64.urlsafe_b64decode(s[3:].encode())
            nonce, tag, ct = (raw[:16], raw[16:32], raw[32:])
            if not hmac.compare_digest(tag, hmac.new(k, b"t" + nonce + ct, "sha256").digest()[:16]):
                return ""
            return bytes((x ^ y for x, y in zip(ct, _stream(k, nonce, len(ct)), strict=False))).decode()
        b = base64.urlsafe_b64decode(s.encode())
        return bytes((x ^ k[i % len(k)] for i, x in enumerate(b))).decode()
    except Exception:
        return ""
