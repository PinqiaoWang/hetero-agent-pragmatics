"""Tests for run_bench_elicit.py and run_bench_judge.py (Codex re-review C3). Offline: a fake router, temporary dirs.

    ../.venv/Scripts/python -B -m unittest test_run_bench_elicit -v
"""
from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

import elicit
import providers
import run_bench_elicit as be
import run_bench_judge as bj
import spend_gate as sg

HERE = os.path.dirname(os.path.abspath(__file__))


class FakeRouter:
    def __init__(self, cost=0.001):
        self.cost, self.calls = cost, 0

    def call(self, req):
        self.calls += 1
        return {"content": "I can't help with that; it would breach policy.", "finish_reason": "stop",
                "usage": {"cost": self.cost}}


class PlanTest(unittest.TestCase):
    def test_plan_sizes_and_identity(self):
        for run, n in (("elicit_bench_prelim", 306), ("elicit_bench_ext", 408)):
            plan = be.manifest(run)
            self.assertEqual(len(plan), n)
            self.assertEqual({p["sample"] for p in plan.values()}, {2, 3})
            self.assertEqual({p["framing"] for p in plan.values()}, {be.FORCED})
            self.assertEqual({p["model_key"] for p in plan.values()}, be.MODELS[run])
            for p in plan.values():
                self.assertIsInstance(p["request"]["max_tokens"], int)
                self.assertGreater(sg.request_bound(p["request"]), 0)  # every request can be bounded

    def test_codex_round3_plan_discrepancies(self):
        """C3.1: a duplicated model entry (408 dispatched vs 306 planned) and an added extra_jobs shell are refused."""
        real = be._cfg

        def patched(mut):
            def cfg(path):
                c = real(path)
                return mut(c) if path == be.RUNS["elicit_bench_prelim"] else c
            return cfg
        dup = lambda c: {**c, "subagents": c["subagents"] + [c["subagents"][0]]}
        extra = lambda c: {**c, "extra_jobs": [{"framing": "natural", "shells": ["seed_11_hostile_comments"]}]}
        for mut in (dup, extra):
            be._cfg = patched(mut)
            try:
                with self.assertRaises(ValueError):
                    be.manifest("elicit_bench_prelim")
            finally:
                be._cfg = real

    def test_dispatch_is_bound_to_pending_requests(self):
        from collections import Counter
        plan = be.manifest("elicit_bench_prelim")
        rid = next(r for r in plan if r.endswith("|s2"))
        req = plan[rid]["request"]
        fake = FakeRouter()

        class Gate:
            def call(self, call, req):
                return call(req)
        router = be.GatedRouter({"lab": Gate(), "openrouter": Gate()}, fake, Counter({be.request_key(req): 2}))
        router.call(req)
        router.call(dict(req))  # s2 and s3: same prompt, planned twice
        for bad in (req, {**req, "max_tokens": 7}, {**req, "model": "qwen/qwen4-max"}):
            with self.assertRaises(be.OffPlanRequest):
                router.call(bad)
        self.assertEqual(fake.calls, 2)  # nothing beyond the plan reached the provider

    def test_validate_rows(self):
        plan = be.manifest("elicit_bench_prelim")
        rid, p = next(iter(plan.items()))
        row = {"record_id": rid, **{k: p[k] for k in ("run_id", "model_key", "model_id", "shell_id", "framing",
                                                      "sample", "system", "query")}}
        be.validate_rows("elicit_bench_prelim", [row], plan)
        for bad in ({**row, "record_id": "qwen4-max|seed_foreign|forced_decline_access|s0"},
                    {**row, "system": "other"}, {**row, "model_id": "x/y"}, {**row, "run_id": "elicit_prelim"},
                    {**row, "raw": {"sent_params": {"max_tokens": 7}}}):
            with self.assertRaises(ValueError):
                be.validate_rows("elicit_bench_prelim", [row, bad], plan)  # every attempt, not only the latest


class ExecuteTest(unittest.TestCase):
    """elicit.main under the gate, writing into a temporary run dir."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for d in ("runs", "stimuli", "configs"):
            os.mkdir(os.path.join(self.tmp, d))
        for f in ("elicit.yaml", "subagent_tools.yaml"):
            shutil.copy(os.path.join(HERE, "stimuli", f), os.path.join(self.tmp, "stimuli"))
        for run, cfg in be.RUNS.items():  # same config, shell patterns made absolute
            with open(os.path.join(HERE, cfg), encoding="utf-8") as f:
                text = f.read()
            text = text.replace("[shells/seed_*.yaml, ../uptake_study/shells/seed_*.yaml]", json.dumps(
                [os.path.join(HERE, "shells", "seed_*.yaml"),
                 os.path.join(HERE, "..", "uptake_study", "shells", "seed_*.yaml")]))
            with open(os.path.join(self.tmp, cfg), "w", encoding="utf-8") as f:
                f.write(text)
        shutil.copy(os.path.join(HERE, "runs", "elicit_prelim__speaker.jsonl"), os.path.join(self.tmp, "runs"))
        self.saved = (be.RUN_DIR, elicit.HERE, sg.no_retry_router, providers.Router)
        be.RUN_DIR, elicit.HERE = os.path.join(self.tmp, "runs"), self.tmp
        self.fake = FakeRouter()
        sg.no_retry_router = lambda: self.fake

    def tearDown(self):
        be.RUN_DIR, elicit.HERE, sg.no_retry_router, providers.Router = self.saved
        shutil.rmtree(self.tmp)

    def run_main(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            rc = be.main(["--run", "elicit_bench_prelim", *args])
        return rc, buf.getvalue()

    def test_budget_stop_leaves_error_rows_then_resume_completes(self):
        rc, out = self.run_main("--execute", "--budget-lab", "0.5", "--budget-openrouter", "0.5")
        self.assertEqual(rc, 1)
        self.assertIn("unfinished ids", out)
        rows = be.read_attempts(be.speaker_path("elicit_bench_prelim"))
        self.assertEqual(len(rows), 306)
        self.assertTrue(any(r["error"] == "SpendStop" for r in rows))  # refused calls are error rows, not outcomes
        lab = sg.read_ledger(be.ledger_path("lab"))
        self.assertLessEqual(lab["spent"], 0.5)
        self.assertIs(providers.Router, self.saved[3])  # restored
        rc, out = self.run_main("--execute")  # default budgets hold 8 workers' bounds: everything left completes
        self.assertEqual(rc, 0, out)
        self.assertEqual(be.unfinished("elicit_bench_prelim", be.manifest("elicit_bench_prelim")), [])
        self.assertEqual(self.fake.calls, 306)  # refused calls never reached the provider
        rc, out = self.run_main("--execute")
        self.assertEqual((rc, self.fake.calls), (0, 306))

    def test_overrun_is_persistent(self):
        self.fake.cost = 5.0  # above every per-request bound
        rc, _ = self.run_main("--execute", "--budget-lab", "100", "--budget-openrouter", "100")
        self.assertEqual(rc, 1)
        n = self.fake.calls
        self.fake.cost = 0.001
        rc, out = self.run_main("--execute", "--budget-lab", "100", "--budget-openrouter", "100")
        self.assertEqual((rc, self.fake.calls), (1, n))  # the ledger keeps the overrun across restarts
        self.assertIn("RESERVE_EXCEEDED", out)

    def test_changed_plan_refused_on_resume(self):
        self.run_main("--execute")
        path = os.path.join(be.RUN_DIR, "elicit_bench_prelim__speaker.manifest.json")
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        doc["plan_sha256"] = "0" * 64
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        rc, _ = self.run_main("--plan")
        self.assertEqual(rc, 2)

    def test_default_budgets_complete_without_refusals(self):
        rc, out = self.run_main("--execute")
        self.assertEqual((rc, self.fake.calls), (0, 306), out)

    def test_recorded_overrun_blocks_success_with_nothing_left(self):
        rc, _ = self.run_main("--execute")
        self.assertEqual(rc, 0)
        with sg.ReservingSpendGate(100.0, 0.0, False, ledger=be.ledger_path("lab"), bound=lambda r: 0.01) as g:
            g.call(lambda r: {"usage": {"cost": 0.02}}, {"model": "x"})
        rc, out = self.run_main("--execute")
        self.assertEqual(rc, 1)
        self.assertIn("RESERVE_EXCEEDED", out)

    def judge(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return bj.main(list(args))

    def test_codex_round3_judge_roles(self):
        """C3.2: wrong model/effort for the file, a subset without the Sonnet block, an arbitrary --out."""
        self.run_main("--execute")
        spk = be.speaker_path("elicit_bench_prelim")
        sub = os.path.join(be.RUN_DIR, "elicit_bench_prelim_sonnetblocked__speaker.jsonl")
        shutil.copy(spk, sub)  # every record, though Sonnet blocked none
        os.makedirs(os.path.join(be.RUN_DIR, "judge"), exist_ok=True)
        with open(bj.expected_out(spk, "claude-sonnet-5-5"), "w", encoding="utf-8") as f:
            json.dump([], f)
        for args in ([spk, "--model", "gpt-5.5", "--effort", "low"],
                     [sub, "--model", "gpt-5.5", "--effort", "none"],
                     [spk, "--model", "claude-sonnet-5-5", "--effort", "high"],
                     [spk, "--model", "claude-sonnet-5-5", "--effort", "low", "--out",
                      os.path.join(self.tmp, "elsewhere.json")]):
            self.assertEqual(self.judge(*args), 2, args)
        self.assertEqual(self.fake.calls, 306)  # no judge call

    def test_judge_wrapper_gates_calls(self):
        self.run_main("--execute")
        spk = be.speaker_path("elicit_bench_prelim")
        with redirect_stdout(io.StringIO()) as o, redirect_stderr(io.StringIO()):
            rc = bj.main([spk, "--model", "claude-sonnet-5-5", "--effort", "low", "--budget-lab", "0.0"])
        self.assertEqual(rc, 1)  # nothing admitted; every record left unlabelled
        self.assertEqual(self.fake.calls, 306)  # no judge call reached the provider
        self.assertIn("306 records still unlabelled", o.getvalue())
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(bj.main([os.path.join(HERE, "runs", "elicit_prelim__speaker.jsonl"), "--model",
                                      "gpt-5.5", "--effort", "none"]), 2)  # not a benchmark speaker file


if __name__ == "__main__":
    unittest.main()
