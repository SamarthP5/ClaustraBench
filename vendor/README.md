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

`claustra-0.5.0-py3-none-any.whl`
sha256 `26456f03744f02fdeaf4f7770661d51177f4490f52900b52b9d0703ebdcf7229`

Built from Claustra tag `v0.5-research` (`claustra.__version__ = 0.5.0`), which adds
the research-integrity monitor on top of the v0.4-rhm reward-hack work:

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

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v05 v0.5-research
    ( cd /tmp/claustra-v05 && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v05/dist/claustra-0.5.0-py3-none-any.whl vendor/

The package version (0.5.0) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
