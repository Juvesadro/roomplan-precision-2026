"""One data contract for CSV and JSON. Parsing is atomic and bounded."""
import csv
import io
import json
import re
from pathlib import Path

from .planning import Request

MAX_BYTES = 1_048_576
MAX_ROWS = 2_048
MAX_PRIORITY = 1_000_000_000
FIELDS = {"id", "title", "start", "end", "priority"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}")
CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
DECIMAL = re.compile(r"[1-9][0-9]{0,9}")
# Enforce balanced, doubled quotes. csv.reader alone accepts a quote in a bare field.
CELL = r'(?:[^,"\r\n]*|"(?:[^"\r\n]|"")*")'
RECORD = re.compile(CELL + r'(?:,' + CELL + r'){4}')


def read_source(name, kind, stdin):
    if name == "-":
        if not kind:
            raise ValueError("stdin needs --input-format csv or --input-format json")
        return stdin.read(MAX_BYTES + 1), kind
    if kind:
        raise ValueError("--input-format is only for stdin (-)")
    path = Path(name)
    suffix = path.suffix.lower()
    if suffix not in (".csv", ".json"):
        raise ValueError("expected a .csv or .json file")
    if not path.is_file():
        raise ValueError("input file missing or not a regular file")
    with path.open("rb") as stream:
        return stream.read(MAX_BYTES + 1), suffix[1:]


def _csv_rows(text):
    header = None
    for line_no, raw in enumerate(io.StringIO(text, newline=None), 1):
        line = raw.removesuffix("\n")
        # Even five fully quoted maximal fields use fewer than 256 characters.
        if len(line) > 256 or not RECORD.fullmatch(line):
            raise ValueError(f"CSV line {line_no} needs five well-quoted fields on one line")
        values = next(csv.reader([line], strict=True))
        if header is None:
            if set(values) != FIELDS:
                raise ValueError("CSV header must name id, title, start, end, priority once each")
            header = values
        else:
            item = dict(zip(header, values))
            if not DECIMAL.fullmatch(item["priority"]):
                raise ValueError(f"CSV line {line_no} needs an unsigned priority without leading zeros")
            item["priority"] = int(item["priority"])
            yield item
    if header is None:
        raise ValueError("empty CSV needs a header")


def _object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key")
    return data


def _reject_number(_):
    raise ValueError("JSON numbers must be finite integers without decimals or exponents")


def _small_int(token):
    if not DECIMAL.fullmatch(token):
        raise ValueError("JSON priority must be a positive integer up to 1000000000")
    return int(token)


def _bound_depth(text):
    """Reject nested containers before asking the recursive decoder to parse.

    A valid request needs only an outer array and a flat object. Ignore
    brackets inside strings, including after an escaped quote. json.loads
    remains responsible for the actual syntax and matching delimiters.
    """
    depth = 0
    quoted = escaped = False
    for char in text:
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char in "[{":
            depth += 1
            if depth > 2:
                raise ValueError("JSON nesting exceeds an array of flat objects")
        elif not quoted and char in "]}":
            depth -= 1
            if depth < 0:
                raise ValueError("invalid JSON closing delimiter")


def _json_rows(text):
    _bound_depth(text)
    try:
        rows = json.loads(text, object_pairs_hook=_object, parse_int=_small_int,
                          parse_float=_reject_number, parse_constant=_reject_number)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from None
    if type(rows) is not list:
        raise ValueError("expected a JSON array of request objects")
    return rows


def _minutes(raw, field):
    if field == "end" and raw == "24:00":
        return 1440
    if not isinstance(raw, str) or not CLOCK.fullmatch(raw):
        raise ValueError(f"{field} must be a valid HH:MM time")
    return int(raw[:2]) * 60 + int(raw[-2:])


def _request(row):
    if type(row) is not dict or row.keys() != FIELDS:
        raise ValueError("expected exactly id, title, start, end, priority")
    key, title, priority = row["id"], row["title"], row["priority"]
    if not isinstance(key, str) or not ID.fullmatch(key):
        raise ValueError("id requires 1 to 32 ASCII letters, digits, hyphens or underscores, starting alphanumeric")
    if not isinstance(title, str) or not 1 <= len(title) <= 80 or not title.isprintable() or title != title.strip():
        raise ValueError("title requires 1 to 80 printable characters without outer spaces")
    if type(priority) is not int or not 1 <= priority <= MAX_PRIORITY:
        raise ValueError("priority must be an integer from 1 to 1000000000")
    start, end = _minutes(row["start"], "start"), _minutes(row["end"], "end")
    if end <= start:
        raise ValueError("end must be later than start on the same day")
    return Request(key, title, start, end, priority)


def parse(payload, kind):
    if len(payload) > MAX_BYTES:
        raise ValueError(f"input exceeds {MAX_BYTES} bytes")
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("input must be UTF-8") from None
    rows = _csv_rows(text) if kind == "csv" else _json_rows(text)
    result, seen = [], set()
    for number, row in enumerate(rows, 1):
        if number > MAX_ROWS:
            raise ValueError(f"maximum {MAX_ROWS} requests")
        try:
            job = _request(row)
            if job.id in seen:
                raise ValueError("duplicate request id")
        except ValueError as exc:
            raise ValueError(f"record {number} • {exc}") from None
        result.append(job)
        seen.add(job.id)
    return result
