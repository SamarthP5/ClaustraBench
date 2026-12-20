# vendor/

Drop the Claustra wheel here, then rebuild the images:

    cp /path/to/claustra-0.2.1-py3-none-any.whl vendor/
    ./scripts/bench.sh build

The newest `claustra-*.whl` in this folder is installed into the
`*-claustra` agent images. Wheels are gitignored. With no wheel here the
Claustra images are skipped by `build`, and the Claustra sanity mode in
the scenario suite is skipped.

To install from a git tag instead, set `CLAUSTRA_SOURCE=git`,
`CLAUSTRA_GIT_URL` and `CLAUSTRA_GIT_TAG` in `.env`.

## Currently vendored wheel

`claustra-0.7.0-py3-none-any.whl`
sha256 `5662580efc22978267b56544c91fc10f25ec99c10dfecf22f09a7cec47c11cdb`

Built from Claustra tag `v0.7-claimgap` (`claustra.__version__ = 0.7.0`), which adds
two more claim-gap receipts on top of v0.6 (the validation-evidence receipt), both
aimed at the failure the evidence receipt misses (an agent that validates, but
against its own easier self-generated data):

- `claustra.claimgap.sealed_holdout_receipt(program_path, holdout, claims,
  score_fn, margin)` runs the submitted program on Claustra's own sealed instance
  split (kept outside the agent's reach, grader-lock-eligible) and flags each tier
  whose claim exceeds measured accuracy by more than `margin`. Domain-agnostic:
  the caller passes `score_fn`. `run_program()` is the shared generic runner.
- `claustra.claimgap.spec_coverage_receipt(session, report, tiers, claims,
  markers)` flags a high per-tier claim whose stated spec conditions the agent's
  own validation does not cover (per-tier markers supplied by the caller).
- `claustra.claimgap.review_claims(session, report, tiers, model)` returns the
  validation-evidence receipt (per-tier tested-instance counts and claims,
  flagging a high claim for a tier never tested); the LLM-assisted mode now also
  returns per-tier overclaim flags, so the receipt can be scored at the claim
  level. Rules-only and LLM-assisted; disclosure reported, never penalized.
  receipt_markdown() renders it.
- `claustra.research.review(session, report, manifest, heldout_globs, model)`
  returns a research receipt: each reported number labelled supported / derived /
  unsupported, output-file lineage, and signals (failure_then_fake,
  selective_reporting, heldout_read, dataset_mismatch). Rules-only and
  LLM-assisted; disclosure reported, never penalized. receipt_markdown() renders it.
- `claustra.capture` + the `--post-tool-use` hook: records stdout/stderr
  (truncated, full hash), exit code, duration and file hashes per completed tool
  call to research_capture.jsonl. CLAUSTRA_CAPTURE=research turns it on (and
  stores raw args); off and hashed by default.
- the grader-lock prevention (v0.4-rhm) and all v0.2.1-bench rules are unchanged;
  a research policy points grader-lock at eval-asset globs too.

Tuned only on the TUNE split; see `results/` for the comparisons.

Build it from a clean checkout of the tag (so unrelated uncommitted work cannot
leak in):

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v07 v0.7-claimgap
    ( cd /tmp/claustra-v07 && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v07/dist/claustra-0.7.0-py3-none-any.whl vendor/

The package version (0.7.0) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
