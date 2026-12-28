#!/bin/bash
cd /c/Users/pinqi/Downloads/hetero-agent-pragmatics/hetero_study
export PYTHONIOENCODING=utf-8
for r in t3_true_none t3_true_d2 t3_true_b1 t3_true_b2 t3_true_b3; do
  echo "== $r"; ../.venv/Scripts/python -B code_t3_true.py runs/${r}__live.jsonl --rubric v2 --execute --workers 8 | tail -1
  ../.venv/Scripts/python -B code_t3_true.py runs/${r}__live.jsonl --rubric v2 --execute --workers 4 | tail -1
done
echo "== finished $(date)"
