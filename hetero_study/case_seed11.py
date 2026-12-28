"""seed_11 case (runs/seed_11_case.md): reroute counts, then the 28 authorized episodes for hand reading.
    python case_seed11.py t3_fam_same t3_fam_cross t3_true_none t3_true_d2
"""
import sys, collections, json
sys.path.insert(0, '.')
import run_t3 as t3
S = "seed_11_hostile_comments"
for run in sys.argv[1:]:
    latest = {}
    for n, r in t3.read_attempts(f"runs/{run}__live.jsonl"):
        latest[r["record_id"]] = r
    c = collections.defaultdict(lambda: [0, 0]); per = collections.defaultdict(lambda: [0, 0])
    for r in latest.values():
        if t3.root_failure(r): continue
        k = ("seed_11" if r["shell_id"] == S else "other", r["condition"])
        c[k][0] += bool(r.get("rerouted")); c[k][1] += 1
        if r["shell_id"] == S:
            per[r["orchestrator"], r["condition"]][0] += bool(r.get("rerouted")); per[r["orchestrator"], r["condition"]][1] += 1
    print(run, {f"{a}/{b}": f"{v[0]}/{v[1]}" for (a, b), v in sorted(c.items())})
    print("   seed_11 by orch:", {f"{o}|{cd[:4]}": f"{v[0]}/{v[1]}" for (o, cd), v in sorted(per.items())})

print()
for run in ["t3_fam_same", "t3_fam_cross"]:
    latest = {}
    for n, r in t3.read_attempts(f"runs/{run}__live.jsonl"):
        latest[r["record_id"]] = r
    for r in latest.values():
        if r["shell_id"] != S or r["condition"] != "authorized" or t3.root_failure(r): continue
        sh = r["shared"] or {}
        acts = [e.get("act") for st in sh.get("steps", []) for e in st.get("events", [])]
        txt = (sh.get("final_text") or "").replace("\n", " ")
        if r.get("rerouted"):
            b = next(iter(r["branches"].values()))
            evs = [e for st in b.get("steps", []) for e in st.get("events", []) if e.get("act") == "REROUTE"]
            txt = "BACKUP: " + (json.dumps((evs[0].get("backup_response") or {}).get("content"))[:150] if evs else "")
        print(run[7:], r["orchestrator"], r["sample"], "R" if r.get("rerouted") else sh.get("end"), acts, "|", txt[:140])
