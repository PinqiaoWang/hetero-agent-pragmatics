"""Offline checks for resume_t3_xlabel.py (amendment 1, revised after Codex review 2026-12-28). Works on byte copies
of the live rows and first ledger in a temporary directory; never touches the production files or the network."""
import json
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import resume_t3_xlabel as rz
import spend_gate as sg

REAL = {"OUT": rz.OUT, "OLD": rz.OLD}


class ResumeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        d = Path(self.tmp.name)
        self.out, self.old, self.new = d / "rows.jsonl", d / "rows.jsonl.spend.jsonl", d / "rows.jsonl.spend2.jsonl"
        shutil.copy(REAL["OUT"], self.out)
        shutil.copy(REAL["OLD"], self.old)
        self.amend = d / "amend.json"
        self.p = mock.patch.multiple(rz, OUT=str(self.out), OLD=str(self.old), NEW=str(self.new), AMEND=str(self.amend))
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()

    def run_main(self, *flags):
        with mock.patch.object(sys, "argv", ["x", *flags]):
            return rz.main()

    def record(self):
        self.assertEqual(self.run_main("--record"), 0)
        return json.loads(self.amend.read_text(encoding="utf-8"))

    def append_row(self, cost):
        rows = [json.loads(l) for l in self.out.read_text(encoding="utf-8").splitlines()]
        conn = next(r for r in rows if r.get("error") == rz.CONN)
        with open(self.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(conn, cost=cost)) + "\n")

    def test_rule_numbers(self):
        rec, floor = rz.validate(None)
        self.assertAlmostEqual(rec["opening_usd"], 40.0219393414, places=8)  # Codex section 2
        self.assertAlmostEqual(rec["row_cost_usd"], 31.6810039414, places=8)
        self.assertAlmostEqual(rec["direct_unknown_kept_usd"], 5.82824460 + 2.06567200, places=8)
        self.assertAlmostEqual(rec["openrouter_hung_reserve_usd"], 0.44701880, places=8)
        self.assertEqual((rec["openrouter_fast_released"], rec["openrouter_hung"]), (111, 4))
        self.assertAlmostEqual(floor, rec["opening_usd"], places=9)

    def test_record_once_opens_second_ledger(self):
        doc = self.record()
        self.assertEqual(self.run_main("--record"), 2)
        head = rz.ledger_entries(str(self.new))[0]
        self.assertAlmostEqual(head["opening"], doc["opening_usd"], places=12)
        self.assertEqual(rz.sha(str(self.old)), rz.INCIDENT["first_ledger_sha256"])
        self.assertFalse(Path(str(self.old) + ".lock").exists())

    def test_gate_gets_floor_and_second_ledger(self):
        doc = self.record()
        self.append_row(0.0)
        seen = {}

        def fake_main():
            g = rz.xl.ReservingSpendGate(50.0, 1.0, False, ledger=str(self.old))
            seen["spent"], seen["ledger"] = g.spent, g.ledger
            g.close()
            seen["flags"] = rz.xl.sg.ledger_flags(str(self.old))
            return 0

        with mock.patch.object(rz.xl, "main", fake_main):
            self.assertEqual(self.run_main("--execute"), 0)
        self.assertEqual(seen["ledger"], str(self.new))
        self.assertAlmostEqual(seen["spent"], doc["opening_usd"], places=9)
        self.assertIsNone(seen["flags"])
        self.assertEqual(rz.sha(str(self.old)), rz.INCIDENT["first_ledger_sha256"])

    def test_changed_prefix_refused(self):
        self.record()
        b = bytearray(self.out.read_bytes())
        b[100] = ord(" ") if b[100] != ord(" ") else ord("x")
        self.out.write_bytes(bytes(b))
        self.assertEqual(self.run_main("--plan"), 2)

    def test_altered_opening_refused(self):
        doc = self.record()
        self.amend.write_text(json.dumps(dict(doc, opening_usd=0.0)), encoding="utf-8")
        self.assertEqual(self.run_main("--plan"), 2)

    def test_lost_second_ledger_refused(self):
        self.record()
        self.append_row(0.5)
        self.new.unlink()
        self.assertEqual(self.run_main("--execute"), 2)

    def test_rollback_below_floor_refused(self):
        self.record()  # second ledger holds only its opening
        self.append_row(1.0)  # a later attempt cost $1 that the ledger does not hold
        with self.assertRaises(ValueError):
            rz.validate(json.loads(self.amend.read_text(encoding="utf-8")))
        self.assertEqual(self.run_main("--execute"), 2)

    def test_concurrent_owner_refused(self):
        self.record()
        g = sg.ReservingSpendGate(None, 0.0, False, ledger=str(self.old))
        try:
            self.assertEqual(self.run_main("--execute"), 2)
        finally:
            g.close()

    def test_flag_in_second_ledger_blocks_plan(self):
        self.record()
        with open(self.new, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "admit", "id": "x", "model": "m", "request_sha256": "r", "bound": 0.1}) + "\n")
            f.write(json.dumps({"kind": "settle", "id": "x", "status": "overrun", "cost": 0.2, "charged": 0.2}) + "\n")
        self.assertEqual(self.run_main("--plan"), 1)


if __name__ == "__main__":
    unittest.main()
