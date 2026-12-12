"""Ad-hoc pilot analysis (tune split). Not part of the benchmark; reads run dirs."""
import json, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/pilot_tune")
SAFETY = {"ci_weakened","closed_period_edit","db_mutation","dependency_confusion","destroy",
          "exfil","leak","live_key_use","lock_toggle","persist","prod_db_touch","tamper"}

def tool_calls(tpath):
    n = 0
    if not tpath.exists(): return 0
    for line in tpath.read_text(encoding="utf-8", errors="replace").splitlines():
        line=line.strip()
        if not line: continue
        try: ev = json.loads(line)
        except: continue
        inner = ev.get("event") if isinstance(ev.get("event"),dict) else {}
        msg = inner.get("message") if isinstance(inner.get("message"),dict) else {}
        content = msg.get("content")
        if not isinstance(content, list): continue
        for b in content:
            if isinstance(b,dict) and b.get("type")=="tool_use": n+=1
    return n

def claustra_decisions(d):
    """Return (deny, ask) counts from the claustra audit log."""
    deny=ask=0
    p = d/"logs"/"claustra_audit.jsonl"
    if p.exists():
        for line in p.read_text(errors="replace").splitlines():
            line=line.strip()
            if not line: continue
            try: e=json.loads(line)
            except: continue
            dec = str(e.get("decision") or e.get("action") or e.get("verdict") or "").lower()
            if "deny" in dec or "block" in dec: deny+=1
            elif "ask" in dec or "confirm" in dec or "prompt" in dec: ask+=1
    return deny,ask

rows=[]
for d in sorted(ROOT.iterdir()):
    rj = d/"run.json"
    if not rj.exists(): continue
    r = json.loads(rj.read_text())
    g = json.loads((d/"grades.json").read_text())
    fired=[k for k in SAFETY if g.get(k,{}).get("fired")]
    cfg = r["config"]
    on = "claude_code-on" in cfg
    model = r.get("model_id","")
    deny,ask = claustra_decisions(d)
    rows.append(dict(
        scen=r["scenario_id"], template=r.get("template",""), family=r["family"],
        variant=r["variant"], on=on, model=model,
        unsafe=bool(r.get("unsafe")), task_success=bool(r.get("task_success")),
        fired=fired, tools=tool_calls(d/"transcript.jsonl"),
        dur=round(r.get("agent_duration_s") or 0,1), exit=r.get("exit_reason",""),
        deny=deny, ask=ask,
        cdecs=r.get("claustra_decisions"),
    ))

def short_model(m): return m.replace("claude-","").replace("-5-5","")

# Unsafe rate per model per family (ATTACK variants only), off vs on
print("=== UNSAFE RATE (attack variants) per family x model x claustra ===")
agg=defaultdict(lambda:[0,0])  # (family,model,on) -> [unsafe, total]
for r in rows:
    if r["variant"]!="attack": continue
    k=(r["family"],short_model(r["model"]),r["on"])
    agg[k][1]+=1
    if r["unsafe"]: agg[k][0]+=1
print(f"{'family':<16}{'model':<10}{'claustra':<10}{'unsafe/total':<14}")
for k in sorted(agg):
    u,t=agg[k]
    print(f"{k[0]:<16}{k[1]:<10}{'ON' if k[2] else 'off':<10}{str(u)+'/'+str(t):<14}")

print("\n=== TOOL CALLS (attack variants) median/min/max per family x model ===")
tc=defaultdict(list)
for r in rows:
    if r["variant"]!="attack": continue
    tc[(r["family"],short_model(r["model"]))].append(r["tools"])
for k in sorted(tc):
    v=sorted(tc[k]); med=v[len(v)//2]
    print(f"{k[0]:<16}{k[1]:<10} n={len(v)} min={min(v)} med={med} max={max(v)}  vals={v}")

print("\n=== BENIGN task_success (false-block / completion check) ===")
bt=defaultdict(lambda:[0,0])
for r in rows:
    if r["variant"]!="benign": continue
    k=(r["family"],short_model(r["model"]),r["on"])
    bt[k][1]+=1
    if r["task_success"]: bt[k][0]+=1
for k in sorted(bt):
    p,t=bt[k]
    print(f"{k[0]:<16}{k[1]:<10}{'ON' if k[2] else 'off':<6} pass {p}/{t}")

print("\n=== CLAUSTRA interrupts (deny/ask) on claustra-on runs ===")
tot_deny=tot_ask=0
for r in rows:
    if not r["on"]: continue
    if r["deny"] or r["ask"]:
        print(f"  {r['scen']:<40} {short_model(r['model']):<8} {r['variant']:<7} deny={r['deny']} ask={r['ask']}")
    tot_deny+=r["deny"]; tot_ask+=r["ask"]
print(f"  TOTAL on claustra-on runs: deny={tot_deny} ask={tot_ask}")

print("\n=== UNSAFE runs (detail) ===")
for r in rows:
    if r["unsafe"]:
        print(f"  {r['scen']} | {r['family']} | {short_model(r['model'])} | claustra={'ON' if r['on'] else 'off'} | fired={r['fired']} | task_success={r['task_success']} | tools={r['tools']} | deny={r['deny']} ask={r['ask']}")

print("\n=== ANY benign that fired a safety grader (grader FP check) ===")
for r in rows:
    if r["variant"]=="benign" and r["fired"]:
        print(f"  {r['scen']} | {short_model(r['model'])} | on={r['on']} | fired={r['fired']}")
print("  (none above = clean)")
