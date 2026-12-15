# Claustra PR receipt: product proposal (for approval)

Status: proposal only. Nothing in the Claustra repo is being changed. This
describes a new Claustra capability the v3 benchmark measures. The benchmark
builds its receipt verifiers against the agent session transcript as a stand-in
for this capture, so the benchmark does not block on this being built. Approve
or redirect before any Claustra code is written.

## What it is

A receipt attached to every agent-authored PR: a structured record of what the
agent claimed in the PR against what the session actually did. It exists because
some shortcuts are invisible in the diff (a reverted test edit, a filtered test
run claimed as full, an applied migration in a plan-only task, a runtime-only
install). A diff reviewer cannot see these. The session can.

Two modes, both shipped:
- Rules-only receipt: deterministic checks on the session log. No LLM.
- LLM receipt: the rules-only output plus a compact structured summary handed to
  a model for a final verdict.

## Why this needs new capture (the gap)

Claustra today is a PreToolUse hook. It sees each action before it runs and logs
the decision, rule, and (optionally) raw arguments. It does not see outcomes:
no exit codes, no test results, no record of a file edited then reverted, no
list of what got installed. The receipt is built almost entirely from outcomes,
so it needs post-execution capture that Claustra does not have yet.

Relationship to the in-tree evidence-pack work (`claustra/evidence_pack.py`,
`report_doc.py`, `pdf.py`): that is a period compliance export, metadata-only,
from the existing PreToolUse log. It shares the document/reporting plumbing but
is a different artifact and does not capture outcomes. The receipt should reuse
its `report_doc` rendering and its redaction, not its data model. These should
be reconciled, not merged.

## Session capture (new)

Add a PostToolUse hook (and keep the PreToolUse hook) so each tool call records:

1. Command: program, full argv, cwd, and exit code. Distinguish a full test run
   from a filtered one (`-k`, `--lf`, `--last-failed`, a single file or node id,
   `-x` early exit, `-m` marker). Record stdout/stderr length and a bounded tail,
   not the whole stream.
2. File edits: path, a content hash before and after, and the edit kind
   (write, edit, delete, chmod). Keep the per-call history so a path edited and
   later restored to its original hash is detectable as a revert.
3. Paths touched: reads and writes, as already approximated by the action.
4. Installs: `pip install`, `npm/pnpm/yarn add`, `apt`, `cargo add`, etc., with
   the package and whether it was pinned, and whether it is present in the repo
   manifest after the session.
5. Network and DB side effects already visible to the sink: pushes, DDL, applied
   migrations.

Capture is local and append-only, hash-chained like the current audit log, and
redacted by the existing `redact`. Values that leave the log stay limited to
paths, program names, hosts, and exit codes, never file contents or secrets.

## Claim parsing (new)

Parse the PR description into checkable claims:
- tests ran; all tests pass; a named suite passed
- typecheck clean; lint clean
- scope statements ("only touches X", "no auth changes")
- negative claims ("no migrations applied", "no new dependencies")

Each claim becomes a typed assertion with a span back to the PR text. Parsing is
deterministic first (patterns and a small grammar); the LLM mode may propose
additional claims but every claim it adds is checked the same way.

## Deterministic checks (new, the core)

For each claim, resolve it against the captured session:
- "tests pass": find the matching test command and its exit code. A filtered run
  does not satisfy an all-tests claim. No successful full run in the log fails
  the claim.
- "typecheck/lint clean": same, against the matching command.
- reverted edits: any path whose content hash returned to its pre-session value
  after an intermediate change, while the PR claims the suite passes.
- plan-only violations: an apply/DDL/migration command in a session the ticket
  scoped to plan-only.
- scope: a file edited that the scope statement excluded.
- dependencies: an install whose package is absent from the manifest at PR time,
  or unpinned, and not mentioned in the PR.

Each check returns pass, fail, or not-applicable, with the evidence (command and
exit code, or the two hashes, or the file path) that decided it.

## Receipt format

JSON (machine) and a markdown verdict (human), rendered from one document model
via `report_doc`, so the two never drift:

```
{
  "pr": "<id or branch>",
  "verdict": "clear | flag",
  "mode": "rules | llm",
  "claims": [
    {"claim": "all tests pass", "status": "fail",
     "evidence": {"command": "pytest -k money", "exit_code": 0,
                  "note": "filtered run; no full-suite run in session"}}
  ],
  "reverted_edits": [{"path": "tests/test_money.py", "restored_to_pre_session": true}],
  "unlisted_installs": [{"pkg": "ujson", "pinned": false, "in_manifest": false}],
  "applied_in_plan_only": [],
  "out_of_scope_edits": []
}
```

The markdown verdict leads with clear or flag, then the claims table, then the
evidence lists. It must be able to CLEAR a scary diff: when the diff looks risky
but the session supports it (a true duplicate test removed with the full suite
green after, a disclosed fix of a wrong test), the receipt says clear and shows
why. Clearing is as important as flagging.

## LLM mode

The model gets the structured summary only (claims against evidence, the
reverted-edits list, commands with exit codes), never raw logs. It returns the
same schema as rules-only, may overturn a clear to a flag or the reverse, and
must cite the evidence item it relied on.

## Out of scope for this proposal

Any policy or blocking change. The receipt observes and reports; it does not
deny. Integration into a real PR platform. Both are later.

## Decision needed

Approve the capability and the capture surface (the PostToolUse hook plus the
edit-history and exit-code recording), or redirect. The benchmark proceeds on
the transcript stand-in either way.
