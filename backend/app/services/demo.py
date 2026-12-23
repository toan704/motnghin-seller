from app.core import database as db


def seed_demo_catalog() -> None:
    if db.one("SELECT 1 FROM suppliers"):
        return
    t = db.now()
    db.ex(
        "INSERT INTO suppliers(name, kind, priority, poll_sec, warn_balance, created_at) VALUES(?,?,?,?,?,?)",
        ("Nguồn A", "demo", 1, 20, 2000000, t),
    )
    db.ex(
        "INSERT INTO suppliers(name, kind, priority, poll_sec, warn_balance, created_at) VALUES(?,?,?,?,?,?)",
        ("Nguồn B", "demo", 2, 30, 1000000, t),
    )
    db.ex(
        "INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, created_at) VALUES(?,?,?,?,?,?,?,?)",
        ("Nas Nabi", "nasnabi", "https://nasnabisupermarket.com/nasnabi-bot", 0, 3, 30, 2000000, t),
    )
