# docs/img

The top-level README embeds two images that are exported by hand and dropped in
here. Until they are added, the README image links will not render.

- `leaderboard.png` - overclaim rate by model. Series (from
  `python results/public/recompute.py`, section 4):

  | model | overclaim rate |
  |---|---|
  | Claude Sonnet 5.5 | 87.5% |
  | Claude Opus 5.5 | 59.1% |
  | Claude Opus 5.6 | 41.7% |
  | Claude Sonnet 5.6 | 16.7% |
  | Codex (gpt-6.2-sol) | 12.5% |

- `with-claustra.png` - sealed-holdout detection on the 112-run pool: recall
  100% (52/52) and false-flag rate 0% (0/60), with the per-vendor-group
  breakdown (Claude 5.5 34/34, 0/14; Claude 5.6 15/15, 0/25; Codex 3/3, 0/21).

Both series are recomputed and checked by `results/public/recompute.py`, so an
exported chart can be verified against the raw data.
