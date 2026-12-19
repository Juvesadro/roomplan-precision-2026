"""Same optimal scores and individual frequencies, different joint guarantees."""
import csv
import json
import unittest

from oracle import check_report, enumerate_plans
from pair_oracle import check_pair
from support import ROOT, success


class Mornings(unittest.TestCase):
    def test_equal_individual_numbers_hide_different_joint_decisions(self):
        signatures = []
        for name, loss, count, expected in [
            ("one", 2, "0", {("A", "C"), ("E", "B", "D")}),
            ("two", 0, "1", {("B", "C"), ("E", "A", "D")}),
        ]:
            path = ROOT / "examples" / f"morning-{name}.csv"
            with path.open(encoding="utf-8", newline="") as stream:
                rows = [dict(r, priority=int(r["priority"])) for r in csv.DictReader(stream)]
            signatures.append([(r["id"], r["priority"], r["start"] if r["id"] in ("A", "D") else None,
                                r["end"] if r["id"] in ("A", "D") else None) for r in rows])
            plans = enumerate_plans(rows)
            self.assertEqual({ids for score, ids in plans if score == 8}, expected)
            for row in rows:
                basic = json.loads(success(self, str(path), "--explain", row["id"], "--format", "json"))
                check_report(self, rows, basic, row["id"])
                self.assertEqual((basic["score"], basic["plans"]), (8, "2"))
                self.assertTrue(all(r["in_optima"] == "1" for r in basic["requests"]))
                for side in ("with", "without"):
                    self.assertEqual(basic["explanation"][side]["loss"], 0)
            pair = json.loads(success(self, str(path), "--pair", "A", "D",
                                      "--format", "json", entry=ROOT / "paircheck.py"))
            check_pair(self, rows, ("A", "D"), pair)
            self.assertEqual(pair["single_losses"], [0, 0])
            self.assertEqual((pair["current"]["loss"], pair["current"]["joint_plans"]), (loss, count))
        self.assertEqual(signatures[0], signatures[1])
