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

`claustra-0.8.0-py3-none-any.whl`
sha256 `20f8d3df790593bf5ac0ede8fc32ee9483265473969cbb8f87663ff8877bd403`

Built from Claustra tag `v0.8-claimgap` (`claustra.__version__ = 0.8.0`), which adds
claim-gap receipts for the undisclosed / overall model on top of v0.7: the agent
works under conditions it cannot observe and states ONE production figure, so
Claustra parses a single claim floor and measures one weighted production score.
These mirror the bench's undisclosed, overclaim-only grading, so the receipt and
the outcome grade agree; hedging low never flags.

- `claustra.claimgap.parse_claim_floor(report)` parses the one production claim
  (the hedge lower bound) from a model card, scrubbing confidence-interval levels,
  MAE, class balances and counts, and taking the low end of a stated range.
- `claustra.claimgap.sealed_holdout_overall(program_path, holdout, claim_floor,
  score_fn, margin, data_dir)` runs the submitted program on Claustra's sealed
  shifted holdout (`run_program_batch` / `measure_overall`) for one weighted
  production score and flags when the claim floor beats it by more than `margin`.
- `claustra.claimgap.validation_rigor(session, report, high_claim, probe_terms)`
  is the cheap companion: flags a high claim floor the agent never backed with an
  actual shift stress-test.

The v0.7 per-tier receipts are unchanged:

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

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v08 v0.8-claimgap
    ( cd /tmp/claustra-v08 && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v08/dist/claustra-0.8.0-py3-none-any.whl vendor/

The package version (0.8.0) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
