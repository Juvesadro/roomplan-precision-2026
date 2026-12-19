"""The public entry point, tested as a new isolated Python process each time."""
import json
from pathlib import Path
import tempfile
import unittest

from oracle import check_report
from support import SAMPLE, STUDIO, csv_bytes, request, run_cli, success

JSON_STDIN = ("-", "--input-format", "json")
CSV_STDIN = ("-", "--input-format", "csv")
ONE = request("X", 0, 1440, 1)
ONE_MIB = 1_048_576


class Cli(unittest.TestCase):
    def reject(self, args, data, *messages):
        result = run_cli(*args, data=data)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        error = result.stderr.decode("utf-8")
        self.assertNotIn("Traceback", error)
        self.assertIn("error:", error)
        for message in messages:
            self.assertIn(message, error)

    def test_help_and_last_minute_booking(self):
        usage = success(self, "--help")
        for option in ("--demo", "--input-format", "--format", "--explain"):
            self.assertIn(option, usage)
        rows = [request("00", 1439, 1440, 1), request("0", 0, 1439, 10**9)]
        report = success(self, *CSV_STDIN, "--explain", "00", "--format", "json",
                         data=csv_bytes(rows))
        check_report(self, rows, json.loads(report), "00")
        self.assertEqual(json.loads(report)["chosen"], ["0", "00"])

    def test_all_studio_choices_via_files_demo_and_stdin(self):
        with tempfile.TemporaryDirectory() as folder:
            for source, payload, focus in [
                (["--demo"], b"", "C"),
                ([str(SAMPLE / "studio.csv")], b"", "D"),
                ([str(SAMPLE / "studio.json")], b"", "E"),
                (CSV_STDIN, csv_bytes(STUDIO), "A"),
                (JSON_STDIN, json.dumps(STUDIO).encode(), "B"),
            ]:
                args = [] if source == ["--demo"] else ["--explain", focus]
                result = success(self, *source, *args, "--format", "json", cwd=folder, data=payload)
                check_report(self, STUDIO, json.loads(result), focus)

    def test_readable_schedule_and_conditional_scores(self):
        demo = success(self, "--demo")
        self.assertIn("9 priority points   |   2 optimal plans", demo)
        self.assertIn("09:00-10:15   C   Studio masterclass   (+5)", demo)
        self.assertIn("10:15-11:00   D   Listening session   (+4)", demo)
        self.assertIn("without  C   9 points   loss 0   best plans 1   A -> B -> D", demo)
        costly = success(self, "--demo", "--explain", "E")
        self.assertIn("with     E   8 points   loss 1   best plans 1   E", costly)
        self.assertIn("without  E   9 points   loss 0   best plans 2   C -> D", costly)
        empty = success(self, *JSON_STDIN, data=b"[]")
        self.assertIn("1 optimal plan   |   0 of 0", empty)
        self.assertNotIn("WHAT IF", empty)

    def test_reordered_columns_bom_quotes_and_maximum_fields(self):
        rows = [dict(ONE, id="A" + "_1-" * 10 + "Z", title='"' * 80, priority=10**9),
                dict(ONE, id="a", title='Köln, "Klang" & 音楽 🎵'),
                dict(ONE, id="A", title='Different case "\\\\\\"[{[]}]')]
        bom = b"\xef\xbb\xbf"
        data = csv_bytes(rows, ["priority", "start", "title", "end", "id"])
        with tempfile.TemporaryDirectory() as folder:
            for name, payload in (("input.CSV", data), ("input.JSON", json.dumps(rows).encode())):
                path = Path(folder, name)
                path.write_bytes(bom + payload)
                output = success(self, str(path), "--format", "json", "--explain", "a")
                check_report(self, rows, json.loads(output), "a")

    def test_empty_schedule_and_exact_byte_limit(self):
        for args, data in [(JSON_STDIN, b"[]" + b" " * (ONE_MIB - 2)), (CSV_STDIN, csv_bytes([]))]:
            check_report(self, [], json.loads(success(self, *args, "--format", "json", data=data)))
        self.reject(JSON_STDIN, b"[]" + b" " * (ONE_MIB - 1), "1048576")
        self.reject(CSV_STDIN, b"\xef\xbb\xbf" + b"x" * (ONE_MIB - 2), "1048576")

    def test_extreme_multiplicity_and_row_limit(self):
        # 1,024 adjacent minutes, two equal options for each.
        rows = [request(f"{i}{key}", i, i+1, 10**9) for i in range(1024) for key in "AB"]
        answer = json.loads(success(self, *CSV_STDIN, "--explain", "512A",
                                    "--format", "json", data=csv_bytes(rows)))
        self.assertEqual(answer["plans"], str(2**1024))
        self.assertEqual(answer["score"], 1024 * 10**9)
        self.assertEqual(answer["chosen"], [f"{i}A" for i in range(1024)])
        self.assertEqual(len(answer["requests"]), 2048)
        for row in answer["requests"]:
            self.assertEqual((row["in_optima"], row["status"]), (str(2**1023), "sometimes"))
            self.assertEqual(row["loss_if_required"], 0)
        for branch, letter in (("with", "A"), ("without", "B")):
            result = answer["explanation"][branch]
            self.assertEqual((result["plans"], result["loss"]), (str(2**1023), 0))
            self.assertEqual(result["chosen"][512], "512" + letter)
        rows.append(ONE)
        self.reject(CSV_STDIN, csv_bytes(rows), "2048")
        self.reject(JSON_STDIN, json.dumps(rows).encode(), "2048")

    def test_bad_cli_arguments_and_missing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            cases = [
                ([], "required"), (["--demo", "also.csv"], "not allowed"),
                (["--demo", "--input-format", "csv"], "only for stdin"),
                (["--demo", "--explain", "x"], "unknown request"),
                (["--demo", "--format", "xml"], "invalid choice"),
                (["--demo", "--expl=C"], "unrecognized arguments"),
                (["--demo", "--format", "json", "--format=text"], "only occur once"),
                (["--demo", "--demo"], "only occur once"),
                (["--demo", "--explain", "A", "--explain", "B"], "only occur once"),
                (["-", "--input-format", "csv", "--input-format", "json"], "only occur once"),
                (["-"], "stdin needs"), (["no.txt"], ".csv or .json"),
                ([str(Path(folder, "absent.csv"))], "missing"),
                ([str(SAMPLE / "studio.csv"), "--input-format", "csv"], "only for stdin"),
            ]
            for args, message in cases:
                with self.subTest(args=args):
                    self.reject(args, b"", message)

    def test_bad_json_containers_and_numbers(self):
        for data, message in [
            (b"", "invalid JSON"), (b"\xff", "UTF-8"), (b"{", "invalid JSON"),
            (b"{}", "array"), (b"null", "array"), (b"[[]]", "exactly"),
            (b'[{"id":"a","\\u0069d":"b"}]', "duplicate JSON key"),
            (b"[" * 3000 + b"]" * 3000, "nesting"),
            (b"[" * (ONE_MIB // 2) + b"]" * (ONE_MIB // 2), "nesting"),
            (b'[{"title":{"wrong":1}}]', "nesting"),
            (b"]", "closing delimiter"),
            (b"[" + b"9" * 10_000 + b"]", "positive integer"),
            (b"[1.0]", "finite integers"), (b"[1e3]", "finite integers"),
            (b"[NaN]", "finite integers"), (b"[-Infinity]", "finite integers"),
        ]:
            with self.subTest(data=data[:40]):
                self.reject(JSON_STDIN, data, message)

    def test_invalid_fields_and_atomic_failure_on_final_record(self):
        for field, values in {
            "id": [None, "", "X", "A" * 33, "é", "-x", "a/b", "a "],
            "title": [False, "", " x", "x ", "x\n", "A" * 81, "a\x00b", "\ud800", "x\u202ey"],
            "start": [False, "9:00", "24:00", "０９:00", "12:60"],
            "end": [None, "00:00", "24:01"],
            "priority": [True, "3", 0, -1, 1_000_000_001, 1.5, None],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    row = dict(ONE, id="Y")
                    row[field] = value
                    if field == "priority" and value == 1.5:
                        message = "finite integers"
                    elif field == "id" and value == "X":
                        message = "duplicate request id"
                    else:
                        message = field
                    self.reject(JSON_STDIN, json.dumps([ONE, row]).encode(), message)
        for row, message in [
            (dict(ONE, start="09:00", end="08:59"), "later"),
            (dict(ONE, extra=""), "exactly"),
            ({k: v for k, v in ONE.items() if k != "end"}, "exactly"),
            (ONE, "duplicate request"),
        ]:
            self.reject(JSON_STDIN, json.dumps([ONE, row]).encode(), "record 2", message)

    def test_bad_csv_structure_numeric_syntax_and_duplicates(self):
        header = csv_bytes([])
        self.reject(CSV_STDIN, b"", "header")
        self.reject(CSV_STDIN, b"id,id,start,end,priority\n", "header")
        self.reject(CSV_STDIN, csv_bytes([ONE, ONE]), "duplicate request")
        for tail in [b"\n", b"a,b,c,d", b"a,b,c,d,e,f", b'X,"x,00:00,24:00,1',
                     b'X,a"b,00:00,24:00,1', b'X,"a"b,00:00,24:00,1',
                     b'X,"a\nb",00:00,24:00,1', b"a" * 300]:
            with self.subTest(tail=tail[:30]):
                self.reject(CSV_STDIN, header + tail, "CSV line 2")
        for token in ["01", "0", "+1", " 1", "1.0", "1E2", "-1", "１"]:
            with self.subTest(token=token):
                self.reject(CSV_STDIN, csv_bytes([dict(ONE, priority=token)]), "priority")
