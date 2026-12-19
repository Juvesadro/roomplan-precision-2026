"""Read back the pair report and try a fresh portable build as a user would."""
from html import escape
from itertools import product
import json
from pathlib import Path
import re
import tempfile
import unittest
from zipfile import ZipFile

from oracle import enumerate_plans
from support import ROOT, csv_bytes, request, run_cli, success
from test_paircheck import DEMO, ENTRY


class PairView(unittest.TestCase):
    def test_all_demo_cells_match_rescored_subsets(self):
        html = success(self, "--demo", "--format", "html", entry=ENTRY)
        self.assertIn("Why two increases?", html)
        self.assertIn("A +2 and D +2", html)
        self.assertIn("A +3 and D +3", html)
        self.assertIn("input:checked+label+.result", html)
        self.assertEqual(html.count(" checked"), 1)
        self.assertIn('id="p0-0" type="radio" name="scenario" checked', html)
        cells = re.findall(r'<label for="p(\d+)-(\d+)" class="(\w+)">(\w+)</label>\s*'
                           r'<article .*?>(.*?)</article>', html, re.S)
        self.assertEqual([(int(y), int(x)) for x, y, *_ in cells], list(product(range(4), repeat=2)))
        for x, y, state, label, panel in cells:
            changed = [dict(r, priority=r["priority"] + {"A": int(x), "D": int(y)}.get(r["id"], 0))
                       for r in DEMO]
            plans = enumerate_plans(changed)
            top = max(score for score, _ in plans)
            winners = [ids for score, ids in plans if score == top]
            joint = sum("A" in ids and "D" in ids for ids in winners)
            expected = "none" if not joint else "all" if joint == len(winners) else "some"
            self.assertEqual((state, label), (expected, expected.title()))
            self.assertIn(f">{joint} of {len(winners)}\n", panel)
            rows = re.findall(r'<tr class="(\w+)"><th>(.*?)</th>\s*<td>(.*?)</td>'
                              r'<td>(.*?)</td><td>(\d+)</td></tr>', panel)
            self.assertEqual([r[1] for r in rows], ["A only", "D only", "Both", "Neither"])
            for (status, name, chosen, tag, shown), flags in zip(rows, [(1, 0), (0, 1), (1, 1), (0, 0)]):
                group = [(s, ids) for s, ids in plans if ("A" in ids, "D" in ids) == flags]
                local = max(s for s, _ in group)
                self.assertIn((int(shown), tuple(chosen.split(" → "))), group)
                self.assertEqual(int(shown), local)
                self.assertEqual((status == "winner", "Best" in tag), (local == top, local == top))
                if name == "Both":
                    self.assertIn(f">Loss {top-local}<", panel)

    def test_escaped_title_and_no_interaction_when_times_overlap(self):
        title = '</style><script>alert("123")</script>&'
        rows = [dict(DEMO[0], title=title), DEMO[1]]
        html = success(self, "-", "--input-format", "json", "--pair", "A", "B", "--format", "html",
                       data=json.dumps(rows).encode(), entry=ENTRY)
        self.assertIn(escape(title), html)
        self.assertIn("These times overlap", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotRegex(html.lower(), r"<(script|input|label|article|iframe|img|link|form)\b")
        self.assertNotIn("Smallest combined increase", html)

    def test_legal_grid_and_unreachable_case(self):
        rows = [request("A", 0, 2, 10**9), request("D", 2, 4, 10**9),
                request("Y", 0, 1, 10**9), request("Z", 1, 2, 1)]
        html = success(self, "-", "--input-format", "csv", "--pair", "A", "D", "--format", "html",
                       data=csv_bytes(rows), entry=ENTRY)
        self.assertEqual(html.count("Out of range"), 2)
        self.assertEqual(re.findall(r'<label for="(.*?)"', html), ["p0-0"])


class PortablePair(unittest.TestCase):
    def test_detached_archive_and_original_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            runs = [base / "one", base / "second run"]
            for folder in runs:
                folder.mkdir()
                (folder / "dist").mkdir()
                (folder / "dist" / "unrelated.txt").write_text("exclude me")
                success(self, entry=ROOT / "build_pairs.py", cwd=folder)
            first, second = [d / "dist" / "roomplan-pairs-demo.zip" for d in runs]
            self.assertEqual(first.read_bytes(), second.read_bytes())
            success(self, entry=ROOT / "build.py", cwd=base)
            originals = {p.name: p.read_bytes() for p in (base / "dist").iterdir()}
            additions = {"paircheck.py", "pairlogic.py", "pairview.py", "pairview.css", "pair-demo.csv"}
            examples = {"morning-" + n + ext for n in ("one", "two") for ext in (".csv", ".html")}
            offline = base / "extracted"
            with ZipFile(first) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertEqual(len(bundle.namelist()), 16)
                self.assertEqual(set(bundle.namelist()), set(originals) | additions | examples | {"pair-demo.html"})
                for name, data in originals.items():
                    self.assertEqual(bundle.read(name), data)
                for name in additions:
                    self.assertEqual(bundle.read(name), (ROOT / name).read_bytes())
                bundle.extractall(offline)
            entry = offline / "paircheck.py"
            for kind in ("text", "json", "html"):
                args = ["--demo", "--format", kind]
                actual = success(self, *args, entry=entry, cwd=base)
                self.assertEqual(actual, success(self, *args, entry=ENTRY))
                if kind == "html":
                    self.assertEqual(actual.encode(), (offline / "pair-demo.html").read_bytes())
            for name in ("morning-one", "morning-two"):
                source = ROOT / "examples" / (name + ".csv")
                self.assertEqual(source.read_bytes(), (offline / source.name).read_bytes())
                page = success(self, str(source), "--pair", "A", "D", "--format", "html", entry=ENTRY)
                self.assertEqual(page.encode(), (offline / (name + ".html")).read_bytes())
            normal = success(self, "pair-demo.csv", "--pair", "A", "D", entry=entry, cwd=offline)
            self.assertEqual(normal, success(self, "--demo", entry=ENTRY))
            args = ["-", "--input-format", "json", "--pair", "A", "D", "--format", "html"]
            invalid = run_cli(*args, entry=entry, data=b'[{"id":"A","id":"B"}]', cwd=offline)
            self.assertEqual((invalid.returncode, invalid.stdout), (2, b""))
            self.assertIn(b"duplicate", invalid.stderr)
