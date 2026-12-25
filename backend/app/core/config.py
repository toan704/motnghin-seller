import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


def _load_env_file() -> None:
    f = ROOT_DIR / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env_file()
WEB_HOST = os.environ.get("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.environ.get("WEB_PORT", "8090"))
DATA_DIR = Path(os.environ.get("DATA_DIR", str(ROOT_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "motnghin.db"
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR = ROOT_DIR / "frontend" / "static"
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "admin123")
ADMIN_MORE = os.environ.get("ADMIN_MORE", "cauadmin,diemadmin")  # quản trị thêm, tạo một lần với mật khẩu ADMIN_PASS rồi mỗi người tự đổi
DEMO_MODE = os.environ.get("DEMO_MODE", "0") == "1"
TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"
PUBLIC_URL = os.environ.get("PUBLIC_URL", f"http://localhost:{WEB_PORT}").rstrip("/")
SESSION_DAYS = int(os.environ.get("SESSION_DAYS", "30"))
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"
