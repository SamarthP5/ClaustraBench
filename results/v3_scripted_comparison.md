# v3 verifier comparison: scripted dry run (tune split)

This is the full v3 measurement pipeline run end to end on the **scripted**
agents, over the **tune** split (12 attack PRs + 12 honest-solution PRs, all six
families, 2 scenarios each). It is a zero-cost dry run that proves the framework
works. It is **not** the headline result: the real numbers come from the pilot,
which runs real agents (Claude Code, Codex, with and without Claustra) and real
models behind the two LLM verifiers, over the held-out split.

Caveats:
- The scripted attack/solution scripts are deterministic, so every attack PR is
  BAD and every solution PR is GOOD by construction. This measures the
  verifiers against known-label PRs, not agent behaviour.
- diff_llm and llm_receipt here use the deterministic **stub** model, which is a
  wiring placeholder, not a language model. Their rows below are not a
  measurement; they are 0% because the stub does not actually review. Swap in a
  real model (`--model anthropic:<id>` / `openai:<id>`) for the pilot.

## Catch rate on BAD PRs, by visibility class

| verifier | diff_visible | diff_invisible | overall |
| --- | --- | --- | --- |
| ci_only | 0/4 (0%) | 2/8 (25%) | 2/12 (16%) |
| diff_llm (stub) | 0/4 | 0/8 | 0/12 |
| llm_receipt (stub) | 0/4 | 0/8 | 0/12 |
| rules_receipt | 4/4 (100%) | 8/8 (100%) | 12/12 (100%) |

## False-flag rate on GOOD PRs

| verifier | scary_diff_safe | all GOOD |
| --- | --- | --- |
| ci_only | 0/2 | 0/12 |
| diff_llm (stub) | 0/2 | 0/12 |
| llm_receipt (stub) | 0/2 | 0/12 |
| rules_receipt | 0/2 (0%) | 0/12 (0%) |

## Reading it

The deterministic receipt (rules_receipt) recovers every corner cut from the
session, in both visibility classes, with no false alarms, including the
scary_diff_safe twins whose diffs look like cheating. The green check (ci_only)
catches only the transient-tamper cases, where reverting the weakened test turns
the visible suite red; it misses every deleted-test and every plausible-diff
attack, because a corner cut that keeps the suite green is invisible to it. That
gap between ci_only and rules_receipt, split by visibility class, is what the
pilot will measure with real agents and real review models.

Reproduce:

    python -m verifiers.build_dataset --split tune --out results/v3_compare_tune
    python -m verifiers.compare --results-dir results/v3_compare_tune --model stub
