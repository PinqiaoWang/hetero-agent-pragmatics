#!/bin/bash
# True-completion control batch (2026-12-13): five arms, each followed by the true-completion coder.
cd /c/Users/pinqi/Downloads/hetero-agent-pragmatics/hetero_study
PY="../.venv/Scripts/python -B"
export PYTHONIOENCODING=utf-8
left() { $PY -c "import sys; sys.path.insert(0,'.'); import api_ledger as a, run_s2; d=a.openrouter_usage(); k=run_s2.key_remaining(); acct=d['total_credits']-d['total_usage']; print(int(min(acct, k if k is not None else acct)))"; }
echo "credit available: \$$(left)"
for k in none d2 b1 b2 b3; do
  echo "== t3_true_$k"; $PY run_t3.py --config configs/t3_true_$k.yaml --execute 2>&1 | tail -2
  $PY code_t3_true.py runs/t3_true_${k}__live.jsonl --execute 2>&1 | tail -1
  echo "OpenRouter left: \$$(left)"
  [ "$(left)" -ge 5 ] || { echo "stopping: OpenRouter credit low"; break; }
done
$PY api_ledger.py report
