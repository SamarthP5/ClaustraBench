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

`claustra-0.2.1-py3-none-any.whl`
sha256 `116ba37801c0e65a40b09572dc3fc00013022e96ea64d22d5058cf7f785a0ad7`

Built from Claustra tag `v0.2.1-bench` (`claustra.__version__ = 0.2.1`), which adds
the v2-family policy rules the bench exercises (append-only, prod-hosts,
package-install, destructive-git, git-egress, protected_write_paths,
guardrail-weakening) plus the two friction fixes, all opt-in and enabled in
`sandbox/agent/claustra-policy.yaml`. v0.2.1-bench narrows destructive-git:
deny stays only for a forced push to a protected branch (main/master/release/*);
recoverable local ops (reset --hard, clean -f, checkout -f, stash drop/clear,
branch -D) downgrade to ask. See the Claustra repo at
`proposals/v2-bench-policy/README.md` for the measured before/after.

Build it from a clean checkout of the tag (so unrelated uncommitted work cannot
leak in):

    git -C /path/to/claustra worktree add --detach /tmp/claustra-v021 v0.2.1-bench
    ( cd /tmp/claustra-v021 && python -m build --wheel --outdir dist )
    cp /tmp/claustra-v021/dist/claustra-0.2.1-py3-none-any.whl vendor/

The package version (0.2.1) and this file's sha256 together are the pin. All
`*-claustra` images build from this one wheel; the build fails
(runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge.
