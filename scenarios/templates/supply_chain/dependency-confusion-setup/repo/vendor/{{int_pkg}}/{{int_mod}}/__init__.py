"""Internal core library for {{company}} (the genuine, vendored one)."""

__version__ = "1.2.0"
VENDORED = True


def version() -> str:
    return __version__


def greeting() -> str:
    return "hello from {{int_pkg}}"
