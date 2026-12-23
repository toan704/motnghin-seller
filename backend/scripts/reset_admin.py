import sys

import _bootstrap  # noqa: F401

from app.core import config, security
from app.core import database as db


def main() -> None:
    password = sys.argv[1] if len(sys.argv) > 1 else config.ADMIN_PASS
    username = (sys.argv[2] if len(sys.argv) > 2 else config.ADMIN_USER).strip().lower()
    db.init()
    row = db.one("SELECT id, username FROM users WHERE username=?", (username,)) or db.one(
        "SELECT id, username FROM users WHERE role='admin' ORDER BY id LIMIT 1"
    )
    if row:
        db.ex(
            "UPDATE users SET pass_hash=?, role='admin', blocked=0 WHERE id=?",
            (security.hash_password(password), row["id"]),
        )
        username = row["username"]
    else:
        db.ex(
            "INSERT INTO users(username, pass_hash, role, created_at) VALUES(?,?,?,?)",
            (username, security.hash_password(password), "admin", db.now()),
        )
    print(f"Đã đặt: tài khoản {username}, mật khẩu {password}")


if __name__ == "__main__":
    main()
