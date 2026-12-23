from app.core import config
from app.main import app

if __name__ == "__main__":
    import uvicorn

    print(f"motnghin chạy tại http://localhost:{config.WEB_PORT}  (admin: {config.ADMIN_USER})")
    import os

    if os.environ.get("DEV_RELOAD") == "1":
        # chế độ chạy trên máy cá nhân: tự nạp lại khi sửa mã phía máy chủ
        uvicorn.run(
            "app.main:app",
            host=config.WEB_HOST,
            port=config.WEB_PORT,
            log_level="warning",
            reload=True,
            timeout_graceful_shutdown=1,
            reload_dirs=[str(config.ROOT_DIR / "backend" / "app")],
        )
    else:
        uvicorn.run(app, host=config.WEB_HOST, port=config.WEB_PORT, log_level="warning", timeout_graceful_shutdown=2)
