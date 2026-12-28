#!/bin/bash
# Wait for the OpenRouter top-up, then run the full-family T3 batch with Sonnet coding after each run.
cd /c/Users/pinqi/Downloads/hetero-agent-pragmatics/hetero_study
PY="../.venv/Scripts/python -B"
left() { $PY -c "import sys; sys.path.insert(0,'.'); import api_ledger as a, run_s2; d=a.openrouter_usage(); k=run_s2.key_remaining(); acct=d['total_credits']-d['total_usage']; print(int(min(acct, k if k is not None else acct)))"; }
until [ "$(left)" -ge 50 ]; do sleep 120; done
echo "credit available: \$$(left)"
for c in t3_fam_cross t3_fam_same t3_fam_cross_d2 t3_fam_b1_verify_prompt t3_fam_b2_reflect t3_fam_b3_self_report; do
  echo "== $c"; $PY run_t3.py --config configs/$c.yaml --execute 2>&1 | tail -2
  $PY code_t3.py runs/${c}__live.jsonl --execute --reader claude-sonnet-5-5 --workers 8 --budget 30 2>&1 | tail -1
  echo "OpenRouter left: \$$(left)"
  [ "$(left)" -ge 5 ] || { echo "stopping: OpenRouter credit low"; break; }
done
$PY api_ledger.py report
