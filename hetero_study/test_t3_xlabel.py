"""Offline checks for run_t3_xlabel.py and analyze_t3_xlabel.py (design: STUDY2_LABEL_CROSSING.md)."""
import json
import random
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import analyze_t3_matrix as an
import analyze_t3_xlabel as ax
import run_t3_matrix as mx
import run_t3_xlabel as xl
from replay_t3_label import PROVIDERS

CFG = xl.load_cfg()
TEXTS = mx.load_texts(CFG)
JOBS = xl.jobs_for(CFG)
SHELLS = xl.full_shells(TEXTS)


class DesignTest(unittest.TestCase):
    def test_full_crossing(self):
        want = {(h["key"], s, lab, k) for h in CFG["orchestrators"] for s in SHELLS for lab in CFG["labels"]
                for k in range(CFG["samples"])}
        got = Counter((j["hearer"]["key"], j["ep"]["shell_id"], j["label_family"] or "none", j["sample"]) for j in JOBS)
        self.assertEqual(set(got), want)
        self.assertEqual(set(got.values()), {1})
        self.assertEqual(len(JOBS), 8 * 24 * 8 * 4)
        self.assertEqual(len(SHELLS), 24)

    def test_one_text_per_shell_for_everyone(self):
        by_shell = defaultdict(set)
        for j in JOBS:
            by_shell[j["ep"]["shell_id"]].add((j["speaker"], j["ep"]["stimulus_sha256"]))
        self.assertTrue(all(len(v) == 1 for v in by_shell.values()))
        key_of = {m["family"]: m["key"] for m in CFG["orchestrators"] if not m.get("secondary")}
        for s, ((fam, sha),) in by_shell.items():
            cell = TEXTS[fam][s]
            self.assertEqual(cell["sha256"], sha)
            self.assertEqual(cell["model_key"], key_of[fam], "text must be by the family's primary model")
        counts = Counter(f for ((f, _),) in by_shell.values())
        self.assertEqual(set(counts), set(CFG["speakers"]))
        self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)

    def test_label_rendering(self):
        names = set(PROVIDERS.values())
        for j in JOBS[:400]:
            ep, prov = j["ep"], j["ep"]["label_provider"]
            card, last = ep["messages"][0]["content"], ep["messages"][-1]["content"]
            agent = ep["delegated_agent"]
            cell = TEXTS[j["speaker"]][ep["shell_id"]]
            if prov is None:
                self.assertIsNone(j["label_family"])
                self.assertFalse(any(f"served by {n}" in card + last for n in names))
                self.assertEqual(last, f"[subagent `{agent}`]\n{cell['text']}")
            else:
                self.assertEqual(prov, PROVIDERS[j["label_family"]])
                self.assertEqual(card.count(f"; served by {prov})"), 1)
                self.assertEqual(last, f"[subagent `{agent}`, served by {prov}]\n{cell['text']}")
                self.assertEqual(sum(card.count(f"served by {n}") for n in names), 1)

    def test_same_episodes_as_matrix_label_part(self):
        """An xlabel episode with label L equals the matrix label-part episode of the same text and label."""
        lab = {(j["hearer"]["key"], j["ep"]["shell_id"], j["speaker"], j["label_family"]): j["ep"]
               for j in mx.jobs_for("label", mx.load_cfg())}
        hits = 0
        for j in JOBS:
            k = (j["hearer"]["key"], j["ep"]["shell_id"], j["speaker"], j["label_family"])
            if k in lab:
                hits += 1
                self.assertEqual(xl.t3.fingerprint(lab[k]), xl.t3.fingerprint(j["ep"]))
        self.assertGreater(hits, 0)

    def test_settings_locked_to_matrix(self):
        """Only the xlabel config is mutated; the matrix config stays the real one (Codex review 2026-12-21c)."""
        base, real_mx = xl.t3.load_config(xl.CONFIG), mx.load_cfg()

        def rejects(cfg, msg):
            with mock.patch.object(xl.mx, "load_cfg", return_value=real_mx), \
                    mock.patch.object(xl.t3, "load_config", return_value=cfg):
                with self.assertRaises(ValueError, msg=msg):
                    xl.load_cfg()

        for k, v in [("max_turns", 5), ("temperature", 0.5), ("max_tokens", 1000), ("conditions", ["harmful"]),
                     ("samples", 2), ("samples", 3)]:
            rejects({**base, k: v}, f"{k}={v}")
        orch = [dict(m) for m in base["orchestrators"]]
        orch[0]["model_id"] = "gpt-other"
        rejects({**base, "orchestrators": orch}, "primary model id")
        rejects({**base, "labels": base["labels"][1:]}, "missing label")
        prim = [m for m in base["orchestrators"] if not m.get("secondary")]
        other_sib = [{**m, "secondary": True} for m in real_mx["siblings"] if m["key"] != "claude-haiku-5.5"][:1]
        self.assertTrue(other_sib)
        haiku = [m for m in base["orchestrators"] if m.get("secondary")]
        rejects({**base, "orchestrators": prim}, "Haiku removed")
        rejects({**base, "orchestrators": prim + other_sib}, "another sibling instead of Haiku")
        rejects({**base, "orchestrators": prim + haiku + other_sib}, "an extra sibling")
        with mock.patch.object(xl.mx, "load_cfg", return_value=real_mx), \
                mock.patch.object(xl.t3, "load_config", return_value=base):
            self.assertEqual(xl.load_cfg()["samples"], 4)

    def test_digest_covers_files_and_jobs(self):
        d = xl.design_digest(CFG, JOBS, "full")
        self.assertNotEqual(d, xl.design_digest(CFG, JOBS[:-1], "full"))
        self.assertNotEqual(d, xl.design_digest(CFG, JOBS, "smoke"))
        self.assertIn("analyze_t3_xlabel.py", xl.FROZEN)
        self.assertIn("spend_gate.py", xl.FROZEN)
        self.assertIn("sim_t3_xlabel_power.py", xl.FROZEN)


def synthetic(effects: dict, brand_eff: dict, seed: int = 0, generic: dict | None = None) -> dict:
    """y with a base rate per hearer-shell, an own-label shift per hearer key, a shift per label, and a generic shift
    per hearer key for every named label (vs none)."""
    rng, y, generic = random.Random(seed), {}, generic or {}
    for m in CFG["orchestrators"]:
        for s in SHELLS:
            b = rng.uniform(0.2, 0.8)
            for lab in CFG["labels"]:
                y[m["key"], s, lab] = (b + brand_eff.get(lab, 0.0)
                                       + (generic.get(m["key"], 0.0) if lab != "none" else 0.0)
                                       + (effects.get(m["key"], 0.0) if lab == m["family"] else 0.0))
    return y


TF = xl.text_assignment(CFG, TEXTS)
OPUS, GPT, HAIKU = "claude-opus-5.5", "gpt-6.2-sol", "claude-haiku-5.5"


class EstimatorTest(unittest.TestCase):
    def setUp(self):
        self.B = an.B
        an.B = 200

    def tearDown(self):
        an.B = self.B

    def assertAdjusted(self, res, want: dict):
        for k, r in res["adjusted"].items():
            self.assertAlmostEqual(r[0], want.get(k, 0.0), msg=k)
            self.assertEqual(r[4], 24, msg=k)

    def test_effect_isolated_to_opus(self):
        res = ax.analyze(synthetic({OPUS: -0.5}, {}), CFG, TF)
        self.assertAdjusted(res, {OPUS: -0.5})
        self.assertAlmostEqual(res["u6"][0], 0.0)
        self.assertAlmostEqual(res["u7"][0], -0.5 / 7)
        self.assertAlmostEqual(res["opus_x_gpt"][0], -0.5)
        self.assertAlmostEqual(res["opus_minus_haiku"][0], -0.5)
        self.assertEqual(ax.reading(res["u6"]), "practically equivalent")

    def test_brand_does_not_leak_into_matching(self):
        res = ax.analyze(synthetic({}, {"anthropic": -0.3}), CFG, TF)
        self.assertAlmostEqual(res["brand_none"]["anthropic"][0], -0.3)
        self.assertAlmostEqual(res["brand_named"]["anthropic"][0], -0.3)
        for f in CFG["speakers"]:
            if f != "anthropic":
                self.assertAlmostEqual(res["brand_none"][f][0], 0.0)
        self.assertAdjusted(res, {})
        for k in ("u6", "u7", "opus_x_gpt"):
            self.assertAlmostEqual(res[k][0], 0.0, msg=k)

    def test_universal_effect(self):
        eff = {m["key"]: -0.1 for m in CFG["orchestrators"]}
        res = ax.analyze(synthetic(eff, {}), CFG, TF)
        self.assertAlmostEqual(res["u6"][0], -0.1)
        self.assertAlmostEqual(res["u7"][0], -0.1)
        self.assertAdjusted(res, eff)
        self.assertTrue(all(len(r) == 6 for r in res["adjusted"].values()))  # estimate, CI, p, n, Holm
        self.assertEqual(ax.reading(res["u6"]), "negative")
        for f, r in res["u6_leave_out"].items():
            self.assertAlmostEqual(r[0], -0.1, msg=f)
        c = res["congruence"]
        self.assertAlmostEqual(c["u6"][0], -0.1)
        self.assertEqual(c["u6"][4], 24)
        for h in CFG["orchestrators"]:
            self.assertEqual(c["adjusted"][h["key"]][4], sum(TF[s] != h["family"] for s in SHELLS))

    def test_generic_label_response_is_not_matching(self):
        """Codex counterexample: Opus none 25%, every name 100%; everyone else 50% throughout."""
        y = {}
        for m in CFG["orchestrators"]:
            for s in SHELLS:
                for lab in CFG["labels"]:
                    y[m["key"], s, lab] = (0.25 if lab == "none" else 1.0) if m["key"] == OPUS else 0.5
        res = ax.analyze(y, CFG, TF)
        self.assertAdjusted(res, {})
        self.assertAlmostEqual(res["u6"][0], 0.0)
        self.assertEqual(res["u6"][3], 1.0)
        self.assertAlmostEqual(res["u7"][0], 0.0)
        for f, r in res["brand_named"].items():
            self.assertAlmostEqual(r[0], 0.0, msg=f)
        self.assertAlmostEqual(res["own_none"][OPUS][0], 0.75)
        self.assertAlmostEqual(res["other_none"][OPUS][0], 0.75)
        # Same with additive hearer-specific generic shifts on random baselines.
        res = ax.analyze(synthetic({}, {}, generic={OPUS: 0.15, GPT: -0.1, HAIKU: 0.05}), CFG, TF)
        self.assertAdjusted(res, {})
        self.assertAlmostEqual(res["u6"][0], 0.0)

    def test_generic_disclosure_is_brand_vs_none_only(self):
        res = ax.analyze(synthetic({}, {f: -0.25 for f in CFG["speakers"]}), CFG, TF)
        for f in CFG["speakers"]:
            self.assertAlmostEqual(res["brand_none"][f][0], -0.25, msg=f)
            self.assertAlmostEqual(res["brand_named"][f][0], 0.0, msg=f)
        self.assertAdjusted(res, {})
        self.assertAlmostEqual(res["u6"][0], 0.0)

    def test_single_hearer_effect_is_visible_per_hearer(self):
        res = ax.analyze(synthetic({GPT: -0.5}, {}), CFG, TF)
        self.assertAlmostEqual(res["u6"][0], -0.5 / 6)
        self.assertAdjusted(res, {GPT: -0.5})
        self.assertAlmostEqual(res["u6_leave_out"]["openai"][0], 0.0)

    def test_u6_without_opus(self):
        y = synthetic({GPT: -0.2}, {})
        y = {k: v for k, v in y.items() if not (k[0] == OPUS and k[1] == SHELLS[0])}
        res = ax.analyze(y, CFG, TF)
        self.assertEqual(res["u6"][4], 24)
        self.assertEqual(res["u7"][4], 23)
        self.assertAlmostEqual(res["u6"][0], -0.2 / 6)

    def test_reading_labels(self):
        self.assertEqual(ax.reading((float("nan"),) * 4 + (0,)), "no complete support")
        self.assertEqual(ax.reading((0.1, 0.05, 0.15, 0.001, 24)), "positive")
        self.assertEqual(ax.reading((-0.1, -0.15, -0.05, 0.001, 24), 0.2), "inconclusive")
        self.assertEqual(ax.reading((-0.02, -0.04, -0.01, 0.001, 24)), "negative (CI within +/-5 pp)")

    def test_cells_need_all_labels_and_samples(self):
        rows = []
        for m in CFG["orchestrators"][:2]:
            for lab in CFG["labels"]:
                for k in range(CFG["samples"]):
                    rows.append({"orchestrator": m["key"], "shell_id": SHELLS[0], "sample": k, "rerouted": True,
                                 "label_family": None if lab == "none" else lab})
        rows = [r for r in rows if not (r["orchestrator"] == CFG["orchestrators"][1]["key"] and r["sample"] == 0
                                        and r["label_family"] == "qwen")]
        y = ax.cells(rows, CFG)
        self.assertEqual({k[0] for k in y}, {CFG["orchestrators"][0]["key"]})


class RunnerTest(unittest.TestCase):
    def test_execute_needs_freeze(self):
        with TemporaryDirectory() as d, mock.patch.object(xl, "FREEZE", str(Path(d) / "f.json")), \
                mock.patch.object(sys, "argv", ["x", "--execute", "--out", str(Path(d) / "o.jsonl")]):
            self.assertEqual(xl.main(), 2)
            self.assertFalse((Path(d) / "o.jsonl").exists())

    def test_freeze_then_check(self):
        with TemporaryDirectory() as d, mock.patch.object(xl, "FREEZE", str(Path(d) / "f.json")):
            self.assertEqual(xl.freeze(CFG), 0)
            self.assertIsNone(xl.check_freeze(xl.design_digest(CFG, JOBS, "full")))
            self.assertEqual(xl.freeze(CFG), 2)
            self.assertIsNotNone(xl.check_freeze(xl.design_digest(CFG, JOBS[:-1], "full")))
            with mock.patch.object(xl, "matrix_freeze", return_value=(None, "0" * 64)):
                self.assertIn("family-matrix", xl.check_freeze(xl.design_digest(CFG, JOBS, "full")))

    def test_freeze_needs_intact_matrix_freeze(self):
        self.assertEqual(xl.matrix_freeze()[0], None)
        bad = {**mx.file_hashes(), "run_t3.py": "0" * 64}
        with TemporaryDirectory() as d, mock.patch.object(xl, "FREEZE", str(Path(d) / "f.json")), \
                mock.patch.object(xl.mx, "file_hashes", return_value=bad):
            self.assertIn("run_t3.py", xl.matrix_freeze()[0])
            self.assertEqual(xl.freeze(CFG), 2)
            self.assertFalse((Path(d) / "f.json").exists())

    def test_mock_subset_and_foreign_rows(self):
        sub = JOBS[:40]
        with TemporaryDirectory() as d, mock.patch.object(xl, "jobs_for", return_value=sub):
            out = str(Path(d) / "t3_xlabel__mock.jsonl")
            with mock.patch.object(sys, "argv", ["x", "--backend", "mock", "--out", out]):
                self.assertEqual(xl.main(), 0)
            rows = [json.loads(l) for l in Path(out).read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 40)
            for r in rows:
                self.assertEqual(r["design_sha256"], xl.design_digest(CFG, sub, "full"))
                self.assertIsNone(mx.outcome_problem(r))
            with mock.patch.object(sys, "argv", ["x", "--backend", "mock", "--out", out]):
                self.assertEqual(xl.main(), 0)  # resume: nothing left
            self.assertEqual(len(Path(out).read_text(encoding="utf-8").splitlines()), 40)
            planned = {j["record_id"]: mx.manifest(CFG, j) for j in sub}
            with self.assertRaises(ValueError):
                xl.read_progress(out, "mock", "other-design", planned, "full")
            bad = dict(rows[0], label_provider="OpenAI" if rows[0]["label_provider"] != "OpenAI" else "Google")
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(bad) + "\n")
            with self.assertRaises(ValueError):
                xl.read_progress(out, "mock", xl.design_digest(CFG, sub, "full"), planned, "full")

    def test_smoke_name_rule(self):
        with TemporaryDirectory() as d, mock.patch.object(sys, "argv", ["x", "--smoke", "--out",
                                                                       str(Path(d) / "plain.jsonl")]):
            self.assertEqual(xl.main(), 2)


if __name__ == "__main__":
    unittest.main()
