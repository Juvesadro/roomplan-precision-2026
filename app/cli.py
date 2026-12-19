"""Shared command boundary for the source checkout and portable ZIP application."""
import argparse
from importlib.resources import files
import sys

from .intake import parse, read_source
from .output import render
from .planning import solve


def arguments():
    parser = argparse.ArgumentParser(
        prog="roomplan", allow_abbrev=False,
        description="Maximize total priority for one room. Explain ties and costly requests.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("file", nargs="?", help="UTF-8 .csv or .json file, or - for stdin")
    source.add_argument("--demo", action="store_true", help="use the studio example and explain C by default")
    parser.add_argument("--input-format", choices=("csv", "json"), help="required for stdin only")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="output format")
    parser.add_argument("--explain", metavar="ID", help="show best schedules with and without this request")
    return parser


def execute(args, stdin):
    if args.demo:
        if args.input_format:
            raise ValueError("--input-format is only for stdin (-)")
        payload = files("app").joinpath("examples").joinpath("studio.csv").read_bytes()
        kind = "csv"
    else:
        payload, kind = read_source(args.file, args.input_format, stdin)
    focus = "C" if args.demo and args.explain is None else args.explain
    return render(solve(parse(payload, kind), focus), args.format)


def main():
    parser = arguments()
    args = parser.parse_args()
    try:
        text = execute(args, sys.stdin.buffer)
    except (ValueError, OSError) as exc:
        message = "could not read input" if isinstance(exc, OSError) else str(exc)
        parser.error(message)
    sys.stdout.buffer.write(text.encode("utf-8"))
