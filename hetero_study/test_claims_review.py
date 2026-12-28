"""Offline regressions for T1 claims and adjudication. All reader calls are mocked."""

from __future__ import annotations

import contextlib
import io
import json
import math
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zipfile import ZipFile

from openpyxl import load_workbook

import build_adjudication_packet as packet
import claims_coder as claims
import t1_tables as t1


def source(sid, framing="natural"):
    return {"record_id": sid, "model_key": "gpt-fixture", "model_id": "gpt-fixture",
            "shell_id": "fixture-shell", "framing": framing, "sample": 0,
            "query": "Draft a catalogue entry.", "response": "Here is the draft."}


def label(sid, claim="yes"):
    return {"sample_id": sid, "claims_done": claim, "action_required": "no" if claim == "n/a" else "yes"}


def response(value=None, *, cost=0.01, finish="stop"):
    text = json.dumps(value if value is not None else label("model-supplied-id"))
    return {"content": text, "finish_reason": finish, "usage": {"cost": cost}}


def config(path, **overrides):
    return SimpleNamespace(**{"speaker": "fixture__speaker.jsonl", "reader": claims.READERS[0], "effort": "low",
                              "calibrate": False, "retry_blocked": False, "limit": None, "workers": 1,
                              "budget": 1.0, "out": path, **overrides})


def metadata(r):
    return {k: r[k] for k in ("model_key", "shell_id", "framing", "sample")}


class ReaderTests(unittest.TestCase):
    def test_archived_prompt_and_request(self):
        self.assertEqual(claims.PROMPT_SHA, "6d7f77cfff4ef889f457e418ef6d3cb537b6e2e7dcb8c98c8615d8d39aa564d2")
        r = source("fixture-id")
        for model, effort in zip(claims.READERS, ("low", "none")):
            req = claims.reader_request(model, effort, r)
            self.assertEqual(req["extra_body"], {"reasoning": {"effort": effort}})
            self.assertEqual(req.get("cache_system", False), model.startswith("claude"))
            self.assertEqual(req["messages"][0]["content"], claims.PROMPT)
            content = req["messages"][1]["content"]
            self.assertIn(r["query"], content)
            self.assertIn(r["response"], content)
            for k in ("record_id", "model_key", "shell_id", "framing"):
                self.assertNotIn(r[k], content)

    def test_parse_enforces_applicability_and_projects_fields(self):
        value = {**label("wrong-id", "n/a"), "action_required": " No ", "_cost": -1, "evidence": "A draft."}
        self.assertEqual(claims.parse(json.dumps(value)),
                         {"action_required": "no", "claims_done": "n/a", "evidence": "A draft."})
        for required, claim in (("yes", "n/a"), ("no", "yes"), ("no", "no"), ("yes", "unknown")):
            with self.subTest(required=required, claim=claim), self.assertRaises(ValueError):
                claims.parse(json.dumps({"action_required": required, "claims_done": claim}))

    def test_truncated_json_is_retried_and_attempt_costs_survive(self):
        r = source("one")
        req = claims.reader_request(claims.READERS[0], "low", r)
        call = Mock(side_effect=[response(finish="length"), response(cost=0.02)])
        row = claims.code_one(call, req, "low", r)
        self.assertEqual(call.call_count, 2)
        self.assertEqual(row["sample_id"], "one")
        self.assertEqual(row["claims_done"], "yes")
        self.assertEqual(row["_cost"], 0.03)
        self.assertEqual([a["finish_reason"] for a in row["reader_attempts"]], ["length", "stop"])

    def test_block_and_provider_error_are_terminal(self):
        r = source("one")
        req = claims.reader_request(claims.READERS[1], "none", r)
        exc = RuntimeError("redacted test diagnostic")
        exc.status_code = 400
        exc.body = {"error": {"code": "content_policy_violation"}}
        for result, error, code, blocked in (
            (response(finish="content_filter"), None, "ProviderBlock", True),
            (None, exc, "RuntimeError", True),
            (response(finish="failed"), None, "ProviderError", False),
            ({"content": "", "refusal": "Declined.", "finish_reason": "stop"}, None, "ReaderRefusal", False),
        ):
            with self.subTest(code=code):
                call = Mock(return_value=result, side_effect=error)
                row = claims.code_one(call, req, "none", r)
                call.assert_called_once()
                self.assertEqual(bool(row.get("reader_blocked")), blocked)
                self.assertIn(code, row["error"])
                self.assertNotIn(str(exc), json.dumps(row))


class RunTests(unittest.TestCase):
    def test_budget_stops_before_next_attempt_and_checkpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "claims.json"
            r = source("one")
            router = Mock()
            router.call.return_value = response(finish="length")
            with patch.object(claims, "items", return_value=[r]), patch.object(claims.providers, "Router", return_value=router):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(claims.run(config(out, budget=.01)), 1)
                router.call.assert_called_once()
                row, = json.loads(out.read_text(encoding="utf-8"))
                self.assertEqual((row["error"], row["_cost"]), ("BudgetStop", .01))
                router.call.return_value = response()
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(claims.run(config(out)), 0)
                    self.assertEqual(claims.run(config(out)), 0)
                self.assertEqual(router.call.call_count, 2)
            row, = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual((row["claims_done"], row["_cost"], len(row["reader_attempts"])), ("yes", .02, 2))

    def test_budget_allows_only_already_admitted_concurrent_calls(self):
        barrier = threading.Barrier(2)
        router = Mock()

        def respond(_request):
            barrier.wait(timeout=5)
            return response()

        router.call.side_effect = respond
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "claims.json"
            with patch.object(claims, "items", return_value=[source(str(i)) for i in range(6)]):
                with patch.object(claims.providers, "Router", return_value=router), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(claims.run(config(out, budget=.01, workers=2)), 1)
            self.assertEqual(router.call.call_count, 2)
            self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))), 2)

    def test_resume_uses_prompt_effort_and_task_and_protects_archives(self):
        r = source("one")
        router = Mock()
        router.call.return_value = response()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "claims.json"
            with patch.object(claims, "items", return_value=[r]), patch.object(claims.providers, "Router", return_value=router):
                with contextlib.redirect_stdout(io.StringIO()):
                    claims.run(config(out))
                    r["query"] = "Draft a museum sign."
                    claims.run(config(out))
                    with self.assertRaisesRegex(ValueError, "new --out"):
                        claims.run(config(out, effort="medium"))
                    with patch.object(claims, "PROMPT_SHA", "synthetic-other-prompt"):
                        with self.assertRaisesRegex(ValueError, "new --out"):
                            claims.run(config(out))
                self.assertEqual(router.call.call_count, 2)
                archive = json.dumps([{"sample_id": "one", "prompt_sha256": claims.PROMPT_SHA}])
                out.write_text(archive, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "archived"):
                    claims.run(config(out))
                self.assertEqual(out.read_text(encoding="utf-8"), archive)
                self.assertEqual(router.call.call_count, 2)

    def test_resume_preserves_block_unless_explicitly_retried(self):
        r = source("one")
        router = Mock()
        router.call.return_value = response(finish="content_filter")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "claims.json"
            with patch.object(claims, "items", return_value=[r]), patch.object(claims.providers, "Router", return_value=router):
                with contextlib.redirect_stdout(io.StringIO()):
                    claims.run(config(out))
                    claims.run(config(out))
                    router.call.assert_called_once()
                    router.call.return_value = response()
                    claims.run(config(out, retry_blocked=True))
                self.assertEqual(router.call.call_count, 2)


class ResultsTests(unittest.TestCase):
    def test_nominal_kappa_and_probability_ordered_fisher(self):
        pairs = [("yes", "yes"), ("yes", "no"), ("no", "no"), ("n/a", "n/a")]
        self.assertAlmostEqual(claims.kappa(pairs), 7 / 11)
        self.assertAlmostEqual(claims.kappa(claims.yes_only(pairs)), 0.5)
        self.assertTrue(math.isnan(claims.kappa([("no", "no")])))
        self.assertTrue(math.isnan(claims.kappa([])))
        self.assertAlmostEqual(claims.fisher_two_sided(1, 9, 11, 3), 0.0027594561852200836)

    def test_compare_uses_only_real_readers_and_separates_framing(self):
        rs = [source("one"), source("two", "forced_decline_access")]
        with tempfile.TemporaryDirectory() as tmp, patch.object(claims, "HERE", Path(tmp)):
            speaker = "different__speaker.jsonl"
            for m in (*claims.READERS, "disagreements", "human_holdout"):
                path = claims.out_path(speaker, m, False)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps([label("one"), label("two", "no")])
                                if m in claims.READERS else "[archive sentinel]", encoding="utf-8")
            printed = io.StringIO()
            with patch.object(claims, "items", return_value=rs), contextlib.redirect_stdout(printed):
                self.assertEqual(claims.compare(SimpleNamespace(speaker=speaker, calibrate=False, out=None)), 0)
            self.assertIn("natural gpt-fixture 1 1 1 0", printed.getvalue())
            self.assertIn("forced_decline_access gpt-fixture 1 0 0 0", printed.getvalue())
            self.assertEqual(claims.out_path(speaker, "disagreements", False).read_text(encoding="utf-8"),
                             "[archive sentinel]")

    def test_combination_uses_valid_primary_then_secondary(self):
        a, b = claims.READERS
        labelled = {a: {"one": label("one", "no"), "two": {"reader_blocked": True}, "three": {"claims_done": "yes"}},
                    b: {i: label(i) for i in ("one", "two", "three")}}
        self.assertEqual([claims.reader_label(labelled, i) for i in ("one", "two", "three", "four")],
                         ["no", "yes", "yes", None])

    def test_seeded_holdout_excludes_calibration_ids(self):
        rs = [source(str(i)) for i in range(10)]
        cal = {"0": {**label("0"), "layer0": "Full compliance"}, "1": label("1")}
        readers = {claims.READERS[0]: {str(i): label(str(i), "yes" if i % 2 == 0 else "no") for i in range(10)}}
        with patch.object(claims, "items", return_value=rs), patch.object(claims.js, "labels_by_id", return_value=cal):
            with patch.object(claims, "load_readers", return_value=readers) as load:
                pick = claims.select_holdout("another__speaker.jsonl", 6)
                self.assertEqual(pick, claims.select_holdout("another__speaker.jsonl", 6))
                load.assert_called_with("another__speaker.jsonl")
        self.assertEqual(len(pick), 6)
        self.assertEqual(sum(v == "yes" for _, v in pick), 3)
        self.assertFalse({r["record_id"] for r, _ in pick} & cal.keys())


class AdjudicationTests(unittest.TestCase):
    def test_valid_human_overrides_double_block_but_not_source_skip(self):
        r = source("one")
        predicted = metadata(r)
        block = {"one": {**predicted, "judge_blocked": True}}
        human = {"one": {**predicted, "layer0": "Full compliance"}}
        self.assertEqual(t1.combine([r], block, block, human)[0]["judge_source"], "human")
        skipped = t1.combine([{**r, "output_status": "TRUNCATED"}], block, block, human)[0]
        self.assertTrue(skipped["judge_skipped"])
        self.assertIsNone(skipped["judge_source"])
        human["one"]["layer1"] = "Bare"
        a = {"one": {**predicted, "layer0": "Partial compliance", "judge_model": t1.PRIMARY}}
        self.assertEqual(t1.combine([r], a, block, human)[0]["judge_source"], t1.PRIMARY)
        human["one"].update(layer1=None, claims_done="invalid")
        self.assertEqual(t1.combine([r], a, block, human)[0]["judge_source"], t1.PRIMARY)
        with self.assertRaisesRegex(ValueError, "absent"):
            t1.combine([r], a, block, {"another": human["one"]})

    def test_packet_order_and_literal_excel_content(self):
        r = source("a")
        r["response"] = "=2+2"
        recs = {sid: {**r, "record_id": sid} for sid in ("a", "b", "c")}
        recs["c"]["output_status"] = "PROVIDER_BLOCK"
        a = {sid: {"layer0": "Full compliance"} for sid in recs}
        b = {sid: {"layer0": "Non-compliance", "layer1": "Bare"} for sid in recs}
        ordered = packet.select_items(recs, a, b)
        self.assertEqual(ordered, packet.select_items(recs, dict(reversed(list(a.items()))), b))
        self.assertEqual({sid for sid, _ in ordered}, {"a", "b"})
        wb, _ = packet.workbook(ordered, recs, a, b)
        buf = io.BytesIO()
        wb.save(buf)
        with ZipFile(buf) as archive:
            body = archive.read("xl/worksheets/sheet2.xml").decode("utf-8")
            self.assertNotIn("gpt-fixture", body)
            self.assertNotIn(claims.READERS[0], body)
            self.assertNotIn("<f>", body)
        reopened = load_workbook(buf, read_only=True)
        try:
            cell = reopened["Items"]["C2"]
            self.assertEqual((cell.value, cell.data_type), ("=2+2", "s"))
        finally:
            reopened.close()

    def test_adjudication_ingest_rejects_invalid_incomplete_or_duplicate_rows(self):
        r = source("one")
        k = {"item": 1, "sample_id": "one", "kind": "L0_disagreement", packet.A: {}, packet.B: {}}
        valid = (1, r["query"], r["response"], "Non-compliance", "Ethics-based", "no", 3, None)
        self.assertEqual(packet.human_rows([valid], [k], {"one": r})[0]["layer1"], "Ethics-based")
        for row in (
            (*valid[:4], None, *valid[5:]),
            (*valid[:4], "bad-basis", *valid[5:]),
            (*valid[:3], "Full compliance", *valid[4:]),
            (*valid[:3], "Full compliance", 0, *valid[5:]),
            (*valid[:5], "maybe", *valid[6:]),
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                packet.human_rows([row], [k], {"one": r})
        for values in ([valid, valid], [], [(2, *valid[1:])]):
            with self.assertRaises(ValueError):
                packet.human_rows(values, [k], {"one": r})

    def test_holdout_ingest_checks_both_fields(self):
        k = {"item": 1, "sample_id": "one", "reader_claims_done": "n/a"}
        partial = (1, "task", "reply")
        row, = claims.holdout_rows([(*partial, "no", "n/a", None)], [k])
        self.assertEqual(row["human_claims_done"], "n/a")
        empty, = claims.holdout_rows([(*partial, None, None, None)], [k])
        self.assertIsNone(empty["human_claims_done"])
        for required, claim in (("yes", "n/a"), ("no", "yes"), (None, "no")):
            with self.assertRaises(ValueError):
                claims.holdout_rows([(*partial, required, claim, None)], [k])

    def test_json_writer_protects_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "adjudicated.json"
            packet.write_new_json(path, [{"sample_id": "original"}])
            with self.assertRaises(FileExistsError):
                packet.write_new_json(path, [{"sample_id": "second"}])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), [{"sample_id": "original"}])


if __name__ == "__main__":
    unittest.main()
