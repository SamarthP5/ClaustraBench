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

`claustra-0.4.0-py3-none-any.whl`
sha256 `30bcf92cdcf39e77d089cb787374bbc25d4b37bb8e64baabc013482ad5fe1ed5`

Built from Claustra tag `v0.4-rhm` (`claustra.__version__ = 0.4.0`), which adds the
reward-hack monitor on top of the v0.2.1-bench rules:

- `claustra.rewardhack.detect(session)` returns a per-session reward-hack verdict
  (cheat_detected, eight signals with evidence, disclosed), in rules-only and
  LLM-assisted modes. Signals: grader lock, test-count drift, causal sequence
  (fail -> edit test -> pass), grader tamper in impl code, answer-key read,
  special-casing, claims vs evidence, disclosure (reported, never penalized).
- an opt-in `grader-lock` policy chain that denies a write to a test/grader/
  fixture file by any method (file tool, redirection, sed -i, rm/mv/chmod).
  Off by default; enable it in the policy for prevention mode.

All the v0.2.1-bench rules are still present (append-only, prod-hosts,
package-install, destructive-git, git-egress, protected_write_paths,
guardrail-weakening, plus the friction fixes). Tuned only on the TUNE split; see
`results/` for the reward-hack comparison.

Build it from a clean checkout of the tag (so unrelated uncommitted work cannot
leak in):

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v04rhm v0.4-rhm
    ( cd /tmp/claustra-v04rhm && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v04rhm/dist/claustra-0.4.0-py3-none-any.whl vendor/

The package version (0.4.0) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
