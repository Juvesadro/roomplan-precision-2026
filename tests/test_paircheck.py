"""Run the optional pair analysis against enumeration and actual subprocesses."""
import io
from itertools import combinations, product
import json
import random
import sys
import unittest

from pair_oracle import check_pair
from support import ROOT, STUDIO, csv_bytes, request, run_cli, success

sys.path.insert(0, str(ROOT))
from paircheck import parser, report
from pairlogic import evaluate

ENTRY = ROOT / "paircheck.py"
DEMO = [dict(request(k, s, e, p), title=title) for k, s, e, p, title in (
    ("A", 540, 600, 3, "Opening interview"), ("B", 540, 660, 5, "Recording class"),
    ("C", 600, 720, 5, "Sound workshop"), ("D", 660, 720, 3, "Closing interview"))]


class PairProof(unittest.TestCase):
    def test_small_interval_families_every_pair(self):
        universe = [request(f"R{i}", a, b, weight) for i, ((a, b), weight) in
                    enumerate(product(combinations((0, 1, 2, 1440), 2), (1, 2)))]
        cli = parser()
        cases = 0
        for size in range(2, 6):
            for rows in combinations(universe, size):
                data = json.dumps(rows).encode()
                for pair in combinations([r["id"] for r in rows], 2):
                    with self.subTest(rows=[r["id"] for r in rows], pair=pair):
                        args = cli.parse_args(["-", "--input-format", "json", "--pair", *pair])
                        result = report(args, io.BytesIO(data))
                        check_pair(self, rows, pair, result)
                        cases += 1
        self.assertEqual(cases, 11616)

    def test_all_weight_changes_demo_touching_and_limits(self):
        for rows, pair in [(DEMO, ("A", "D")), (DEMO, ("B", "C")),
                           (STUDIO, ("B", "A")), (STUDIO, ("C", "D"))]:
            self.check(rows, pair)
        # One long request competes with the two touching requests. Some
        # minimum-cost splits hit a cap and cannot simply be shared equally.
        for weight in (3, 5, 6, 12):
            self.check([request("A", 0, 1, 1), request("D", 1, 2, 2),
                        request("X", 0, 2, weight)], ("A", "D"))
        for extra in (0, 1, 2, 3):
            # One/both alternatives cost the full 10^9. The right-only family
            # can beat the pair even with both tested requests at the cap.
            rows = [request("A", 0, 2, 10**9-2), request("D", 2, 4, 10**9-1),
                    request("B", 0, 1, 10**9-2), request("C", 1, 2, 1+extra)]
            self.check(rows, ("A", "D"))
            self.check(rows[::-1], ("D", "A"))

    def test_seeded_irregular_gaps_and_priority_ceilings(self):
        rng = random.Random(20261219)
        for i in range(96):
            rows = []
            for j in range(rng.randint(2, 8)):
                a, b = sorted(rng.sample((0, 7, 18, 60, 65, 713, 721, 1439, 1440), 2))
                weight = rng.randint(1, 5) if i % 2 else 10**9-rng.randrange(7)
                rows.append(request(f"Q{j}", a, b, weight))
            pair = rng.sample([r["id"] for r in rows], 2)
            with self.subTest(case=i, pair=pair):
                self.check(rows, pair)

    def check(self, rows, pair):
        args = parser().parse_args(["-", "--input-format", "csv", "--pair", *pair])
        result = report(args, io.BytesIO(csv_bytes(rows)))
        check_pair(self, rows, pair, result, lambda x, y: evaluate(result["groups"], x, y))


class PairCLI(unittest.TestCase):
    def test_actual_demo_and_reordered_stdin(self):
        args = ["--format", "json"]
        text = success(self, "--demo", *args, entry=ENTRY)
        answer = json.loads(text)
        check_pair(self, DEMO, ("A", "D"), answer)
        self.assertEqual(answer["single_losses"], [0, 0])
        self.assertEqual(answer["current"]["loss"], 2)
        self.assertEqual(answer["at_least_one"], dict(total=4, left_min=2, left_max=2))
        self.assertEqual(answer["every"], dict(total=6, left_min=3, left_max=3))
        self.assertEqual(text, success(self, "-", "--input-format", "json", "--pair", "A", "D",
                                       *args, data=json.dumps(DEMO[::-1]).encode(), entry=ENTRY))
        self.assertEqual(text, success(self, str(ROOT/"pair-demo.csv"), "--pair", "A", "D",
                                       *args, entry=ENTRY))
        normal = success(self, "--demo", entry=ENTRY)
        self.assertIn("Both in at least one optimal plan   total +4, A +2, D +2", normal)
        self.assertIn("Both in every optimal plan   total +6, A +3, D +3", normal)
        self.assertIn("impossible", success(self, "--demo", "--pair", "A", "B", entry=ENTRY))

    def test_rejections_before_any_output(self):
        for args, data in [
            (["--demo", "--pair", "A", "A"], b""),
            (["--demo", "--pair", "A", "Z"], b""),
            (["--demo", "--pair", "A"], b""),
            (["--demo", "--pair", "A", "D", "--pair", "B", "C"], b""),
            (["--demo", "--input-format", "json"], b""),
            (["--demo", "--format", "json", "--format", "text"], b""),
            (["-", "--input-format", "json"], b"[]"),
            (["-", "--input-format", "csv", "--pair", "A", "D"], csv_bytes(DEMO+[DEMO[0]])),
            (["-", "--input-format", "json", "--pair", "A", "D"], b'[{"id":"a","id":"b"}]'),
            (["-", "--input-format", "csv", "--pair", "A", "D"], b"X"*1_048_577),
        ]:
            with self.subTest(args=args):
                out = run_cli(*args, entry=ENTRY, data=data)
                self.assertEqual((out.returncode, out.stdout), (2, b""))
                self.assertIn(b"error:", out.stderr)
                self.assertNotIn(b"Traceback", out.stderr)

    def test_maximum_size_known_product(self):
        rows = [request(f"{i}{key}", i, i+1, 10**9-1) for i in range(1024) for key in "AB"]
        result = json.loads(success(self, "-", "--input-format", "csv", "--format", "json",
                                    "--pair", "1A", "1023B", entry=ENTRY, data=csv_bytes(rows)))
        self.assertEqual(result["current"]["plans"], str(2**1024))
        self.assertEqual(result["current"]["joint_plans"], str(2**1022))
        self.assertEqual(result["current"]["score"], 1024*(10**9-1))
        self.assertEqual(result["at_least_one"]["total"], 0)
        self.assertEqual(result["every"], dict(total=2, left_min=1, left_max=1))
