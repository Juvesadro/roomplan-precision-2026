"""Build in two empty directories and run the detached application offline."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from oracle import check_report
from support import PYTHON, ROOT, STUDIO, csv_bytes, request, run_cli, success


class Build(unittest.TestCase):
    def test_reproducible_detached_build_and_real_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            outputs = []
            for name in ("first build", "second build"):
                directory = Path(temp, name)
                directory.mkdir()
                result = subprocess.run([*PYTHON, str(ROOT / "build.py")], cwd=directory,
                                        capture_output=True, timeout=30)
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                outputs.append({p.name: p.read_bytes() for p in (directory / "dist").iterdir()})
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(set(outputs[0]), {"roomplan.pyz", "demo.html", "require-E.html",
                                               "omit-D.html", "studio.csv", "studio.json"})
            products = directory / "dist"
            for key, filename in (("C", "demo.html"), ("D", "omit-D.html"), ("E", "require-E.html")):
                expected = success(self, "--demo", "--explain", key, "--format", "html")
                self.assertEqual(expected.encode(), outputs[0][filename])
            folder = Path(temp, "stand alone")
            folder.mkdir()
            app = folder / "roomplan.pyz"
            shutil.copyfile(products / "roomplan.pyz", app)
            with ZipFile(app) as archive:
                self.assertIsNone(archive.testzip())
                self.assertTrue(all(n == "__main__.py" or n.startswith("app/") for n in archive.namelist()))
            for args, focus in [
                (["--demo"], "C"),
                ([str(products / "studio.csv"), "--explain", "D"], "D"),
                ([str(products / "studio.json"), "--explain", "E"], "E"),
            ]:
                output = success(self, *args, "--format", "json", entry=app, cwd=folder)
                check_report(self, STUDIO, json.loads(output), focus)
            rows = [request("Q", 0, 7, 4), request("X", 0, 8, 6), request("A", 7, 9, 2)]
            for kind, data in (("csv", csv_bytes(rows)), ("json", json.dumps(rows).encode())):
                result = success(self, "-", "--input-format", kind, "--format", "json",
                                 "--explain", "X", data=data, entry=app, cwd=folder)
                check_report(self, rows, json.loads(result), "X")
            for kind, invalid in (("csv", csv_bytes([rows[0], rows[0]])),
                                  ("json", b'[{"id":"x","id":"y"}]')):
                bad = run_cli("-", "--input-format", kind, "--format", "html",
                              data=invalid, entry=app, cwd=folder)
                self.assertEqual((bad.returncode, bad.stdout), (2, b""))
                self.assertIn(b"duplicate", bad.stderr)
                self.assertNotIn(b"Traceback", bad.stderr)
            self.assertEqual(list(folder.iterdir()), [app])
