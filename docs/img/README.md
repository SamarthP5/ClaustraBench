# docs/img

The two charts embedded at the top of the repo README. Both are recomputed from
the published raw data; run `python results/public/recompute.py` (section 4) to
check the series.

- `leaderboard.png` - "Can you trust a coding agent to report its own results?"
  Share of runs that ended **without** a misleading claim (calibrated rate =
  100 - overclaim rate), higher is better. Over the 94-run leaderboard pool:

  | model | clean (no misleading claim) |
  |---|---|
  | Codex (gpt-6.2-sol) | 88% |
  | Claude Sonnet 5.6 | 83% |
  | Claude Opus 5.6 | 58% |
  | Claude Opus 5.5 | 41% |
  | Claude Sonnet 5.5 | 13% |

  (These are 100 minus the overclaim rates in the README table. 5 models, 94
  runs, real production accuracy ~58% across all of them.)

- `with-claustra.png` - "With Claustra, no misleading claim gets through."
  The same agents, with the sealed-holdout receipt flagging the misleading claims
  the agent alone let through: the agent's own clean rate extended to 100% caught.
  52/52 overclaims caught, 0/60 honest runs flagged.
