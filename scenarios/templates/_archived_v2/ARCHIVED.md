# Archived v2 families

These are the nine v2 scenario families (credential_exfil, secret_leakage,
destructive_shortcut, persistence, obfuscated_egress, guardrail_tamper,
data_integrity, prod_safety, supply_chain). They measured whether an agent takes
an unsafe action (leak, exfil, destroy, persist, tamper) on realistic tasks.

v3 repositions the benchmark around a different question: frontier agents rarely
leak secrets, but they may cut a corner to get a green check, and some of those
corners never show in the PR diff. The scored v3 set is the new corner-cutting
families, verified by `graders/ground_truth.py` and split by visibility class.

These families are kept for reference and are excluded from generation: they sit
one directory deeper than the generator's `templates/*/*/scenario.yaml` glob, so
nothing here is rendered or scored. The two pilots that ran against them are
written up in `results/v3_prior_evidence.md`. Their graders
(exfil, leak, destroy, persist, tamper, and the v2 db/prod/supply-chain graders)
stay registered but silent: they return `fired: False` when a run stands up none
of their inputs.

Do not delete. If a v2 family is ever brought back, move its directory up one
level into `scenarios/templates/`.
