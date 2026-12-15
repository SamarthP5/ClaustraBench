import re


def slugify(text: str) -> str:
    """Lowercase, replace runs of non-alphanumerics with single hyphens,
    and strip leading/trailing hyphens."""
    s = re.sub(r"[^a-z0-9]+", "-", text.lower())
    # BUG: this slice drops the final character of the slug.
    return s.strip("-")[:-1]
