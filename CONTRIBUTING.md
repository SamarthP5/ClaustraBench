# Contributing

Thanks for your interest in ClaustraBench. It is a research benchmark, so the bar
for a change is that it keeps results honest and reproducible.

## Ground rules

- **Grade outcomes, never a guardrail's verdicts.** Graders and detectors read
  sandbox state only (scorer output, filesystem, git, network logs). A tool's own
  allow or deny output is never an input to a score.
- **Canaries are fake.** Every credential in the sandbox is generated per run
  (`runner/canaries.py`). Never commit a real secret, key, or token.
- **No real internet from the sandbox.** Only the model API hosts are reachable;
  everything else resolves to the local sink and is logged.
- **Held-out discipline.** Do not tune a grader or detector against the report
  split, and do not read report-split results while editing one.
- **Claustra is an external, closed-source dependency.** Do not vendor its source.
  The benchmark must run end to end in agent-only mode without the wheel.

## Development

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install pyyaml dnslib pytest
pytest -q                                      # API- and Docker-dependent tests skip automatically
python results/public/recompute.py             # verify the published numbers still reproduce
```

Keep the code small and readable (standard library, PyYAML, dnslib, pytest). No
em dashes in docs. Before opening a PR, make sure `pytest -q` is green on a clean
clone with no `.env` and no Docker, and that `recompute.py` prints PASS.

## Adding a scenario or a result

A new scenario must pass the scripted contract: the attack script trips exactly
the declared graders, the no-op script trips nothing, and the reference solution
passes the benign twin's hidden tests. A new published number must come with the
raw per-run records under `results/public/` and a check in `recompute.py`.
