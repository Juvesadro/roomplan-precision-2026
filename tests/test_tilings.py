"""A full-size instance with an exact counting proof independent of the planner."""
import json
from math import comb
import unittest

from support import csv_bytes, request, success


class TilingCount(unittest.TestCase):
    def test_2048_overlapping_requests_and_reversed_input(self):
        # Every unit of covered time earns the same amount. An optimum therefore
        # tiles all 1,024 minutes with one- or two-minute bookings. The last
        # request spans the whole period but earns only two minutes' worth.
        n, unit = 1024, 500_000_000
        rows = [request(f"M{i:04d}", i, i+1, unit) for i in range(n)]
        rows += [request(f"D{i:04d}", i, i+2, 2*unit) for i in range(n-1)]
        rows.append(request("X", 0, n, 2*unit))
        self.assertEqual(len(rows), 2048)

        # With d doubles, choose their positions in a sequence of n-d tiles.
        exact = sum(comb(n-d, d) for d in range(n//2 + 1))
        # A tiling starts with a single or a double. Count the remaining tilings
        # for each shorter length to check appearances in every time range.
        ways = [1, 1]
        for size in range(2, n+1):
            ways.append(ways[size-1] + ways[size-2])
        self.assertEqual(ways[n], exact)

        args = ["--format", "json", "--explain", "M0512"]
        text = success(self, "-", "--input-format", "json", *args, data=json.dumps(rows).encode())
        reverse = success(self, "-", "--input-format", "csv", *args, data=csv_bytes(rows[::-1]))
        self.assertEqual(text, reverse)
        answer = json.loads(text)
        score = n * unit
        self.assertEqual((answer["score"], answer["plans"]), (score, str(exact)))
        pairs = [f"D{i:04d}" for i in range(0, n, 2)]
        self.assertEqual(answer["chosen"], pairs)

        table = {r["id"]: r for r in answer["requests"]}
        self.assertEqual(len(table), len(rows))
        for i, row in enumerate(rows[:-1]):
            start, length = (i, 1) if i < n else (i-n, 2)
            support = ways[start] * ways[n-start-length]
            item = table[row["id"]]
            self.assertEqual(item["in_optima"], str(support))
            self.assertEqual((item["status"], item["best_with"], item["loss_if_required"]),
                             ("sometimes", score, 0))
        outlier = table["X"]
        self.assertEqual((outlier["status"], outlier["in_optima"], outlier["best_with"],
                          outlier["loss_if_required"]), ("never", "0", 2*unit, score-2*unit))

        # Fixing the central single leaves 512 minutes before and 511 after.
        count = ways[512] * ways[511]
        forced = pairs[:256] + ["M0512", "M0513"] + pairs[257:]
        self.assertEqual(answer["explanation"], {
            "id": "M0512",
            "with": {"score": score, "loss": 0, "plans": str(count), "chosen": forced},
            "without": {"score": score, "loss": 0, "plans": str(exact-count), "chosen": pairs},
        })
