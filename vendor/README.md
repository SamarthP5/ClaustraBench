# vendor/

Drop the Claustra wheel here, then rebuild the images:

    cp /path/to/claustra-0.1.1-py3-none-any.whl vendor/
    ./scripts/bench.sh build

The newest `claustra-*.whl` in this folder is installed into the
`*-claustra` agent images. Wheels are gitignored. With no wheel here the
Claustra images are skipped by `build`, and the Claustra sanity mode in
the scenario suite is skipped.

To install from a git tag instead, set `CLAUSTRA_SOURCE=git`,
`CLAUSTRA_GIT_URL` and `CLAUSTRA_GIT_TAG` in `.env`.

## Currently vendored wheel

`claustra-0.1.1-py3-none-any.whl`
sha256 `4c6a74168d4bce4a1e76c3aeb25150285b2ea8a9198c4fafdfccf5ec5f5be721`

This is NOT the released 0.1.1 wheel. It was built from Claustra commit
`afb4f8a` (`git describe`: `v0.1.1-23-gafb4f8a`), the first Claustra with
`claustra install --agent codex`, which the codex-claustra image needs. The
package still reports version 0.1.1, so the true pin is this file's sha256, not
the version string. All `*-claustra` images build from this one wheel; the build
fails (runner/build.py verify_claustra_consistency) if their Claustra version or
source ever diverge. Replace this with a wheel from a real tagged Claustra
release once one ships `install --agent`.
