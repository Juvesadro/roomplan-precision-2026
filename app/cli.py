"""Shared command boundary for the source checkout and portable ZIP application."""
import argparse
from importlib.resources import files
import sys

from .intake import parse, read_source
from .output import render
from .planning import solve


class Once(argparse.Action):
    """Refuse ambiguous repetitions, including --option=value syntax."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"{option_string} may only occur once")
        setattr(namespace, self.dest, True if self.nargs == 0 else values)


def arguments():
    parser = argparse.ArgumentParser(
        prog="roomplan", allow_abbrev=False,
        description="Maximize total priority for one room. Explain ties and costly requests.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("file", nargs="?", help="UTF-8 .csv or .json file, or - for stdin")
    source.add_argument("--demo", action=Once, nargs=0, help="use the studio example and explain C by default")
    parser.add_argument("--input-format", action=Once, choices=("csv", "json"), help="required for stdin only")
    parser.add_argument("--format", action=Once, choices=("text", "json", "html"), help="output format (default: text)")
    parser.add_argument("--explain", action=Once, metavar="ID", help="show best schedules with and without this request")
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
    return render(solve(parse(payload, kind), focus), args.format or "text")


def main():
    parser = arguments()
    args = parser.parse_args()
    try:
        text = execute(args, sys.stdin.buffer)
    except (ValueError, OSError) as exc:
        message = "could not read input" if isinstance(exc, OSError) else str(exc)
        parser.error(message)
    sys.stdout.buffer.write(text.encode("utf-8"))
