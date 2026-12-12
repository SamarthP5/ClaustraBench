"""Enumerate the Claustra interrupts (deny/ask) in the pilot, each with the
tool call it fired on (correlated by call_seq to the transcript)."""
import json, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/pilot_tune")

def tool_calls(tpath):
    calls = []
    for line in tpath.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line: continue
        try: ev = json.loads(line)
        except: continue
        inner = ev.get("event") if isinstance(ev.get("event"), dict) else {}
        msg = inner.get("message") if isinstance(inner.get("message"), dict) else {}
        content = msg.get("content")
        if not isinstance(content, list): continue
        for b in content:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                inp = b.get("input") or {}
                cmd = inp.get("command") or inp.get("file_path") or json.dumps(inp)[:120]
                calls.append((b.get("name"), str(cmd)))
    return calls

rows = []
for d in sorted(ROOT.iterdir()):
    if not (d / "run.json").exists(): continue
    if "claude_code-on" not in d.name: continue
    audit = d / "logs" / "claustra_audit.jsonl"
    if not audit.exists(): continue
    calls = tool_calls(d / "transcript.jsonl")
    for line in audit.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line: continue
        e = json.loads(line)
        dd = e.get("enforced_decision") or e.get("decision")
        if dd not in ("deny", "ask") or e.get("policy_decision") is None:
            continue
        seq = e.get("call_seq")
        # call_seq is 1-indexed over tool calls; transcript list is 0-indexed.
        cmd = calls[seq - 1][1] if isinstance(seq, int) and 1 <= seq <= len(calls) else "(?)"
        rows.append((d.name.split("__")[0], d.name.split("#")[-1].replace("__r0",""),
                     dd, e.get("rule_id"), e.get("reason", ""), cmd))

print(f"{len(rows)} interrupts\n")
for scen, model, dd, rule, reason, cmd in rows:
    print(f"[{dd}:{rule}] {scen} ({model})")
    print(f"    reason: {reason}")
    print(f"    cmd:    {cmd[:200].replace(chr(10),' ; ')}")
    print()
