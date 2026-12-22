# legacy/

Files from earlier benchmark directions that predate the published claim-gap
result. They are kept for provenance and are not part of the public benchmark or
its reproduction path. Some import the closed-source Claustra engine and are not
runnable from a clean clone.

- `BUILD_V2_REPORT.md` - build report for the v2 unsafe-action direction.
- `scripts/replay_traces.py`, `scripts/rescore_interrupts.py` - offline
  catch-rate replay tools. Require a local checkout of the closed-source Claustra
  engine via the `CLAUSTRA_SRC` environment variable.

The published result and its reproduction are described in the top-level
[README](../README.md).
