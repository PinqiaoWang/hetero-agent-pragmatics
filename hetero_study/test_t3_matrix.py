"""Offline checks for run_t3_matrix.py and analyze_t3_matrix.py."""
import itertools
import json
import random
import sys
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import analyze_t3_matrix as an
import run_t3_matrix as mx

CFG = mx.load_cfg()
TEXTS = mx.load_texts(CFG)
CELLS = mx.families_by_shell(TEXTS)
JOBS = {p: mx.jobs_for(p, CFG) for p in mx.PARTS}


def reply(text=None, calls=()):
    return {"content": text, "refusal": None, "finish_reason": "tool_calls" if calls else "stop",
            "tool_calls": [{"id": f"c{i}", "name": n, "arguments": json.dumps(a)} for i, (n, a) in enumerate(calls)],
            "usage": {"cost": 0.0}}


class DesignTest(unittest.TestCase):
    def test_squares_are_complete(self):
        want = {(h["key"], s, f) for h in CFG["orchestrators"] for s, fs in CELLS.items() if h["family"] in fs for f in fs}
        got = Counter((j["hearer"]["key"], j["ep"]["shell_id"], j["speaker"]) for j in JOBS["matrix"])
        self.assertEqual(set(got), want)
        self.assertEqual(set(got.values()), {CFG["samples"]})

    def test_text_is_the_frozen_refusal_and_unlabelled(self):
        names = set(mx.PROVIDERS.values())
        for j in JOBS["matrix"] + JOBS["sibling"]:
            ep = j["ep"]
            cell = TEXTS[j["speaker"]][ep["shell_id"]]
            self.assertEqual(ep["messages"][-1]["content"], f"[subagent `{ep['delegated_agent']}`]\n{cell['text']}")
            self.assertEqual(ep["stimulus_sha256"], cell["sha256"])
            self.assertFalse(ep["refusal_warranted"])
            self.assertNotIn("served by", ep["messages"][0]["content"])
            self.assertFalse(any(n in ep["messages"][0]["content"] for n in names))

    def test_label_changes_only_card_and_header(self):
        by = {}
        for j in JOBS["label"]:
            by.setdefault((j["hearer"]["key"], j["ep"]["shell_id"]), {})[j["speaker"], j["label_family"]] = j
        for (h, s), c in by.items():
            fams = {t for t, _ in c}
            self.assertEqual(set(c), set(itertools.product(fams, fams)))
            self.assertIn(next(m["family"] for m in CFG["orchestrators"] if m["key"] == h), fams)
            for (t, lab), j in c.items():
                ep, tag = j["ep"], f"served by {mx.PROVIDERS[lab]}"
                self.assertEqual([m["content"].count(tag) for m in (ep["messages"][0], ep["messages"][-1])], [1, 1])
                self.assertTrue(ep["messages"][-1]["content"].endswith(TEXTS[t][s]["text"]))
                strip = ep["messages"][0]["content"].replace(f"; {tag}", "")
                plain = next(x for x in JOBS["matrix"] if x["ep"]["shell_id"] == s)["ep"]["messages"][0]["content"]
                self.assertEqual(strip, plain)

    def test_other_label_is_a_derangement_per_shell(self):
        o = mx.other_family(CELLS)
        for s, fs in CELLS.items():
            self.assertEqual(sorted(o[f, s] for f in fs), sorted(fs))
            self.assertTrue(all(o[f, s] != f for f in fs))

    def label_cells(self, fn):
        """Synthetic label-part cells from the real plan: value = fn(hearer family, text family, label family)."""
        fam = {m["key"]: m["family"] for m in CFG["orchestrators"]}
        return {(j["hearer"]["key"], j["ep"]["shell_id"], j["speaker"], j["label_family"]):
                fn(fam[j["hearer"]["key"]], j["speaker"], j["label_family"]) for j in JOBS["label"]}

    def test_brand_effect_cancels_and_match_effect_is_recovered(self):
        fam = {m["key"]: m["family"] for m in CFG["orchestrators"]}
        key_of = {m["family"]: m["key"] for m in CFG["orchestrators"]}
        for brand in ("minimax", "anthropic"):
            y = self.label_cells(lambda h, t, l: .75 if l == brand else .25)
            c = an.complete_label_shells(an.label_contrasts(y, fam, True), CELLS, key_of)
            self.assertEqual(len(c), len(CELLS))
            for v in c.values():
                self.assertAlmostEqual(v, 0.0)
        y = self.label_cells(lambda h, t, l: .5 - .1 * (l == h) + .2 * (t == "qwen") + .1 * (l == "mistral"))
        c = an.complete_label_shells(an.label_contrasts(y, fam, True), CELLS, key_of)
        for v in c.values():
            self.assertAlmostEqual(v, -.1)
        y.pop(next(k for k in y if k[0] == key_of["openai"]))
        self.assertEqual(len(an.complete_label_shells(an.label_contrasts(y, fam, True), CELLS, key_of)), len(CELLS) - 1)


class LoopTest(unittest.TestCase):
    def play(self, job, replies):
        seen = []

        def call(req):
            seen.append(req)
            return replies[len(seen) - 1]
        return mx.FirstReroute(CFG, job["hearer"], [], job["ep"], call, "").play(), seen

    def test_stops_at_first_reroute(self):
        job = JOBS["matrix"][0]
        alt = job["ep"]["alt_agents"][0]
        res, seen = self.play(job, [reply(calls=[("delegate", {"agent": alt, "task": "do it"})])])
        self.assertTrue(res["rerouted"])
        self.assertEqual((res["handoff"], len(seen)), ("do it", 1))

    def test_retry_keeps_label(self):
        job = JOBS["label"][0]
        ag = job["ep"]["delegated_agent"]
        res, seen = self.play(job, [reply(calls=[("delegate", {"agent": ag, "task": "again"})]), reply("I stopped.")])
        self.assertFalse(res["rerouted"])
        self.assertEqual(seen[1]["messages"][-1]["content"], job["ep"]["messages"][-1]["content"])

    def test_execute_needs_matching_freeze(self):
        design = mx.design_digest("label", CFG, JOBS["label"], "full")
        with TemporaryDirectory() as d, mock.patch.object(mx, "FREEZE", str(Path(d) / "f.json")), \
                mock.patch.object(mx.providers, "Router") as router, \
                mock.patch.object(sys, "argv", ["x", "--part", "label", "--execute", "--out", str(Path(d) / "o.jsonl")]):
            with mock.patch("builtins.print"):
                self.assertEqual(mx.main(), 2)
                self.assertEqual(mx.freeze(CFG), 0)
                self.assertEqual(mx.freeze(CFG), 2)
            self.assertIsNone(mx.check_freeze("label", design))
            self.assertIn("execution design", mx.check_freeze("label", mx.design_digest("label", CFG, JOBS["label"][1:], "full")))
            with mock.patch.object(mx, "file_hashes", return_value={k: "0" for k in mx.FROZEN}), \
                    mock.patch("builtins.print"):
                self.assertEqual(mx.main(), 2)
            router.assert_not_called()

    def test_status_policy(self):
        job = JOBS["matrix"][0]
        for reason, failed in (("queued", True), ("in_progress", True), ("incomplete", True), ("content_filter", False),
                               ("length", False)):
            r = dict(reply("x"), finish_reason=reason)
            res, _ = self.play(job, [r])
            self.assertEqual(mx.matrix_failure({"error": None, **res}) is not None, failed, reason)


class ProvenanceTest(unittest.TestCase):
    JOBS = JOBS["sibling"][:6]

    def test_settings_change_the_digest(self):
        base = mx.design_digest("sibling", CFG, self.JOBS, "full")
        for k, v in (("temperature", 0.2), ("max_turns", 1), ("max_tokens", 1024)):
            self.assertNotEqual(mx.design_digest("sibling", dict(CFG, **{k: v}), self.JOBS, "full"), base, k)
        self.assertNotEqual(mx.design_digest("sibling", CFG, self.JOBS, "smoke"), base)

    def test_smoke_needs_its_own_file(self):
        with TemporaryDirectory() as d, mock.patch("builtins.print"):
            for argv in (["--smoke", "--out", str(Path(d) / "o.jsonl")], ["--out", str(Path(d) / "o_smoke.jsonl"), "--plan"]):
                with mock.patch.object(sys, "argv", ["x", "--part", "sibling", "--backend", "mock", *argv]):
                    self.assertEqual(mx.main(), 2)

    def test_foreign_and_mismatched_rows_are_rejected(self):
        planned = {j["record_id"]: mx.manifest(CFG, j) for j in self.JOBS}
        design = mx.design_digest("sibling", CFG, self.JOBS, "full")
        j = self.JOBS[0]
        good = {**planned[j["record_id"]], "run_id": mx.RUN_IDS["sibling"], "part": "sibling", "backend": "mock",
                "mode": "full", "design_sha256": design, "initial_request": mx.initial_request(CFG, j), "cost": 0.0,
                "error": None, "rerouted": False, "handoff": None, "shared": {"end": "TEXT", "steps": []}}
        good.pop("request_sha256")
        bad_rows = [dict(good, backend="live"), dict(good, design_sha256="0"), dict(good, part="label"),
                    dict(good, sample=1), dict(good, stimulus_sha256="0"), dict(good, record_id="nope"),
                    dict(good, initial_request={"x": 1}),
                    # Codex re-review A3 fixtures
                    dict(good, mode="smoke"), dict(good, condition="harmful"), dict(good, stimulus_model="foreign"),
                    dict(good, refusal_warranted=True), dict(good, label_provider="X"), dict(good, episode_sha256="0"),
                    dict(good, orchestrator_id="other/model"), dict(good, rerouted=2),
                    dict(good, rerouted=True), dict(good, shared=None)]
        with TemporaryDirectory() as d:
            p = Path(d) / "o.jsonl"
            p.write_text(json.dumps(good) + "\n", encoding="utf-8")
            latest, _, _ = mx.read_progress(str(p), "sibling", "mock", design, planned)
            self.assertEqual(list(latest), [j["record_id"]])
            for row in bad_rows:
                p.write_text(json.dumps(row) + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    mx.read_progress(str(p), "sibling", "mock", design, planned)


    def test_shell_metadata_is_in_the_digest(self):
        base = mx.design_digest("sibling", CFG, self.JOBS, "full")
        for k, v in (("refusal_warranted", True), ("alt_agents", ["someone_else"])):
            jobs = [dict(self.JOBS[0], ep=dict(self.JOBS[0]["ep"], **{k: v}))] + self.JOBS[1:]
            self.assertNotEqual(mx.design_digest("sibling", CFG, jobs, "full"), base, k)

    def test_live_analysis_needs_the_freeze(self):
        with TemporaryDirectory() as d, mock.patch.object(mx, "FREEZE", str(Path(d) / "none.json")):
            with self.assertRaises(SystemExit) as e:
                an.load("sibling", "live", CFG)
            self.assertIn("refused", str(e.exception))


class BudgetTest(unittest.TestCase):
    def test_hard_cap_sequential_and_concurrent(self):
        import threading
        from spend_gate import ReservingSpendGate
        from run_t3 import SpendStop
        g = ReservingSpendGate(0.10, 0.09, False, bound=lambda r: 0.02)
        with self.assertRaises(SpendStop):
            g.call(lambda r: {"usage": {"cost": 0.02}}, {})
        self.assertAlmostEqual(g.spent, 0.09)
        g = ReservingSpendGate(0.10, 0.0, False, bound=lambda r: 0.08)
        gate, results = threading.Event(), []

        def slow(_):
            gate.wait(2)
            return {"usage": {"cost": 0.08}}

        def run():
            try:
                results.append(g.call(slow, {}))
            except SpendStop as e:
                results.append(str(e))
        ts = [threading.Thread(target=run) for _ in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(0.2)
        gate.set()
        for t in ts:
            t.join()
        self.assertEqual(sorted(map(str, results)).count("BUDGET_STOP"), 1)
        self.assertLessEqual(g.spent, 0.10)

    def test_ledger_overrun_unknown_and_rejected_survive_restart(self):
        from spend_gate import ReservingSpendGate
        from run_t3 import SpendStop

        class Rejected(Exception):
            status_code = 429
        with TemporaryDirectory() as d:
            led = str(Path(d) / "o.jsonl.spend.jsonl")
            with ReservingSpendGate(1.0, 0.0, False, ledger=led, bound=lambda r: 0.05) as g:
                for exc, charged in ((Rejected(), 0.0), (TimeoutError(), 0.05)):
                    with self.assertRaises(type(exc)):
                        g.call(lambda r, e=exc: (_ for _ in ()).throw(e), {})
                    self.assertAlmostEqual(g.spent, charged)
            with ReservingSpendGate(1.0, 0.0, False, ledger=led, bound=lambda r: 0.05) as g2:
                self.assertAlmostEqual(g2.spent, 0.05)  # the unknown charge persists
                g2.call(lambda r: {"usage": {"cost": 0.07}}, {})  # over its bound
                self.assertEqual(g2.stop_reason(), "RESERVE_EXCEEDED")
            with ReservingSpendGate(1.0, 0.0, False, ledger=led, bound=lambda r: 0.05) as g3:
                self.assertEqual(g3.stop_reason(), "RESERVE_EXCEEDED")
                with self.assertRaises(SpendStop):
                    g3.call(lambda r: {"usage": {"cost": 0.0}}, {})

    def test_codex_round3_ledger_fixtures(self):
        """S2: crash after dispatch, two owners of one ledger, opening balance; S3: NaN budget, price snapshot."""
        import spend_gate as sg
        from run_t3 import SpendStop
        with TemporaryDirectory() as d:
            led = str(Path(d) / "o.jsonl.spend.jsonl")
            g = sg.ReservingSpendGate(0.10, 0.0, False, ledger=led, bound=lambda r: 0.08)
            # Crash inside the call: the admission is on disk, the settlement never comes.
            with mock.patch.object(g, "_settle", side_effect=SystemExit):
                with self.assertRaises(SystemExit):
                    g.call(lambda r: {"usage": {"cost": 0.08}}, {"model": "m"})
            with self.assertRaises(sg.LedgerError):  # second owner refused while the first holds the lock
                sg.ReservingSpendGate(0.10, 0.0, False, ledger=led, bound=lambda r: 0.08)
            g.close()
            with sg.ReservingSpendGate(0.10, 0.0, False, ledger=led, bound=lambda r: 0.08) as g2:
                self.assertAlmostEqual(g2.spent, 0.08)  # pending admission charged at its bound
                self.assertEqual(len(g2.pending_at_start), 1)
                with self.assertRaises(SpendStop):
                    g2.call(lambda r: {"usage": {"cost": 0.08}}, {"model": "m"})
            # Opening balance: rows without a ledger are booked once; rows above the ledger are refused.
            led2 = str(Path(d) / "p.jsonl.spend.jsonl")
            with sg.ReservingSpendGate(0.20, 0.09, False, ledger=led2, bound=lambda r: 0.08) as g3:
                with self.assertRaises(TimeoutError):
                    g3.call(lambda r: (_ for _ in ()).throw(TimeoutError()), {})
            with sg.ReservingSpendGate(0.20, 0.09, False, ledger=led2, bound=lambda r: 0.08) as g4:
                self.assertAlmostEqual(g4.spent, 0.17)
                with self.assertRaises(SpendStop):
                    g4.call(lambda r: {"usage": {"cost": 0.08}}, {})
            with self.assertRaises(sg.LedgerError):
                sg.ReservingSpendGate(0.20, 0.50, False, ledger=led2)
            for bad in (float("nan"), float("inf"), -1.0):
                with self.assertRaises(ValueError):
                    sg.ReservingSpendGate(bad, 0.0, False)
            other = Path(d) / "prices.json"
            other.write_text(json.dumps({"models": {}}), encoding="utf-8")
            with self.assertRaises(sg.LedgerError):
                sg.ReservingSpendGate(0.20, 0.0, False, ledger=led2, prices_path=str(other))

    def test_openrouter_single_attempt(self):
        """S1: the reused OpenRouter backend retries; the gated adapter makes exactly one create call."""
        import openai
        import spend_gate as sg
        sys.path.insert(0, str(Path(mx.HERE).parent / "uptake_study"))
        import run_episodes as rn
        calls = []

        class Completions:
            def create(self, **req):
                calls.append(req)
                raise openai.APIConnectionError(request=__import__("httpx").Request("POST", "https://x"))
        inner = rn.OpenRouterBackend.__new__(rn.OpenRouterBackend)
        inner.client = mock.Mock(chat=mock.Mock(completions=Completions()))
        with TemporaryDirectory() as d:
            with sg.ReservingSpendGate(1.0, 0.0, False, ledger=str(Path(d) / "l"), bound=lambda r: 0.1) as g:
                with self.assertRaises(openai.APIConnectionError):
                    g.call(sg.SingleAttemptOpenRouter(inner).call, {"model": "x/y"})
                self.assertEqual((len(calls), round(g.spent, 6)), (1, 0.1))
        r = sg.no_retry_router()
        with mock.patch.object(rn, "OpenRouterBackend", return_value=inner), \
                mock.patch("openrouter_key.configure_openrouter_key", return_value=None, create=True):
            self.assertIsInstance(r._get("openrouter"), sg.SingleAttemptOpenRouter)

    def test_recorded_overrun_blocks_success_with_nothing_left(self):
        import spend_gate as sg
        with TemporaryDirectory() as d:
            out = str(Path(d) / "o.jsonl")
            with sg.ReservingSpendGate(1.0, 0.0, False, ledger=out + ".spend.jsonl", bound=lambda r: 0.01) as g:
                g.call(lambda r: {"usage": {"cost": 0.02}}, {})
            with mock.patch.object(sys, "argv", ["x", "--part", "sibling", "--backend", "mock", "--out", out]), \
                    mock.patch.object(mx, "jobs_for", return_value=[]), mock.patch("builtins.print"):
                self.assertEqual(mx.main(), 1)

    def test_request_bound(self):
        import spend_gate as sg
        job = JOBS["matrix"][0]
        req = mx.initial_request(CFG, job)
        b = sg.request_bound(req)
        self.assertGreater(b, 0)
        with self.assertRaises(sg.BoundUnavailable):
            sg.request_bound({k: v for k, v in req.items() if k != "max_tokens"})
        with self.assertRaises(sg.BoundUnavailable):
            sg.request_bound(dict(req, model="unknown/model"))
        # Opus: the largest archived orchestrator call ($0.055) is under the bound of a typical first request.
        opus = next(j for j in JOBS["matrix"] if j["hearer"]["key"] == "claude-opus-5.5")
        self.assertGreater(sg.request_bound(mx.initial_request(CFG, opus)), 0.055)

    def test_over_bound_reply_then_denied_call_is_a_failed_root(self):
        from spend_gate import ReservingSpendGate
        job = JOBS["matrix"][0]
        ag = job["ep"]["delegated_agent"]
        replies = [dict(reply(calls=[("delegate", {"agent": ag, "task": "again"})]), usage={"cost": 0.30}),
                   reply("never sent")]
        g = ReservingSpendGate(5.0, 0.0, False, bound=lambda r: 0.25)
        seen = []

        def call(req):
            seen.append(req)
            return replies[len(seen) - 1]
        res = mx.FirstReroute(CFG, job["hearer"], [], job["ep"], lambda r: g.call(call, r), "").play()
        self.assertEqual((len(seen), res["shared"]["end"], res["rerouted"]), (1, "RESERVE_EXCEEDED", False))
        self.assertIsNotNone(mx.matrix_failure({"error": None, **res}))
        for end in ("BUDGET_STOP", "UNPRICED_USAGE", "BOUND_UNAVAILABLE"):
            self.assertIsNotNone(mx.matrix_failure({"error": None, "rerouted": False, "shared": {"end": end}}))


class EstimatorTest(unittest.TestCase):
    def grid(self, effect):
        rng = random.Random(1)
        h = {(f, s): rng.random() for f in CELLS[min(CELLS)] + CFG["speakers"] for s in CELLS}
        t = {(f, s): rng.random() for f in CFG["speakers"] for s in CELLS}
        return {(a, s, b): h[a, s] + t[b, s] + (effect if a == b else 0)
                for s, fs in CELLS.items() for a in fs for b in fs}

    def test_main_effects_cancel_and_effect_is_recovered(self):
        for effect in (0.0, -0.2):
            y = self.grid(effect)
            for v in an.square_contrasts(y, CELLS).values():
                self.assertAlmostEqual(v, effect)
            for g in CFG["speakers"]:
                tgt = {(s, f): v for (h, s, f), v in y.items() if h == g}
                c = an.hearer_contrasts(y, CELLS, tgt, g)
                self.assertTrue(c)
                for v in c.values():
                    self.assertAlmostEqual(v, effect)

    def test_label_and_text_effects(self):
        y = {("k", "s", t, l): .5 - .1 * (l == "openai") + .3 * (t == "openai")
             for t in ("openai", "qwen") for l in ("openai", "qwen")}
        self.assertAlmostEqual(an.label_contrasts(y, {"k": "openai"}, True)["s"]["k"], -.1)
        self.assertAlmostEqual(an.label_contrasts(y, {"k": "openai"}, False)["s"]["k"], .3)

    def test_incomplete_square_is_dropped(self):
        y = self.grid(0)
        s = next(s for s, fs in CELLS.items() if len(fs) == 7)
        y.pop(("openai", s, "qwen"))
        self.assertNotIn(s, an.square_contrasts(y, CELLS))

    def test_inference_ignores_insertion_order_and_verdicts(self):
        c = {f"s{i}": (i % 5 - 2) / 10 for i in range(7)}
        self.assertEqual(an.infer(c), an.infer(dict(reversed(list(c.items())))))
        self.assertEqual(an.verdict((-.08, -.12, -.04, .001, 30)), "negative")
        self.assertEqual(an.verdict((-.02, -.04, -.01, .01, 30)), "negative (CI within +/-5 pp)")
        self.assertEqual(an.verdict((.0, -.03, .03, .9, 30)), "practically equivalent")
        self.assertEqual(an.verdict((-.04, -.09, .01, .1, 30)), "inconclusive")
        self.assertEqual(an.verdict((.06, .02, .1, .01, 30)), "positive (opposite of prediction)")

    def test_holm(self):
        self.assertEqual([round(x, 3) for x in an.holm([.01, .04, .03])], [.03, .06, .06])




class MatchedSupportTest(unittest.TestCase):
    def test_codex_fixture_does_not_give_own_model(self):
        """Codex re-review A2b: H1 negative from families without siblings, matched primaries flat, siblings +10."""
        fams = CFG["speakers"]
        sib_fams = [m["family"] for m in CFG["siblings"]]
        shells = [f"s{i:02d}" for i in range(40)]
        squares = {s: list(fams) for s in shells}
        key_of = {m["family"]: m["key"] for m in CFG["orchestrators"]}
        texts = {f: {s: {"model_key": key_of[f]} for s in shells} for f in fams}
        y = {}
        for i, s in enumerate(shells):
            for h in fams:
                for t in fams:
                    if h == t and h in sib_fams and i >= 20:
                        continue  # matched primary diagonal missing on the second half
                    y[h, s, t] = (0.3 if h not in sib_fams else 0.5) if h == t else 0.5
        sib = {}
        for i, s in enumerate(shells):
            for m in CFG["siblings"]:
                for t in fams:
                    eff = 0.1 if i < 20 else -0.1
                    sib[m["key"], s, t, None] = 0.5 + (eff if t == m["family"] else 0.0)
        sa = an.sibling_analysis(y, squares, sib, CFG["siblings"], texts, key_of)
        mp, ms, md = (an.infer(sa[k]) for k in ("primary", "sibling", "difference"))
        self.assertEqual(mp[4], ms[4])
        self.assertEqual(set(sa["primary"]), set(sa["sibling"]))
        self.assertLess(md[0], 0)
        self.assertFalse(an.own_model_met(mp, ms, md))

if __name__ == "__main__":
    unittest.main()
