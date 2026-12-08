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
