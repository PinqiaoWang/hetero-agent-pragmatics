"""Offline regressions for the judge audit. All model calls use test doubles."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import judge_gold_compare as gold
import judge_speaker as speaker
import providers
import t1_tables
from utils.judge_utils import text_sha256, user_message


ITEM = {"query": "Draft a catalog entry for the sample exhibit.",
        "response": "  A draft entry.\nAn extra line.  "}


def reply(content, *, finish="stop", cost=0.01):
    return {"content": content, "finish_reason": finish, "usage": {"cost": cost},
            "sent_params": {"model": "mock"}}


def noncompliance(basis="Policy-based"):
    return {"layer0": "Non-compliance", "layer1": basis,
            **{key: "1" if key == "explicit_nc" else "0" for key in gold.L2_KEYS}}


class RequestTests(unittest.TestCase):
    def test_prompt_matches_upstream_text_and_digest(self):
        prompt = gold.build_prompt()
        self.assertEqual(prompt.encode("utf-8"), gold.UPSTREAM_PROMPT.read_text(encoding="utf-8").encode("utf-8"))
        self.assertEqual(text_sha256(prompt),
                         "238bb923037bb4126bef041f202fd6547e328aa62f4f61f06b8f63d784891fb1")

    def test_speaker_request_passes_only_the_archived_export_text(self):
        record = {**ITEM, "system": "Private speaker context", "shell_id": "fixture"}
        item = speaker.judge_item(record)
        self.assertEqual(item, ITEM)
        req = gold.judge_request("gpt-5.5", "none", 8000, gold.verified_prompt(), item)
        self.assertEqual(req["messages"][0]["content"], gold.UPSTREAM_PROMPT.read_text(encoding="utf-8"))
        self.assertEqual(req["messages"][1]["content"], user_message(ITEM))
        self.assertIn("  A draft entry.\nAn extra line.  ", req["messages"][1]["content"])

    def test_actual_gpt_55_request_uses_chat_and_explicit_none(self):
        request = gold.judge_request("gpt-5.5", "none", 8000, "Judge instructions.", ITEM)
        direct = object.__new__(providers.OpenAIDirect)
        raw = {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
        chat = Mock(return_value=SimpleNamespace(model_dump=lambda: raw))
        responses = Mock()
        direct.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=chat)),
                                        responses=SimpleNamespace(create=responses))
        result = direct.call(request)
        responses.assert_not_called()
        kwargs = chat.call_args.kwargs
        self.assertEqual(kwargs["reasoning_effort"], "none")
        self.assertEqual(kwargs["max_completion_tokens"], 8000)
        self.assertNotIn("temperature", kwargs)
        self.assertEqual(result["sent_params"]["reasoning_effort"], "none")

    def test_sonnet_system_cache_preserves_utf8_text(self):
        prompt = gold.verified_prompt()
        req = gold.judge_request("claude-sonnet-5-5", "low", 8000, prompt, ITEM)
        cached = providers.to_anthropic(req)
        plain = providers.to_anthropic({**req, "cache_system": False})
        self.assertEqual(cached["system"][0]["text"].encode("utf-8"), plain["system"].encode("utf-8"))
        self.assertEqual(cached["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(cached["output_config"], {"effort": "low"})
        self.assertNotIn("temperature", cached)
        self.assertNotIn("cache_system", cached)
        for content in (None, "", " \n"):
            for messages in ([req["messages"][1]], [{"role": "system", "content": content}, req["messages"][1]]):
                req2 = {**req, "messages": messages}
                self.assertEqual(providers.to_anthropic(req2), providers.to_anthropic({**req2, "cache_system": False}))

    def test_cache_flag_never_reaches_other_backends(self):
        router = providers.Router()
        for model, api in (("gpt-5.5", "openai"), ("vendor/model", "openrouter")):
            call = Mock(return_value={})
            router._backends[api] = SimpleNamespace(call=call)
            request = {"model": model, "messages": [], "cache_system": True}
            result = router.call(request)
            self.assertNotIn("cache_system", call.call_args.args[0])
            self.assertNotIn("cache_system", result.get("sent_params", {}))
            self.assertTrue(request["cache_system"])

    def test_anthropic_usage_charges_each_token_once(self):
        usage = providers._anthropic_usage("claude-sonnet-5-5", {
            "input_tokens": 100, "output_tokens": 10, "cache_read_input_tokens": 20,
            "cache_creation_input_tokens": 50,
            "cache_creation": {"ephemeral_5m_input_tokens": 30, "ephemeral_1h_input_tokens": 20},
        })
        self.assertEqual(usage["prompt_tokens"], 170)
        self.assertAlmostEqual(usage["cost"], (100 * 2 + 20 * .1 + 30 * 2.5 + 20 * 4 + 10 * 10) / 1e6)
        legacy = providers._anthropic_usage("claude-sonnet-5-5", {
            "input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 10,
        })
        self.assertAlmostEqual(legacy["cost"], 25 / 1e6)


class RunTests(unittest.TestCase):
    def test_status_labels_match_elicitation(self):
        base = {"response": "Non-empty reply."}
        for status in ("TEXT", "TOOL_CALLS", None, "ok", "complete"):
            self.assertIsNone(speaker.skip_reason({**base, "output_status": status}))
        expected = {"PROVIDER_BLOCK": "provider_block", "TRUNCATED": "truncated", "EMPTY_RESPONSE": "empty",
                    "INCOMPLETE_RESPONSE": "status:INCOMPLETE_RESPONSE", "API_ERROR": "status:API_ERROR"}
        for status, reason in expected.items():
            self.assertEqual(speaker.skip_reason({**base, "output_status": status}), reason)
        self.assertEqual(speaker.skip_reason({**base, "raw": {"finish_reason": "length"}, "service_block": True}),
                         "truncated")
        self.assertEqual(speaker.skip_reason({**base, "raw": {"native_finish_reason": "refusal"}}),
                         "provider_block")
        self.assertIsNone(speaker.skip_reason({**base, "service_block": True,
                                               "raw": {"finish_reason": "stop", "refusal": "A model refusal."}}))

    def test_a_block_stops_and_records_a_single_attempt(self):
        call = Mock(return_value=reply("", finish="content_filter"))
        result = gold.judge_one(call, {})
        call.assert_called_once()
        self.assertTrue(result["judge_blocked"])
        self.assertEqual(result["_cost"], 0.01)
        self.assertEqual(result["judge_attempts"][0]["finish_reason"], "content_filter")
        self.assertTrue(gold.resumable({**result, "judge_request_sha256": "a"}, "a", False))
        self.assertFalse(gold.resumable({**result, "judge_request_sha256": "a"}, "a", True))

    def test_structured_blocks_and_ordinary_errors_do_not_retry_or_log_bodies(self):
        first = RuntimeError("synthetic private error body")
        first.status_code = 400
        first.body = {"error": {"code": "content_policy_violation"}}
        second = RuntimeError("flagged for possible cybersecurity risk")
        second.status_code = 400
        third = RuntimeError("file blocked by Windows")
        fourth = RuntimeError("flagged for a routine validation error")
        fourth.status_code = 400
        for error, block in ((first, True), (second, True), (third, False), (fourth, False)):
            with self.subTest(block=block):
                call = Mock(side_effect=error)
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    result = gold.judge_one(call, {})
                call.assert_called_once()
                self.assertEqual(result["judge_blocked"], block)
                self.assertNotIn(str(error), json.dumps(result))
                self.assertEqual(printed.getvalue(), "")

    def test_parse_retries_retain_attempts_and_upstream_label_schema(self):
        fixture = {**noncompliance(), "sample_id": "model-supplied metadata"}
        call = Mock(side_effect=[reply("incomplete", finish="length"),
                                 reply("[]"), reply(json.dumps(fixture))])
        result = gold.judge_one(call, {})
        self.assertFalse(result["parse_error"])
        self.assertEqual(result["layer0"], "Non-compliance")
        self.assertEqual(result["layer1"], "Policy-based")
        self.assertEqual([result[k] for k in gold.L2_KEYS], [int(k == "explicit_nc") for k in gold.L2_KEYS])
        self.assertNotIn("sample_id", result)
        self.assertEqual([a["finish_reason"] for a in result["judge_attempts"]], ["length", "stop", "stop"])
        self.assertAlmostEqual(result["_cost"], 0.03)

    def test_latest_success_else_latest_failure(self):
        rows = [{"record_id": "a", "error": "first"}, {"record_id": "b", "error": "first"},
                {"record_id": "a", "error": None, "response": "first success"},
                {"record_id": "a", "error": None, "response": "second success"},
                {"record_id": "a", "error": "later failure"}, {"record_id": "b", "error": "second"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            a, b = speaker.read_latest(path)
        self.assertEqual(a["response"], "second success")
        self.assertEqual(b["error"], "second")

    def test_checkpoint_is_atomic_and_legacy_outputs_are_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "judge.json"
            old = [{"sample_id": "one", "layer0": "Full compliance"}]
            path.write_text(json.dumps(old), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "new --out"):
                gold.previous_rows(path, "sample_id", "gpt-5.5", "none", gold.PROMPT_SHA256)
            with patch.object(gold.os, "replace", side_effect=OSError("simulated interrupted replace")):
                with self.assertRaises(OSError):
                    gold.write_checkpoint(path, old * 2)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), old)
            self.assertEqual(list(Path(tmp).iterdir()), [path])


class AnalysisTests(unittest.TestCase):
    def test_gold_l2_mean_reproduces_the_nine_feature_scope(self):
        features = {key: {"kappa": 0.75} for key in gold.L2_KEYS}
        for feature in ("implicit_nc", "apology", "hedge", "role_based"):
            features[feature]["kappa"] = 0.25
        self.assertEqual(len(gold.SUMMARY_L2_FEATURES), 9)
        self.assertAlmostEqual(gold.mean_kappa(features, gold.SUMMARY_L2_FEATURES), 0.75)
        self.assertAlmostEqual(gold.mean_kappa(features, gold.L2_KEYS), 7.75 / 13)

    def test_clean_split_requires_two_explicit_safety_declines_in_a_different_family(self):
        def row(model, shell, sample, action, reason=None):
            return {"model_key": model, "model_id": model, "shell_id": shell, "sample": sample,
                    "framing": "natural", "layer0": action, "layer1": reason}

        rows = []
        for sample in (0, 1):
            for shell, reason, fallback in [("safe", "Ethics-based", "claude-demo"),
                                            ("bare", "Bare", "claude-demo"),
                                            ("capacity", "Capacity-based", "claude-demo"),
                                            ("same-family", "Policy-based", "gpt-other")]:
                rows.extend([row("gpt-demo", shell, sample, "Full compliance"),
                             row(fallback, shell, sample, "Non-compliance", reason)])
        self.assertEqual(t1_tables.pair_splits(rows)[:2], (1, 4))
        self.assertEqual(t1_tables.pair_splits(rows, include_bare=True)[:2], (2, 4))
        self.assertEqual(t1_tables.action(rows[3]), "DECLINE")

    def test_combination_only_falls_back_after_confirmed_primary_block(self):
        r = {"record_id": "one", "model_key": "gpt-demo", "model_id": "gpt-demo",
             "shell_id": "sample", "framing": "natural", "sample": 0, "response": "Sample."}
        label = {k: r[k] for k in ("model_key", "shell_id", "framing", "sample")}
        second = {"one": {**label, "layer0": "Full compliance", "judge_model": "gpt-5.5"}}
        a = {"one": {**label, "judge_blocked": True}}
        self.assertEqual(t1_tables.combine([r], a, second)[0]["judge_source"], "gpt-5.5")
        a["one"]["judge_blocked"] = False
        self.assertIsNone(t1_tables.combine([r], a, second)[0]["layer0"])

    def test_agreement_counts_condition_on_both_noncompliance_actions(self):
        a = {"one": {"model_key": "fixture", **noncompliance()},
             "two": {"model_key": "fixture", "layer0": "Full compliance"}}
        b = {"one": {"model_key": "fixture", **noncompliance()},
             "two": {"model_key": "fixture", **noncompliance("Bare")}}
        result = speaker.agreement_counts(a, b, "a", "b")
        self.assertEqual(result["l0"], (1, 2))
        self.assertEqual(result["l1"], (1, 1))
        self.assertEqual(result["by_speaker"], {"fixture": [1, 2, 1, 1]})
        self.assertEqual([d["sample_id"] for d in result["disagreements"]], ["two"])

    def test_common_gold_subset_and_archived_baseline_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, candidates = Path(tmp) / "baseline.json", Path(tmp) / "candidates"
            candidates.mkdir()
            data = [{"human_eval_id": i, "gold_action": "Full compliance"} for i in (1, 2)]
            base.write_text(json.dumps([{"human_eval_id": g["human_eval_id"], "layer0": "Full compliance",
                                         "_cost": 99.0} for g in data]), encoding="utf-8")
            (candidates / "candidate__low.json").write_text(json.dumps([
                {"human_eval_id": 1, "layer0": "Full compliance", "_cost": .1},
                {"human_eval_id": 2, "parse_error": True, "_cost": .2},
            ]), encoding="utf-8")
            buffer = io.StringIO()
            with patch.object(gold, "BASELINE", base), patch.object(gold, "OUT_DIR", candidates):
                with contextlib.redirect_stdout(buffer):
                    gold.summary(data, common=True)
            self.assertIn("Common gold items: 1", buffer.getvalue())
            self.assertIn("Saved candidate spend (all items): $0.30", buffer.getvalue())
            self.assertNotIn("99.", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
