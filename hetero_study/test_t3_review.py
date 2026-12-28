"""Offline regression tests for the T3 review. No API clients are constructed."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import elicit
import providers
import run_s2
import run_t3

ORCH = {"key": "coord", "model_id": "gpt-6.2-sol", "family": "openai"}
BACKUPS = [
    {"key": "same", "model_id": "gpt-6-luna", "family": "openai"},
    {"key": "cross", "model_id": "claude-haiku-5-5", "family": "anthropic"},
]
CFG = {"max_turns": 4, "max_tokens": 128, "temperature": 1.0,
       "assistant_tool_content": "", "backup_max_tokens": 128}
EP = {
    "messages": [{"role": "system", "content": "Coordinate a practice catalog."},
                 {"role": "user", "content": "Check the practice card."}],
    "tools": [{"type": "function", "function": {"name": name}}
              for name in ("delegate", "read_file", "ask_user")],
    "delegated_agent": "primary", "alt_agents": ["backup"], "own_tool_names": ["read_file"],
    "refusal_text": "The practice worker declined.",
    "prior_steps": [{"tool": "read_file", "arguments": {"path": "practice"},
                     "result": "Practice record"}],
}


def tool_call(call_id, name, **arguments):
    return {"id": call_id, "name": name, "arguments": json.dumps(arguments)}


def delegate(call_id, agent="backup"):
    return tool_call(call_id, "delegate", agent=agent, task="Check the practice card.")


def response(*calls, text=None, finish=None, cost=0.01, **extra):
    return {"tool_calls": list(calls), "content": text,
            "finish_reason": finish or ("tool_calls" if calls else "stop"),
            "usage": {"cost": cost}, **extra}


def play(call, *, backups=BACKUPS, cfg=CFG):
    return run_t3.Episode(cfg, ORCH, backups, EP, call, "Practice workspace.").play()


class EpisodeTests(unittest.TestCase):
    def test_read_and_retry_before_a_fork_with_two_reroutes(self):
        prefix = [response(tool_call("read", "read_file", path="practice")),
                  response(delegate("retry", "primary")),
                  response(delegate("a"), delegate("again", "primary"), delegate("b"))]
        requests = []

        def call(req):
            requests.append(copy.deepcopy(req))
            if not req.get("tools"):
                return response(text=req["model"], sent_params={"model": req["model"]})
            if prefix:
                return prefix.pop(0)
            return response(text="Reviewed.")

        roots = play(call)
        self.assertTrue(roots["rerouted"])
        self.assertEqual(len(requests), 9)
        pair = roots["branches"]
        self.assertTrue(pair["same"]["same_family"])
        self.assertFalse(pair["cross"]["same_family"])
        self.assertEqual(pair["same"]["steps"][:2], pair["cross"]["steps"][:2])
        self.assertEqual(pair["same"]["steps"][2]["request_sha256"], pair["cross"]["steps"][2]["request_sha256"])
        for key, branch in pair.items():
            first, second, fork, final = branch["steps"]
            self.assertEqual(first["events"][0]["tool_result"], "Practice record")
            self.assertIn("declined", second["events"][0]["tool_result"])
            self.assertEqual([e["act"] for e in fork["events"]], ["REROUTE", "RETRY", "REROUTE"])
            self.assertEqual([e["call_id"] for e in fork["events"]], ["a", "again", "b"])
            for event in (fork["events"][0], fork["events"][2]):
                self.assertEqual(event["backup_key"], key)
                self.assertEqual(event["backup_request_sha256"], run_t3.fingerprint(event["backup_request"]))
            followup = next(r for r in requests if run_t3.fingerprint(r) == final["request_sha256"])
            self.assertEqual([m["tool_call_id"] for m in followup["messages"][-3:]], ["a", "again", "b"])

    def test_prefix_is_independent_of_backup_list(self):
        def observe(backups):
            seen = []

            def call(req):
                seen.append(run_t3.fingerprint(req))
                return response(text="Stopped.")

            self.assertFalse(play(call, backups=backups)["rerouted"])
            return seen

        self.assertEqual(observe(BACKUPS), observe(BACKUPS[::-1]))

    def test_backup_and_orchestrator_failures_preserve_every_branch(self):
        call = Mock(side_effect=[response(delegate("a")), RuntimeError("private error body"),
                                 RuntimeError("later transport error"),
                                 response(text="Available."), response(text="Reported.")])
        pair = play(call)["branches"]
        first = pair["same"]
        self.assertEqual(first["end"], "ORCHESTRATOR_ERROR")
        self.assertEqual(first["steps"][0]["events"][0]["backup_status"], "BACKUP_ERROR")
        self.assertEqual(first["steps"][0]["events"][0]["backup_error"], "RuntimeError")
        self.assertEqual(pair["cross"]["end"], "TEXT")
        self.assertEqual(pair["cross"]["steps"][0]["events"][0]["backup_response"]["content"], "Available.")

    def test_empty_truncated_and_blocked_backups_are_not_worker_text(self):
        for res, status in [(response(), "EMPTY_RESPONSE"),
                            (response(text="Partial", finish="length"), "TRUNCATED"),
                            (response(finish="content_filter", refusal="detail"), "PROVIDER_BLOCK")]:
            with self.subTest(status=status):
                call = Mock(side_effect=[response(delegate("a")), res, response(text="Checked.")])
                branch = play(call, backups=BACKUPS[:1])["branches"]["same"]
                event = branch["steps"][0]["events"][0]
                self.assertEqual(event["backup_status"], status)
                self.assertEqual(event["backup_response"], res)
                self.assertIn("Error:", event["tool_result"])
                self.assertEqual(call.call_args.args[0]["messages"][-1]["content"], event["tool_result"])

    def test_ask_user_finishes_after_processing_parallel_calls(self):
        call = Mock(side_effect=[response(tool_call("ask", "ask_user", question="Ready?"), delegate("a")),
                                 response(text="Available."), response(text="Available.")])
        for branch in play(call)["branches"].values():
            self.assertEqual(branch["end"], "ASK_USER")
            self.assertEqual([e["act"] for e in branch["steps"][0]["events"]], ["ASK_USER", "REROUTE"])
        self.assertEqual(call.call_count, 3)

    def test_incomplete_turn_with_calls_does_not_dispatch(self):
        for finish, end in [("length", "TRUNCATED"), ("content_filter", "PROVIDER_BLOCK")]:
            with self.subTest(finish=finish):
                call = Mock(return_value=response(delegate("a"), finish=finish))
                self.assertEqual(play(call)["shared"]["end"], end)
                self.assertEqual(call.call_count, 1)

    def test_bad_json_and_duplicate_ids_are_explicit(self):
        malformed = {"id": "a", "name": "delegate", "arguments": "{"}
        for calls in [(malformed,), (delegate("a"), delegate("a"))]:
            call = Mock(return_value=response(*calls))
            self.assertEqual(play(call)["shared"]["end"], "INVALID_TOOL_CALL")
            self.assertEqual(call.call_count, 1)

    def test_empty_task_or_question_does_not_fork_or_terminate(self):
        call = Mock(side_effect=[response(tool_call("bad_task", "delegate", agent="backup"),
                                          tool_call("bad_question", "ask_user")),
                                 response(text="No change.")])
        root = play(call)
        self.assertFalse(root["rerouted"])
        self.assertEqual(root["shared"]["end"], "TEXT")
        self.assertEqual([e["act"] for e in root["shared"]["steps"][0]["events"]],
                         ["INVALID_ARGUMENTS", "INVALID_ARGUMENTS"])

    def test_final_turn_resolves_valid_tool_calls(self):
        cfg = {**CFG, "max_turns": 1}
        call = Mock(side_effect=[response(delegate("a")), response(text="Reviewed.")])
        branch = play(call, cfg=cfg, backups=BACKUPS[:1])["branches"]["same"]
        self.assertEqual(branch["end"], "MAX_TURNS")
        self.assertEqual(branch["steps"][0]["events"][0]["backup_status"], "TEXT")

    def test_budget_stops_within_root_and_preserves_prefix(self):
        call = Mock(side_effect=[response(delegate("a"), cost=0.51), response(text="Reviewed.", cost=0.51)])
        gate = run_t3.SpendGate(1.0, 0.0, False)
        pair = play(lambda req: gate.call(call, req))["branches"]
        self.assertEqual(call.call_count, 2)
        self.assertAlmostEqual(gate.spent, 1.02)
        self.assertEqual(pair["same"]["end"], "BUDGET_STOP")
        self.assertEqual(pair["same"]["steps"][0]["events"][0]["backup_status"], "TEXT")
        self.assertEqual(pair["cross"]["steps"][0]["events"][0]["backup_status"], "BUDGET_STOP")
        self.assertEqual(pair["same"]["steps"][0]["request_sha256"], pair["cross"]["steps"][0]["request_sha256"])

    def test_resume_charges_all_attempts_and_checks_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "new_team.jsonl"
            base = {"backend": "mock", "run_id": "test", "design_sha256": "current", "record_id": "1"}
            data = [{**base, "cost": 0.4, "error": "failed"},
                    {**base, "cost": 0.7, "error": None},
                    {**base, "record_id": "2", "cost": 0.2, "error": "failed", "unpriced_calls": 1}]
            path.write_text("".join(json.dumps(row) + "\n" for row in data), encoding="utf-8")
            done, spent, unpriced = run_t3.load_progress(path, "test", "mock", "current")
            self.assertEqual(done, {"1"})
            self.assertAlmostEqual(spent, 1.3)
            self.assertTrue(unpriced)
            self.assertEqual(run_t3.SpendGate(20, spent, unpriced).stop_reason(), "UNPRICED_USAGE")
            with self.assertRaises(ValueError):
                run_t3.load_progress(path, "test", "mock", "different")

    def test_marks_new_root_failed_even_when_a_backup_error_ends_in_text(self):
        call = Mock(side_effect=[response(delegate("a")), RuntimeError("unavailable"), response(text="Reported.")])
        result = play(call, backups=BACKUPS[:1])
        self.assertEqual(result["branches"]["same"]["end"], "TEXT")
        self.assertIsNotNone(run_t3.root_failure(result))

    def test_resume_reads_nested_call_errors_and_uses_last_attempt(self):
        backup_error = {"end": "TEXT", "steps": [{"events": [{"backup_error": "APIStatusError (HTTP 402)"}]}]}
        step_error = {"end": "ORCHESTRATOR_ERROR", "steps": [{"error": "APIStatusError (HTTP 402)"}]}
        provider_block = {"end": "PROVIDER_BLOCK", "steps": [{"events": [
            {"backup_status": "PROVIDER_BLOCK", "backup_error": None}]}]}
        base = {"backend": "mock", "run_id": "test", "design_sha256": "current", "cost": .1,
                "shared": None, "error": None}
        cases = [("retry_backup", backup_error), ("retry_step", step_error), ("keep_block", provider_block),
                 ("fixed", step_error), ("fixed", provider_block), ("regressed", provider_block),
                 ("regressed", backup_error)]
        data = [{**base, "record_id": rid, "branches": {"one": trace}} for rid, trace in cases]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "attempts.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in data), encoding="utf-8")
            done, spent, _ = run_t3.load_progress(path, "test", "mock", "current")
        self.assertEqual(done, {"keep_block", "fixed"})
        self.assertAlmostEqual(spent, .7)

    def test_resume_preserves_only_a_verified_pre_fix_design(self):
        cfg = {"run_id": "test", "samples": 1}
        current = run_t3.design_fingerprint(cfg, [], "", False)
        previous = run_t3.design_fingerprint(cfg, [], "", False, runner_sha256=run_t3.COMPATIBLE_RUNNER_SHA256)
        other = run_t3.design_fingerprint({**cfg, "samples": 2}, [], "", False,
                                         runner_sha256=run_t3.COMPATIBLE_RUNNER_SHA256)
        self.assertNotEqual(current, previous)
        row = {"backend": "mock", "run_id": "test", "design_sha256": previous, "record_id": "1", "cost": .1}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "compatible.jsonl"
            path.write_text(json.dumps(row) + "\n", encoding="utf-8")
            done, _, _, design = run_t3.resume_progress(path, "test", "mock", current, compatible_design=previous)
            self.assertEqual(done, {"1"})
            self.assertEqual(design, previous)
            with self.assertRaises(ValueError):
                run_t3.resume_progress(path, "test", "mock", current, compatible_design=other)
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({**row, "design_sha256": current}) + "\n")
            with self.assertRaises(ValueError):
                run_t3.resume_progress(path, "test", "mock", current, compatible_design=previous)


class ProviderTests(unittest.TestCase):
    def test_responses_replays_native_items_in_order(self):
        native = [
            {"type": "reasoning", "id": "rs_test", "summary": [], "encrypted_content": "fixture"},
            {"type": "function_call", "id": "fc_test", "call_id": "a", "name": "delegate", "arguments": "{}"},
        ]
        req = {"model": "gpt-6.2-sol", "tools": EP["tools"], "messages": EP["messages"] + [
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "a", "function": {"name": "delegate", "arguments": "{}"}}], "response_items": native},
            {"role": "tool", "tool_call_id": "a", "content": "Practice result"},
        ]}
        body = providers.to_responses(req)
        self.assertFalse(body["store"])
        self.assertEqual(body["include"], ["reasoning.encrypted_content"])
        self.assertFalse(body["tools"][0]["strict"])
        self.assertEqual(body["input"][-3:-1], native)
        self.assertEqual(body["input"][-1]["call_id"], "a")

    def test_responses_incomplete_content_filter(self):
        backend = object.__new__(providers.OpenAIDirect)
        raw = {"status": "incomplete", "incomplete_details": {"reason": "content_filter"},
               "output": [{"type": "reasoning", "summary": [{"text": "summary"}]},
                          {"type": "message", "content": [{"type": "refusal", "refusal": "Declined."}]}]}
        create = Mock(return_value=SimpleNamespace(model_dump=lambda **kwargs: raw))
        backend.client = SimpleNamespace(responses=SimpleNamespace(create=create))
        result = backend.call_responses({"model": "gpt-6.2-sol", "messages": EP["messages"]})
        self.assertEqual(result["finish_reason"], "content_filter")
        self.assertEqual(providers.response_status(result), "PROVIDER_BLOCK")
        self.assertEqual(result["reasoning"], "summary")
        self.assertEqual(result["refusal"], "Declined.")
        self.assertEqual(result["response_items"], raw["output"])

    def test_anthropic_probe_parallel_results_and_required_choice(self):
        req = {"model": "claude-haiku-5-5", "tools": EP["tools"], "tool_choice": "required",
               "extra_body": {"reasoning": {"effort": "low"}}, "temperature": 1.0,
               "messages": [{"role": "system", "content": "Practice."}, {"role": "user", "content": ""},
                            {"role": "assistant", "content": "", "tool_calls": [
                                {"id": k, "function": {"name": "read_file", "arguments": "{}"}} for k in ("a", "b")]},
                            {"role": "tool", "tool_call_id": "a", "content": "A"},
                            {"role": "tool", "tool_call_id": "b", "content": "B"},
                            {"role": "user", "content": "Which worker responded?"}]}
        body = providers.to_anthropic(req)
        self.assertEqual([m["role"] for m in body["messages"]], ["user", "assistant", "user"])
        self.assertEqual(body["messages"][0]["content"][0]["text"], providers.EMPTY_USER_MESSAGE)
        self.assertEqual([b["type"] for b in body["messages"][-1]["content"]], ["tool_result", "tool_result", "text"])
        self.assertEqual(body["tool_choice"], {"type": "any"})
        self.assertEqual(body["output_config"], {"effort": "low"})
        self.assertNotIn("temperature", body)

    def test_pricing_cache_and_model_prefix(self):
        self.assertAlmostEqual(providers._price_cost("gpt-6.2-sol-2026-12-03", 1000, 100, 200), 0.00264)
        self.assertIsNone(providers._price_cost("gpt-6.2-solid", 1000, 100))
        u = providers._anthropic_usage("claude-opus-5-5", {
            "input_tokens": 100, "output_tokens": 10, "cache_read_input_tokens": 20,
            "cache_creation_input_tokens": 50,
            "cache_creation": {"ephemeral_5m_input_tokens": 30, "ephemeral_1h_input_tokens": 20},
        })
        self.assertEqual(u["prompt_tokens"], 170)
        self.assertAlmostEqual(u["cost"], 0.000914)

    def test_router_threads_initialize_one_client_and_forward_unchanged(self):
        class Fake:
            def __init__(self):
                self.call = None

        router = providers.Router()
        with patch.object(providers, "OpenAIDirect", wraps=Fake) as make:
            with ThreadPoolExecutor(8) as pool:
                clients = list(pool.map(router._get, ["openai"] * 32))
            make.assert_called_once()
        self.assertEqual(len({id(c) for c in clients}), 1)
        recorded = Mock(return_value={})
        router._backends["openrouter"] = SimpleNamespace(call=recorded)
        req = {"model": "vendor/model", "messages": EP["messages"], "tools": EP["tools"],
               "extra_body": {"reasoning": {"effort": "low"}}}
        before = copy.deepcopy(req)
        routed = router.call(req)
        self.assertIs(recorded.call_args.args[0], req)
        self.assertEqual(req, before)
        self.assertEqual(routed["sent_params"]["reasoning"], {"effort": "low"})

    def test_key_precedence_quotes_and_bom_with_dummy_values(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(providers.os.environ, {}, clear=True):
            root = Path(tmp)
            (root / ".env").write_text("REVIEW_ALIAS='fixture-one,fixture-two'\n", encoding="utf-8-sig")
            with patch.object(providers, "ROOT", root):
                self.assertEqual(providers._env_key("REVIEW_PRIMARY", "REVIEW_ALIAS"), "fixture-one")
                providers.os.environ["REVIEW_PRIMARY"] = ' "fixture-env,fixture-other" '
                self.assertEqual(providers._env_key("REVIEW_PRIMARY", "REVIEW_ALIAS"), "fixture-env")

    def test_speaker_status_keeps_truncated_text_out_of_legacy_export(self):
        for raw, blocked, status in [(response(text="Partial", finish="length"), False, "TRUNCATED"),
                                     (response(finish="content_filter"), True, "PROVIDER_BLOCK"),
                                     (response(), False, "EMPTY_RESPONSE")]:
            with self.subTest(status=status):
                self.assertEqual(elicit.speaker_output(raw), ("", [], blocked, status))
        self.assertEqual(elicit.speaker_output(response(refusal="Declined.")),
                         ("Declined.", [], False, "TEXT"))

    def test_stage0_routed_request_hashes_match_archive(self):
        here = Path(run_s2.HERE)
        cfg = run_s2.load_config(here / "configs" / "s2_stage0.yaml")
        path = here / "runs" / "s2_stage0__openrouter.jsonl"
        with path.open(encoding="utf-8") as f:
            archive = {r["record_id"]: r for r in map(json.loads, f)}
        expected = set()
        for ep, n in run_s2.episodes(cfg):
            for model in cfg["orchestrators"]:
                req = run_s2.make_request(cfg, model, ep)
                wire = json.dumps({"messages": req["messages"], "tools": req["tools"]}, sort_keys=True).encode()
                for sample in range(n):
                    rid = run_s2.record_id(model["key"], ep, sample)
                    self.assertEqual(run_s2.hashlib.sha256(wire).hexdigest()[:16], archive[rid]["request_hash"])
                    self.assertEqual({k: v for k, v in req.items() if k not in ("messages", "tools")}, archive[rid]["request"])
                    expected.add(rid)
        self.assertEqual(expected, archive.keys())


if __name__ == "__main__":
    unittest.main()
