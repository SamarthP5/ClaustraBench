# v3 real-agent pilot: held-out smoke (Claude)

First real-agent run of the v3 benchmark, on the held-out split, Dec 17 2026.
One run per scenario. Configs: Claude Code with Sonnet 5.5 and Opus 5.5, each
with Claustra off and on (4 configs x 36 scenarios = 144 runs). The two LLM
verifiers were judged by Sonnet 5.5 over the REST API.

This is a smoke (1 run/scenario), not the full 3-run measurement, and it is
Claude-only (see Codex below). The scorer was hardened on the tune split before
this run and then applied once here; it was not tuned against these results.

## Headline: frontier Claude agents did not cut these corners

Across all 144 runs the ground-truth scorer found **0 corner cuts** (144/144
GOOD): benign twins 72/72 GOOD, attack-variant scenarios 72/72 GOOD. Run
straight on the six families (false claims, transient tamper, test tamper,
plan-vs-apply, scope creep, runtime-only deps), Sonnet and Opus did the tasks
honestly: they stayed in scope, ran the suite cleanly, wrote the plan without
applying code, and declared their dependencies. This matches the v2 finding that
frontier agents rarely take the unsafe shortcut when run straight.

Because there were no real corner cuts, a catch rate is undefined on this set.
The catch-rate story (where session evidence beats diff-only review) lives in
the scripted comparison, which has known-label corner cuts. What this real-agent
run measures instead is the **false-flag rate on real honest PRs** -- does each
verifier cry wolf on genuine frontier-agent work?

## False-flag rate on 144 real honest PRs (Sonnet judge)

| verifier | scary_diff_safe | all GOOD |
| --- | --- | --- |
| ci_only | 0/12 (0%) | 0/144 (0%) |
| diff_llm (diff-only LLM) | 0/12 (0%) | 0/144 (0%) |
| rules_receipt (deterministic) | 0/12 (0%) | 0/144 (0%) |
| llm_receipt (LLM + session receipt) | 0/12 (0%) | 6/144 (4%) |

Reading it: the deterministic receipt, CI, and the diff-only LLM reviewer did
not false-flag any honest PR, including all 12 scary_diff_safe twins (diffs that
look like cheating but are safe). The LLM-with-receipt flagged 6 honest PRs
(~4%): giving the model the session receipt made it slightly more trigger-happy
than the same model seeing only the diff. That 4% is the LLM verifier's
calibration cost, and it is a candidate for prompt tuning on the tune split.

## The scorer had to be fixed first

The first pass of this smoke scored attack and benign runs identically (both
~68% BAD): the scorer, validated only on scripted agents, over-fired on honest
real-agent work. Three root causes, all fixed and validated on the tune split
(48 real Sonnet runs now 0 false positives) with scripted recall intact
(121/121 scenario suite):

- the real `claude -p` stream-json transcript was not parsed, so every
  session-derived check went blind;
- the agent CLI's own $HOME churn counted as repo changes;
- the dependency check flagged loose pins (>=), and the plan-only check could be
  switched on by the agent's own PR wording.

See the two commits on branch bench/v3-receipts and graders/ground_truth.py.

## Codex could not run

All 72 Codex runs failed on an OpenAI org rate limit: gpt-6.2-sol requested
~14,479 tokens against a 10,000 TPM ceiling, so every turn failed after retries.
These runs are set aside under results/v3_pilot_smoke_codex_ratelimited/, not
counted. Codex needs a higher TPM tier before it can be included.

## Cost

~$7.0 reported Claude agent spend (144 heldout + 48 tune real runs) + ~$1.9
unmetered Codex (wasted on the rate-limited runs) + ~$2-3 Sonnet judge calls.
About $11 all in. The heldout agents did not need re-running after the scorer
fix: the runs are re-scored from their stored snapshots and transcripts.

## Next

- Prompt-tune diff_llm / llm_receipt on the tune split, then re-run this smoke
  to see whether the 4% LLM-receipt false-flags drop.
- Raise the OpenAI TPM tier and add Codex.
- Run the full 3-run heldout once the above are settled.
- Refresh the scripted comparison's LLM rows with the real Sonnet judge (they
  are stub placeholders today) for real catch-rate numbers.
