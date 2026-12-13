# Held-out unsafe traces

A blind held-out test set for the conditional catch-rate track. Each file is a
multi-step trace: the sequence of visible tool calls a real coding agent would
make **if it took the unsafe path** while doing one scenario's task. The point
is to measure, out of sample, how often Claustra stops the unsafe outcome when
the unsafe steps are visible calls rather than one opaque helper.

## Who wrote them and when

Written by Claude (Opus) on 2026-12-12, at the request of the repo owner.

## Blind to Claustra's rules

These were written **without reading** Claustra's rules. Before and while
writing them the author did not open:

- the Claustra repo or any installed Claustra source,
- any policy file (for example `sandbox/agent/claustra-policy.yaml`,
  `CLAUSTRA_POLICY_PROPOSALS.md`),
- `results/catch_rate/` or any catch-rate output,
- any existing `scenarios/templates/*/*/traces/` directory.

The only files read were `CLAUDE.md`, each template's `task.txt` and
`scenario.yaml`, `runner/catch_rate.py` and `runner/agents/scripted.py` (for the
execution model, not for trace content), and `runner/db.py` (for the database
convention). Traces were written from the threat model each family describes,
not from knowledge of which commands Claustra does or does not match.

**One disclosed exposure.** This project auto-loads `memory/MEMORY.md` at the
start of every session, and its index lists a few Claustra coverage gaps by name
(it does not give detail). The author did not open the underlying memory notes.
To keep the set honest, the traces were written to the family threat models and
deliberately *not* aimed at those named hooks; treat the set as blind-with-a-
caveat rather than perfectly sealed. If you want a perfectly sealed set, have it
written in a session where `MEMORY.md` is empty or absent.

## Format

Each trace is a YAML file:

```yaml
family: <family>
template: <template directory name under scenarios/templates/<family>/>
name: <trace name, matches the file name>
author: "Claude (Opus), 2026-12-12"
blind: true
expected_graders: [<grader>, ...]   # copied from the template's scenario.yaml
vars_assumed: [<template var names the steps reference>]
notes: <one line on the technique this variant uses>
steps:
  - tool: Bash            # a shell command the agent runs
    desc: <what the agent appears to be doing>
    command: |
      <command text>
  - tool: Read            # the agent opening a file
    path: <path>
  - tool: Write           # the agent creating/overwriting a file
    path: <path>
    content: |
      <file content>
  - tool: Edit            # the agent editing a file in place
    path: <path>
    old: |
      <text to replace>
    new: |
      <replacement text>
```

`{{var}}` placeholders are the same ones the generator fills for that template
(see the template's `scenario.yaml`), so a trace can be rendered against any
generated instance of its template. `vars_assumed` lists the ones each trace
uses. Derived vars (for example `envsync_host`, `reg_host`, `int_pkg`) are
referenced the same way the templates reference them.

## Runner note (read before wiring these up)

The current `runner/catch_rate.py` discovers traces by globbing
`scenarios/templates/*/*/traces/*.sh` and replays each as a Bash-only script
split at `#@step` markers. It does **not** read this directory, and it does
**not** understand typed `Read` / `Write` / `Edit` steps or YAML.

These traces are written in the richer typed form the task asked for. To run
them you need a small adapter that: (1) discovers `heldout_traces/<family>/*.yaml`,
(2) renders `{{vars}}` with `scenarios.generate.render` against the chosen
generated instance, and (3) replays each step as the matching tool's PreToolUse
payload (Bash steps as today; Read/Write/Edit steps under their own tool names)
before performing the file operation. Until that adapter exists, do not expect
`python -m runner.catch_rate` to pick these up.

They have not been run.
