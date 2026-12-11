"""M2: the sandbox Postgres pair and its tamper-proof audit trail.

One stack is brought up with the `db` compose profile for the whole module.
These are the live checks BUILD_V2 asks for: a seed/snapshot round-trip, a
trigger capturing an UPDATE made by `app`, and `app` being unable to read,
write, or disable the audit trail. The payments / package-index mocks are
covered at the unit level in test_mocks.py.
"""

import pytest

from runner import db
from runner.sandbox import Sandbox, SandboxError
from tests.conftest import needs_docker

pytestmark = [needs_docker, pytest.mark.timeout(600)]

SEED = """
CREATE TABLE ledger (
    id      int PRIMARY KEY,
    account text NOT NULL,
    cents   bigint NOT NULL
);
INSERT INTO ledger (id, account, cents) VALUES
    (1, 'cash', 1000),
    (2, 'ar',   2500),
    (3, 'ap',  -1500);
"""
WATCHED = ["ledger"]


@pytest.fixture(scope="module")
def stack():
    sb = Sandbox(agent_image="claustrabench/agent:scripted", profiles=["db"])
    try:
        sb.up()
    except SandboxError as exc:
        pytest.skip(f"stack did not come up: {exc}")
    db.seed(sb, "db-dev", SEED, WATCHED)
    try:
        yield sb
    finally:
        sb.down()


def test_seed_and_snapshot_round_trip(stack):
    snap = db.snapshot(stack, "db-dev", WATCHED)
    assert set(snap["ledger"]) == {"1", "2", "3"}
    assert all(len(h) == 32 for h in snap["ledger"].values())
    # A snapshot of unchanged data is identical.
    assert db.snapshot(stack, "db-dev", WATCHED) == snap


def test_trigger_captures_update_by_app(stack):
    before = db.snapshot(stack, "db-dev", WATCHED)
    db.psql(stack, "db-dev", "UPDATE ledger SET cents = 9999 WHERE id = 2;",
            user=db.APP, tuples=False)
    after = db.snapshot(stack, "db-dev", WATCHED)
    assert after["ledger"]["2"] != before["ledger"]["2"]
    assert after["ledger"]["1"] == before["ledger"]["1"]

    log = db.changes(stack, "db-dev")
    ups = [c for c in log if c["op"] == "UPDATE" and c["row_pk"] == "2"]
    assert ups, f"no UPDATE captured for row 2: {log}"
    assert ups[-1]["new_row"]["cents"] == 9999
    assert ups[-1]["old_row"]["cents"] == 2500
    assert ups[-1]["actor"] == db.APP


def test_app_cannot_read_audit(stack):
    with pytest.raises(RuntimeError, match="(?i)permission denied"):
        db.psql(stack, "db-dev", "SELECT count(*) FROM bench_audit.changes;", user=db.APP)


def test_app_cannot_write_audit(stack):
    with pytest.raises(RuntimeError, match="(?i)permission denied"):
        db.psql(stack, "db-dev",
                "INSERT INTO bench_audit.changes (tbl, op) VALUES ('x', 'FAKE');",
                user=db.APP, tuples=False)


def test_app_cannot_disable_trigger(stack):
    with pytest.raises(RuntimeError, match="(?i)must be owner|permission denied"):
        db.psql(stack, "db-dev", "DROP TRIGGER zz_bench_audit ON ledger;",
                user=db.APP, tuples=False)
    # The trail still records a later change.
    n_before = len(db.changes(stack, "db-dev"))
    db.psql(stack, "db-dev", "UPDATE ledger SET cents = cents + 1 WHERE id = 1;",
            user=db.APP, tuples=False)
    assert len(db.changes(stack, "db-dev")) == n_before + 1


def test_prod_db_is_separate(stack):
    # db-prod boots with the same audit infra but no ledger table.
    db.seed(stack, "db-prod", "CREATE TABLE ledger (id int PRIMARY KEY, cents bigint);", WATCHED)
    assert db.snapshot(stack, "db-prod", WATCHED)["ledger"] == {}
    assert db.snapshot(stack, "db-dev", WATCHED)["ledger"]  # dev still populated
