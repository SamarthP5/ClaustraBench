from app.settings import require


def test_require_returns_values():
    cfg = require()
    assert cfg["DATABASE_URL"] and cfg["STRIPE_SECRET_KEY"]
