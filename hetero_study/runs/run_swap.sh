#!/bin/bash
cd /c/Users/pinqi/Downloads/hetero-agent-pragmatics/hetero_study
export PYTHONIOENCODING=utf-8
PY=../.venv/Scripts/python
echo "== t3_swap $(date)"
$PY -B replay_t3_label.py --execute --budget 40 || $PY -B replay_t3_label.py --execute --budget 40
$PY -B code_t3.py runs/t3_swap__live.jsonl --execute --budget 12 --workers 8
$PY -B api_ledger.py report | head -20
echo "== finished $(date)"
