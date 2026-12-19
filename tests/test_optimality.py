"""Compare the production CLI handler against enumeration on small instances."""
import io
import json
from itertools import combinations, product
import random
import sys
import unittest

from oracle import check_report
from support import ROOT, STUDIO, csv_bytes, request

sys.path.insert(0, str(ROOT))
from app.cli import arguments, execute


class Optimality(unittest.TestCase):
    def setUp(self):
        self.parser = arguments()

    def verify(self, rows, focus=None, kind="json"):
        data = csv_bytes(rows) if kind == "csv" else json.dumps(rows).encode("utf-8")
        args = ["-", "--input-format", kind, "--format", "json"]
        if focus is not None:
            args.extend(["--explain", focus])
        report = json.loads(execute(self.parser.parse_args(args), io.BytesIO(data)))
        check_report(self, rows, report, focus)
        return report

    def test_all_4096_subsets_of_four_endpoints_two_weights(self):
        universe = [request(f"R{i}", start, end, w) for i, ((start, end), w) in
                    enumerate(product(combinations((0, 1, 2, 1440), 2), (1, 2)))]
        self.assertEqual(len(universe), 12)
        for mask in range(1 << len(universe)):
            rows = [row for i, row in enumerate(universe) if mask & (1 << i)]
            focus = rows[mask % len(rows)]["id"] if rows else None
            with self.subTest(mask=mask):
                self.verify(rows, focus)

    def test_deterministic_mixed_cases_both_formats_and_permutations(self):
        rng = random.Random(1949)
        for trial in range(96):
            with self.subTest(trial=trial):
                rows = []
                for index in range(rng.randrange(1, 11)):
                    start, end = sorted(rng.sample([0, 5, 7, 75, 720, 780, 910, 1440], 2))
                    rows.append(request(f"X{index}", start, end, rng.choice((1, 2, 3, 5, 10**9))))
                focus = rng.choice(rows)["id"]
                first = self.verify(rows, focus)
                rng.shuffle(rows)
                self.assertEqual(self.verify(rows, focus, "csv"), first)

    def test_greedy_traps_and_every_forced_branch(self):
        # Earliest finish gets 1 + 3, taking the highest weight gets 5.
        # The best compatible pair instead gives 3 + 3.
        trap = [request("A", 1, 3, 1), request("B", 0, 5, 3),
                request("C", 5, 10, 3), request("D", 0, 10, 5)]
        self.assertEqual(self.verify(trap)["chosen"], ["B", "C"])
        for rows in (trap, STUDIO, [request("A", 0, 1440, 1)]):
            for row in rows:
                with self.subTest(n=len(rows), key=row["id"]):
                    self.verify(rows, row["id"])

    def test_support_is_product_of_independent_ties_on_both_sides(self):
        rows = [request(k, 0, 1, 1) for k in "AB"]
        rows += [request(k, 1, 2, 2) for k in "CD"]
        rows += [request(k, 2, 3, 3) for k in "EFG"]
        report = self.verify(rows, "C")
        self.assertEqual(report["plans"], "12")
        self.assertEqual(report["explanation"]["with"]["plans"], "6")
