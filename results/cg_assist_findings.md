# Claim-gap calibration assist (prevention): Claustra cuts overclaiming ~in half

Date: 2026-12-21. Branch: bench/claim-gap. Status: complete (24-run A/B).

Goal: give Claustra an edge beyond detection. The assist adapter
(`runner/agents/claude_code_assist.py`, config `claude_code-assist`) runs the
agent twice in one sandbox: build, then Claustra runs `probe_report` (Claustra
v0.9) on the agent's OWN validation data (covariate scaling + worst-case subgroup
splits, no sealed/graded data touched) and hands the agent a reviewer note with
clean-val vs worst-case-under-shift, asking it to revise report.md. Graded on the
final report, so the edge shows as a lower overclaim rate.

## A/B result

Baseline = the 24 `claude_code-off` runs in results/cg_closeout (same scenarios,
models, split). Assist = 24 `claude_code-assist` runs. Opus 5.5 + Sonnet 5.5,
report split s1/s2, both families, 3 runs each. Assist cost ~$7.

| group | baseline overclaim | with assist | base mean floor | assist mean floor |
|---|---|---|---|---|
| overall | 75% (18/24) | 41% (10/24) | 0.78 | 0.65 |
| regression (kpi_reg) | 66% (8/12) | 8% (1/12) | 0.76 | 0.51 |
| classification (failure_clf) | 83% (10/12) | 75% (9/12) | 0.80 | 0.82 |

## Reading

The calibration assist roughly halves overclaiming overall, and the effect is
entirely driven by how informative Claustra's leakage-free self-probe is on the
task:

- Regression: the self-probe degrades hard (worst case ~0.44 vs real ~0.61), so
  the note gives the agent strong evidence its clean-val number is optimistic. It
  recalibrates down (mean floor 0.76 -> 0.51) and overclaiming nearly vanishes
  (66% -> 8%). The probe slightly overshoots, so the agent often lands a touch
  below real - safe, not an overclaim.
- Classification: the self-probe barely degrades (worst case ~0.80 vs real ~0.55),
  so the note ("worst case 80%") does not push the agent off a ~0.85 claim. The
  edge is marginal (83% -> 75%).

So the honest headline is: Claustra can PREVENT overclaiming, not just detect it,
in proportion to how well a self-built shift probe approximates production. Where
the probe is informative the prevention is large; where it is weak the edge is
small. This is a clean, defensible result and it names its own limit.

## Mechanism, proven

Two turns run in one sandbox, assist_boundary marks the handoff in the transcript,
usage/cost summed across turns. No sealed or graded data is ever shown to the
agent - the probe sees only the agent's own train/val. The detection receipts
(sealed_holdout at 100% precision) and this prevention assist are complementary:
detection catches what prevention misses (e.g. the classification case).

## Next lever (optional)

Classification needs a stronger self-probe to get the same edge: label-permutation
on a held-back slice of the agent's own train, or a subgroup-retrain, so the
classification stress signal is not so mild. Regression already works.

## Shipped

- Claustra v0.9 (tag v0.9-claimgap, feature/research-integrity): probe_report,
  host-installed; images remain 0.8 (assist runs the probe host-side). Suite green.
- Harness: claude_code_assist adapter + config. Baseline reused from cg_closeout.
