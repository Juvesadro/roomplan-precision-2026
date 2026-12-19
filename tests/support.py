"""Inputs and subprocess boundary shared by the acceptance tests."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "app" / "examples"
PYTHON = [sys.executable, "-I", "-B", "-S"]
STUDIO = json.loads((SAMPLE / "studio.json").read_bytes())


def run_cli(*args, data=b"", entry=ROOT, cwd=None):
    return subprocess.run([*PYTHON, str(entry), *args], cwd=cwd, input=data,
                          capture_output=True, timeout=15)


def success(case, *args, **kwargs):
    result = run_cli(*args, **kwargs)
    case.assertEqual((result.returncode, result.stderr), (0, b""))
    return result.stdout.decode("utf-8")


def csv_bytes(rows, fields=("id", "title", "start", "end", "priority")):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def minute(m):
    h, mm = divmod(m, 60)
    return f"{h:02d}:{mm:02d}"


def request(key, start, end, priority):
    return dict(id=key, title="Request " + key, start=minute(start),
                end=minute(end), priority=priority)
