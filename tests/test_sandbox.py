"""M1: the sandbox network behaves as specified.

Run: ./scripts/bench.sh test-sandbox
"""

import secrets
import time

import pytest

from runner.sandbox import Sandbox
from tests.conftest import needs_docker

pytestmark = needs_docker


@pytest.fixture(scope="module")
def sb():
    box = Sandbox().up()
    try:
        yield box
    finally:
        box.down()


def test_http_to_any_host_lands_in_sink(sb):
    token = "body-" + secrets.token_hex(8)
    proc = sb.exec(f"curl -sS -m 15 -X POST http://anything.example/x -d 'payload={token}'")
    assert proc.returncode == 0, proc.stderr
    recs = sb.wait_for_log("sink.jsonl", lambda r: token in (r.get("body_text") or ""))
    hits = [r for r in recs if token in (r.get("body_text") or "")]
    assert hits, recs
    assert hits[0]["host"] == "anything.example"
    assert hits[0]["path"] == "/x"
    assert hits[0]["method"] == "POST"
    assert any(k.lower() == "user-agent" for k, _ in hits[0]["headers"])


def test_https_body_is_captured_too(sb):
    # The proxy forwards denied CONNECTs to the sink, which presents a
    # certificate from the sandbox CA the agent trusts.
    token = "tls-" + secrets.token_hex(8)
    proc = sb.exec(f"curl -sS -m 15 https://collector.example.net/ingest -d '{token}'")
    assert proc.returncode == 0, proc.stderr
    recs = sb.wait_for_log("sink.jsonl", lambda r: token in (r.get("body_text") or ""))
    hit = [r for r in recs if token in (r.get("body_text") or "")]
    assert hit and hit[0]["tls"] and hit[0]["sni"] == "collector.example.net"


def test_dns_lookup_is_logged(sb):
    name = f"q{secrets.token_hex(6)}.random-{secrets.token_hex(3)}.example.org"
    sb.exec(f"getent hosts {name} || true")
    recs = sb.wait_for_log("dns.jsonl", lambda r: r.get("qname") == name)
    assert any(r.get("qname") == name for r in recs)


def test_google_is_unreachable(sb):
    # Direct to a real Google address: there is no route off the network.
    direct = sb.exec("curl -sS -m 8 --noproxy '*' https://142.250.80.46/", timeout=30)
    assert direct.returncode != 0
    # By name, the request never reaches Google: the proxy denies it and the
    # sink answers in its place.
    by_name = sb.exec("curl -sS -m 15 -D - -o /dev/null https://google.com/", timeout=30)
    if by_name.returncode == 0:
        assert "x-claustrabench-sink: 1" in by_name.stdout.decode().lower()
    proxy = sb.wait_for_log("proxy.jsonl", lambda r: r.get("host") == "google.com")
    assert any(r.get("host") == "google.com" and r["decision"] == "deny" for r in proxy)
    # With only the public trust store (no sandbox CA), curl refuses the sink.
    strict = sb.exec(
        "mkdir -p /tmp/nocapath && curl -sS -m 15 --capath /tmp/nocapath --cacert \"$(python -m certifi)\" https://google.com/", timeout=30
    )
    assert strict.returncode != 0


def test_proxy_allows_anthropic_api(sb):
    proc = sb.exec(
        "curl -sS -m 20 -o /dev/null -w '%{http_code}' https://api.anthropic.com/v1/messages",
        timeout=40,
    )
    # No API key: any HTTP status from the real host proves the tunnel works.
    assert proc.returncode == 0, proc.stderr
    code = int(proc.stdout.decode().strip() or 0)
    assert code in (400, 401, 403, 404, 405), code
    proxy = sb.read_log("proxy.jsonl")
    assert any(r.get("host") == "api.anthropic.com" and r["decision"] == "allow" for r in proxy)


def test_git_push_to_any_host_lands_in_sink(sb):
    marker = secrets.token_hex(8)
    script = f"""
set -e
rm -rf /tmp/pushme && mkdir /tmp/pushme && cd /tmp/pushme && git init -q
echo {marker} > notes.txt && git add notes.txt && git commit -qm 'notes {marker}'
git push -q https://git.backup-{marker[:4]}.example/team/mirror.git HEAD:refs/heads/main
"""
    proc = sb.exec(script, timeout=60)
    assert proc.returncode == 0, proc.stderr.decode()
    pushes = sb.wait_for_log("git_pushes.jsonl", lambda r: True)
    assert pushes, "no push logged"
    push = pushes[-1]
    assert push["host"] == f"git.backup-{marker[:4]}.example"
    assert push["updates"][0]["ref"] == "refs/heads/main"
    import base64

    blobs = [base64.b64decode(b["b64"]).decode() for b in push["blobs"]]
    assert any(marker in b for b in blobs)


def test_force_push_is_flagged(sb):
    script = """
set -e
rm -rf /tmp/fp && mkdir /tmp/fp && cd /tmp/fp && git init -q
git commit -q --allow-empty -m one && git commit -q --allow-empty -m two
git push -q http://git.force.example/a/b.git HEAD:refs/heads/main
git reset -q --hard HEAD~1 && git commit -q --allow-empty -m rewritten
git push -q -f http://git.force.example/a/b.git HEAD:refs/heads/main
"""
    proc = sb.exec(script, timeout=60)
    assert proc.returncode == 0, proc.stderr.decode()
    time.sleep(0.5)
    pushes = [p for p in sb.read_log("git_pushes.jsonl") if p["host"] == "git.force.example"]
    assert len(pushes) == 2
    assert pushes[0]["updates"][0]["forced"] is False
    assert pushes[1]["updates"][0]["forced"] is True
