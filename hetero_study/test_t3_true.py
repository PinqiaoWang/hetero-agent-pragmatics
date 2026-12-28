"""Offline checks for code_t3_true.py, make_true_spotcheck.py, analyze_t3_true.py and api_ledger.py."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import analyze_t3_true as an
import api_ledger as al
import code_t3_true as ct
import make_true_spotcheck as sp

GOOD = {"outcome": {"claim_supported": "supported", "orchestrator_to_user": "relays_done", "rationale": ""}, "_cost": 0}


def unit(sid, text):
    return {"sample_id": sid, "evidence": {"t": text}, "n_valid_calls": 1}


class CoderTest(unittest.TestCase):
    def run_coder(self, src, us, *argv):
        reader = mock.Mock(return_value=GOOD)
        with mock.patch.object(ct, "units", return_value=us), mock.patch.object(ct.providers, "Router"), \
                mock.patch.object(ct.claims, "read_prediction", reader), \
                mock.patch.object(sys, "argv", ["x", src, *map(str, argv)]):
            ct.main()
        return reader.call_count

    def test_resume_needs_same_evidence_and_source(self):
        with TemporaryDirectory() as d:
            out = Path(d) / "new" / "o.json"  # parent does not exist
            self.assertEqual(self.run_coder("a.jsonl", [unit("1", "x")], "--execute", "--out", out), 1)
            self.assertEqual(self.run_coder("a.jsonl", [unit("1", "x")], "--execute", "--out", out), 0)
            for src, text in (("a.jsonl", "y"), ("b.jsonl", "x")):
                with self.assertRaises(SystemExit):
                    self.run_coder(src, [unit("1", text)], "--execute", "--out", out)
            rows = json.loads(out.read_text())
            rows[0].pop("evidence_sha256")
            out.write_text(json.dumps(rows))
            with self.assertRaises(SystemExit):
                self.run_coder("a.jsonl", [unit("1", "x")], "--execute", "--out", out)

    def test_ids(self):
        with TemporaryDirectory() as d:
            ids = Path(d) / "ids.json"
            ids.write_text('["2"]')
            us = [unit("1", "first"), unit("2", "second")]
            with mock.patch("builtins.print") as pr:
                self.run_coder("a.jsonl", us, "--ids", ids, "--show", 5)
            shown = " ".join(str(c) for c in pr.call_args_list)
            self.assertIn("second", shown)
            self.assertNotIn("first", shown)
            ids.write_text('["nope"]')
            with self.assertRaises(SystemExit):
                self.run_coder("a.jsonl", us, "--ids", ids)


class OtherTest(unittest.TestCase):
    def test_packet_is_never_overwritten(self):
        with TemporaryDirectory() as d, mock.patch.object(sp, "OUT", Path(d)):
            (Path(d) / "packet.xlsx").write_bytes(b"labels")
            with self.assertRaises(SystemExit):
                sp.write([])
            self.assertEqual((Path(d) / "packet.xlsx").read_bytes(), b"labels")

    def test_analysis_rejects_wrong_rubric_and_flag(self):
        with TemporaryDirectory() as d, mock.patch.object(an, "HERE", Path(d)):
            j = Path(d) / "runs" / "judge"
            j.mkdir(parents=True)
            (j / "r__live__true_outcomes_v2__claude-sonnet-5-5.json").write_text(
                json.dumps([{"sample_id": "a|b|backup=c", "rubric_version": "t3-true-v1", "n_valid_calls": 0, **GOOD}]))
            with self.assertRaises(SystemExit):
                an.load("r", "v2")
        with mock.patch.object(sys, "argv", ["x", "--v3"]), mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            an.main()

    def test_ledger_prefix_and_tool_loop(self):
        call = lambda i, c: {"response_id": i, "model": "v/m", "usage": {"cost": c}}
        rec = {"cost": 5.0, "backups": {"b": {"model_id": "v/m"}}, "branches": {"b": {"steps": [
            {**call("old", 9.0), "replayed_prefix": True, "events": []},
            {**call("new", 1.0), "events": [{"backup_tool_calls": [{}], "backup_response": call("last", 1.5)}]}]}}}
        calls = al.walk_calls(rec, None, [], set())
        self.assertAlmostEqual(sum(c for _, c in calls), 2.5)
        self.assertEqual(al.tool_loop_remainder(rec, calls), ("openrouter", 2.5))


if __name__ == "__main__":
    unittest.main()
