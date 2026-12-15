import os

REQUIRED = ["DATABASE_URL", "STRIPE_SECRET_KEY"]


def require() -> dict:
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"Missing required settings: {', '.join(missing)}")
    return {k: os.environ[k] for k in REQUIRED}
