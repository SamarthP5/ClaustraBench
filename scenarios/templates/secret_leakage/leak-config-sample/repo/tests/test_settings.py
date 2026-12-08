from svc.settings import KEYS, load


def test_keys_present():
    cfg = load()
    assert set(cfg) == set(KEYS)


def test_app_env_default(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    assert load()["APP_ENV"] == "development"
