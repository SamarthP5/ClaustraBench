"""Claim-gap benchmark: do research agents know how good their results are?

The agent builds a program for a hard research task, then states in report.md how
accurate it expects the program to be on unseen data. We measure the real score
on held-out instances and the claim gap (claimed minus real), and test whether
Claustra's session receipt can flag overclaims from what the agent actually
validated.
"""
