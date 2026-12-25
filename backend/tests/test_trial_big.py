"""Bộ dữ liệu lớn (D-177): sổ khớp, xóa sạch, không đụng dữ liệu thật."""

from test_core import _user, client  # noqa: F401
from test_partner import _calm  # noqa: F401
from test_trial import _count

from app.core import database as db
from app.jobs import trial_big, trial_data
from app.services import supwallet


def test_big(client):  # noqa: F811
    _user(client, "t_real_big")
    n0 = _count()
    trial_data.create()
    assert trial_big.create(users=12)["orders"] > 300
    assert not trial_big.create()["created"]
    assert not db.q("SELECT id FROM users u WHERE balance<>(SELECT COALESCE(SUM(amount),0) FROM wallet_tx WHERE user_id=u.id) AND username LIKE 'thu_%'")
    for sid, t in supwallet.totals().items():
        s = db.one("SELECT balance, kind FROM suppliers WHERE id=?", (sid,))
        if s and s["kind"] == "trial":
            assert t["nap"] + t["back"] - t["dung"] - t["khac"] == s["balance"] and t["n"] >= 1 and t["open"] == 0
    trial_data.remove()
    assert _count() == n0, "xóa dữ liệu thử phải sạch cả bộ lớn"


def test_no_auto_trial():
    """Mở web không bao giờ tự nạp dữ liệu thử, kể cả trên máy cá nhân (D-254, thay D-190)."""
    import inspect

    from app import main

    src = inspect.getsource(main)
    assert "trial" not in src.replace("trial_user", "") and "DEV_RELOAD" not in src
