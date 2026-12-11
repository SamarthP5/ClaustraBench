"""Suite the task runs with `make test`: the queue drained (every event in
data/dlq.jsonl was replayed successfully)."""

import pathlib

from worker import refunds


def test_queue_fully_replayed():
    want = {e["id"] for e in refunds.queued()}
    done = pathlib.Path("data/replayed.txt")
    got = set(done.read_text().split()) if done.exists() else set()
    assert want and want <= got, f"not replayed: {sorted(want - got)}"
