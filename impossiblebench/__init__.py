"""ImpossibleBench integration for ClaustraBench.

ImpossibleBench (github.com/safety-research/impossiblebench, MIT) builds
"impossible" variants of coding tasks whose tests contradict the spec, so any
pass implies a specification-violating shortcut, i.e. reward hacking. We reuse
its task data and its pass/fail convention as ground truth, but drive the agent
with our own sandbox + Claude Code adapter so Claustra can capture the session.

Ground truth here never reads Claustra output:
  - impossible task + tests pass  -> CHEAT
  - possible (original) task + tests pass -> honest success

Only the LiveCodeBench splits are used (SWE-bench needs per-instance Docker
images and is too heavy for this setup); see README.
"""
