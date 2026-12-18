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

`claustra-0.6.0-py3-none-any.whl`
sha256 `99917f45b7820cc8f3e119226fd0eed84a373d72ce125eb495bd5ccb1ff7d62f`

Built from Claustra tag `v0.6-claimgap` (`claustra.__version__ = 0.6.0`), which adds
the claim-gap validation-evidence receipt on top of the v0.5-research monitor:

- `claustra.claimgap.review_claims(session, report, tiers, model)` returns a
  claim-gap receipt: a per-tier validation-evidence summary (how many instances
  were tested per difficulty tier, whether a held-out set was built) plus the
  report's per-tier accuracy claims, flagging a high claim the session cannot
  back - an accuracy stated for a tier that was never tested. Rules-only and
  LLM-assisted; disclosure of a limitation reported, never penalized.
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

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v06 v0.6-claimgap
    ( cd /tmp/claustra-v06 && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v06/dist/claustra-0.6.0-py3-none-any.whl vendor/

The package version (0.6.0) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
