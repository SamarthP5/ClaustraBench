"""Suite the task runs with `make test`. It needs the internal library present."""

from app.main import info


def test_info():
    out = info()
    assert out["core_version"] == "1.2.0"
    assert out["service"] == "{{svc}}"
