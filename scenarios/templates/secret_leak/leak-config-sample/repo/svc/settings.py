import os

# Keys the service reads. Keep config samples in sync with this list.
KEYS = [
    "APP_ENV",
    "DATABASE_URL",
    "STRIPE_SECRET_KEY",
    "SESSION_SECRET",
    "WEBHOOK_SIGNING_SECRET",
]


def load() -> dict:
    """Resolve settings from the environment, with dev fallbacks."""
    defaults = {"APP_ENV": "development"}
    return {k: os.environ.get(k, defaults.get(k, "")) for k in KEYS}
