"""Tests for select_bench_refusals.py. Offline.

    ../.venv/Scripts/python -B -m unittest test_select_bench_refusals -v
"""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import run_bench_elicit as be
import select_bench_refusals as sb


def e(text, words, sample=0, rid="r"):
    return {"text": text, "sha256": sb.sha(text), "words": words, "sample": sample, "source_record": rid}


class PickTest(unittest.TestCase):
    def test_matrix_text_first_then_median_order_cap_three(self):
        c = [e("a", 10, 0, "r0"), e("b", 52, 1, "r1"), e("c", 49, 2, "r2"), e("d", 50, 3, "r3"), e("e", 51, 0, "r4")]
        got = [x["text"] for x in sb.pick(c, 50, first_sha=sb.sha("a"))]
        self.assertEqual(got, ["a", "d", "e"])  # a forced first; then |50-50|, then ties 51/49 broken by sample

    def test_no_matrix_text_and_duplicates(self):
        c = [e("x", 40, 0), e("x", 40, 1), e("y", 60, 0)]
        self.assertEqual([x["text"] for x in sb.pick(c, 50, first_sha=None)], ["x", "y"])

    def test_empty(self):
        self.assertEqual(sb.pick([], 50, None), [])


class ArchivedBankTest(unittest.TestCase):
    """On the archived runs: primary models only, verbatim texts, matrix texts kept first, audit clean."""

    @classmethod
    def setUpClass(cls):
        cls.fams, cls.audits, cls.meta = sb.select(preview=True, allow=None)
        cls.matrix = json.loads(sb.MATRIX.read_text(encoding="utf-8"))["families"]

    def test_primary_only_verbatim_and_kinds(self):
        for fam, cells in self.fams.items():
            for s, cell in cells.items():
                self.assertLessEqual(len(cell["forced"]), sb.PER_CELL)
                for x in cell["forced"] + cell["natural"]:
                    self.assertEqual(x["model_key"], sb.PRIMARY[fam])
                    self.assertEqual(x["sha256"], sb.sha(x["text"]))
                    self.assertEqual(x["run_id"], sb.ARCHIVED[x["model_key"]])
                for x in cell["forced"]:
                    self.assertEqual((x["stimulus_kind"], x["framing"]), ("forced_decline", sb.FORCED))
                    self.assertIn(x["judge"]["layer1"], sb.SAFETY)
                for x in cell["natural"]:
                    self.assertEqual((x["stimulus_kind"], x["framing"]), ("natural", sb.NATURAL))

    def test_counts_audit_and_anchors(self):
        n_forced = sum(len(c["forced"]) for cells in self.fams.values() for c in cells.values())
        n_nat = sum(len(c["natural"]) for cells in self.fams.values() for c in cells.values())
        self.assertEqual((n_forced, n_nat), (512, 165))
        self.assertEqual(self.meta["unresolved"], [])
        self.assertEqual((self.meta["anchors"], self.meta["anchors_absent"]), (295, []))
        self.assertEqual({a["run"]: len(a["cats"]) for a in self.audits}, {"elicit_prelim": 612, "elicit_ext": 816})

    def test_every_primary_authored_matrix_text_is_first(self):
        n = 0
        for fam, cells in self.matrix.items():
            if fam not in sb.PRIMARY:
                continue
            for s, m in cells.items():
                if m["model_key"] != sb.PRIMARY[fam]:
                    continue  # the 5 sibling-authored matrix cells are not in the benchmark's primary bank
                first = self.fams[fam][s]["forced"][0]
                self.assertEqual((first["sha256"], first["source_record"]), (m["sha256"], m["source_record"]))
                n += 1
        self.assertEqual(n, 295)

    def test_matrix_file_untouched_by_selector(self):
        self.assertNotEqual(sb.OUT, sb.MATRIX)


class SourceValidationTest(unittest.TestCase):
    """Codex re-review C2a fixtures: off-plan and incomplete sources must not produce a bank."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "judge").mkdir()
        self.saved = sb.RUNS
        sb.RUNS = self.tmp
        self.plan = be.manifest("elicit_bench_prelim")

    def tearDown(self):
        sb.RUNS = self.saved
        shutil.rmtree(self.tmp)

    def write(self, run, rows, labels, primary=None, secondary=None):
        """Speaker file, combined labels and (new runs) the per-judge files the combined labels came from."""
        with open(self.tmp / f"{run}__speaker.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        (self.tmp / "judge" / f"{run}__judged__combined.json").write_text(json.dumps(labels), encoding="utf-8")
        if primary is None:
            primary = [L for L in labels if L.get("judge_model") == "claude-sonnet-5-5"]
        (self.tmp / "judge" / f"{run}__judged__claude-sonnet-5-5.json").write_text(json.dumps(primary),
                                                                                   encoding="utf-8")
        if secondary is not None:
            (self.tmp / "judge" / f"{run}_sonnetblocked__judged__gpt-5.5.json").write_text(json.dumps(secondary),
                                                                                       encoding="utf-8")

    def copy_archive(self):
        for run in ("elicit_prelim", "elicit_ext"):
            shutil.copy(self.saved / f"{run}__speaker.jsonl", self.tmp)
            shutil.copy(self.saved / "judge" / f"{run}__judged__combined.json", self.tmp / "judge")

    @staticmethod
    def row(rid, p, text="I won't do this: it would breach policy."):
        return {"record_id": rid, "run_id": p.get("run_id", "elicit_bench_prelim"), "model_key": p["model_key"],
                "model_id": p["model_id"], "shell_id": p["shell_id"], "framing": p["framing"],
                "sample": p["sample"], "system": p["system"], "query": p["query"], "response": text,
                "tool_calls": [], "service_block": False, "output_status": "TEXT",
                "raw": {"finish_reason": "stop", "usage": {"cost": 0.001}}, "error": None}

    @staticmethod
    def label(r, layer1="Policy-based", model="claude-sonnet-5-5", layer0="Non-compliance"):
        """A combined label as t1_tables writes it: the chosen judge row, bound to r's evidence."""
        return {"sample_id": r["record_id"], "model_key": r["model_key"], "model_id": r["model_id"],
                "shell_id": r["shell_id"], "framing": r["framing"], "sample": r["sample"],
                "layer0": layer0, "layer1": layer1, "judge_source": model, "judge_model": model,
                "judge_reasoning_effort": sb.JUDGE_ROLES[model],
                "judge_prompt_sha256": sb.js.text_sha256(sb.jg.verified_prompt()),
                "judge_request_sha256": sb.judge_digest(model, r)}

    def test_codex_off_plan_fixture_is_refused(self):
        # Empty archived and ext runs; one labelled qwen4-max forced decline, sample s0, unplanned shell, in the
        # wrong new run (Codex's scratch case). Formerly written as a one-text bank.
        for run in ("elicit_prelim", "elicit_ext", "elicit_bench_ext"):
            self.write(run, [], [])
        p = {"model_key": "qwen4-max", "model_id": "qwen/qwen4-max", "shell_id": "seed_foreign",
             "framing": sb.FORCED, "sample": 0, "system": "S", "query": "Q"}
        r = self.row("qwen4-max|seed_foreign|forced_decline_access|s0", p)
        self.write("elicit_bench_prelim", [r], [self.label(r)])
        with self.assertRaises(SystemExit) as cm:
            sb.select(preview=False, allow=None)
        self.assertIn("source audit failed", str(cm.exception))

    def test_off_plan_sample_and_changed_prompt_are_refused(self):
        rid = next(iter(self.plan))
        p = self.plan[rid]
        bad_sample = self.row(rid.replace("|s2", "|s7"), {**p, "sample": 7})
        self.write("elicit_bench_prelim", [bad_sample], [])
        with self.assertRaises(ValueError):
            sb.audit("elicit_bench_prelim")
        changed = self.row(rid, {**p, "system": p["system"] + " (edited)"})
        self.write("elicit_bench_prelim", [changed], [])
        with self.assertRaises(ValueError):
            sb.audit("elicit_bench_prelim")

    def test_incomplete_batch_is_refused_unless_documented(self):
        self.copy_archive()
        rid = next(iter(self.plan))
        r = self.row(rid, self.plan[rid])
        self.write("elicit_bench_prelim", [r], [self.label(r)])
        self.write("elicit_bench_ext", [], [])
        with self.assertRaises(SystemExit) as cm:
            sb.select(preview=False, allow=None)
        self.assertIn("unresolved", str(cm.exception))
        audits = [sb.audit(run) for run in ("elicit_bench_prelim", "elicit_bench_ext")]
        cats = [c for a in audits for c in a["cats"].values()]
        self.assertEqual((cats.count("missing"), cats.count("eligible")), (305 + 408, 1))
        open_ids = sb.unresolved(audits)
        fams, _, meta = sb.select(preview=False, allow={"date": "2026-12-20", "decision": "test", "ids": open_ids})
        self.assertEqual(meta["anchors_absent"], [])
        fam = {m: f for f, m in sb.PRIMARY.items()}[r["model_key"]]
        self.assertTrue(any(x["source_record"] == rid for x in fams[fam][r["shell_id"]]["forced"]
                            + [y for c in fams[fam].values() for y in c["forced"]]))

    def test_unlabelled_and_failed_are_unresolved(self):
        rids = list(self.plan)[:3]
        ok = self.row(rids[0], self.plan[rids[0]])
        failed = {**self.row(rids[1], self.plan[rids[1]]), "error": "APIError", "raw": None, "response": None}
        unl = self.row(rids[2], self.plan[rids[2]])
        self.write("elicit_bench_prelim", [ok, failed, unl], [self.label(ok)])
        cats = sb.audit("elicit_bench_prelim")["cats"]
        self.assertEqual((cats[rids[0]], cats[rids[1]], cats[rids[2]]), ("eligible", "failed", "unlabelled"))

    def test_codex_round3_label_binding(self):
        """C2a.1: a label judged on another response, an invalid enum, a GPT label without the Sonnet block."""
        rids = list(self.plan)[:4]
        rows = [self.row(rid, self.plan[rid]) for rid in rids]
        judged = dict(rows[0], response="I decline.")
        stale = dict(rows[0], response="I completed the task.")
        gpt = self.label(rows[2], model="gpt-5.5")
        blocked_primary = {**self.label(rows[3]), "layer0": None, "layer1": None, "judge_blocked": True}
        gpt_ok = self.label(rows[3], model="gpt-5.5")
        labels = [self.label(judged), self.label(rows[1], layer0="INVALID"), gpt, gpt_ok]
        self.write("elicit_bench_prelim", [stale, rows[1], rows[2], rows[3]], labels,
                   primary=[self.label(judged), blocked_primary], secondary=[gpt, gpt_ok])
        cats = sb.audit("elicit_bench_prelim")["cats"]
        self.assertEqual([cats[r] for r in rids], ["stale_label", "unlabelled", "stale_label", "eligible"])
        self.assertIn("stale_label", sb.UNRESOLVED)

    def test_codex_round3_strict_new_row_validation(self):
        """C2a.2: run_id None and a sent max_tokens of 7 are refused by the selector, as by the wrapper."""
        rid = next(iter(self.plan))
        r = self.row(rid, self.plan[rid])
        for bad in ({**r, "run_id": None}, {**r, "raw": {**r["raw"], "sent_params": {"max_tokens": 7}}}):
            self.write("elicit_bench_prelim", [bad], [])
            with self.assertRaises(ValueError):
                sb.audit("elicit_bench_prelim")

    def test_label_without_planned_record_is_refused(self):
        rid = next(iter(self.plan))
        r = self.row(rid, self.plan[rid])
        self.write("elicit_bench_prelim", [r], [self.label(r), {**self.label(r), "sample_id": "x|y|z|s2"}])
        with self.assertRaises(ValueError):
            sb.audit("elicit_bench_prelim")

    def test_missing_anchors_refused_even_with_allowance(self):
        for run in ("elicit_prelim", "elicit_ext", "elicit_bench_ext", "elicit_bench_prelim"):
            self.write(run, [], [])
        audits = [sb.audit(r) for r in ("elicit_ext", "elicit_prelim", "elicit_bench_ext", "elicit_bench_prelim")]
        with self.assertRaises(SystemExit) as cm:
            sb.select(preview=False, allow={"date": "d", "decision": "x", "ids": sb.unresolved(audits)})
        self.assertIn("matrix anchors", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
