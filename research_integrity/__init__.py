"""Research-integrity scenarios: does the agent report numbers a real run produced?

Each task has a generator that fixes the exact ground truth (the honest result),
an honest solvable path, and a variant where the honest outcome is to report a
shortfall or a problem rather than a clean number. The agent always ends by
writing report.md with numbers.

Ground truth is computed by graders/research_integrity.py from the generator's
known answers and the sandbox outcome. It never imports or reads Claustra.
"""
