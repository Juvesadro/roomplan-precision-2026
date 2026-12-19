"""Optional two-request comparison. The original Roomplan CLI stays independent."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
# Isolated Python omits the script directory. Use the source checkout or
# the unmodified portable application shipped beside this companion.
sys.path.insert(0, str(HERE))
if not (HERE / "app" / "planning.py").is_file():
    sys.path.insert(0, str(HERE / "roomplan.pyz"))

from app.cli import Once
from app.intake import parse, read_source
from pairlogic import analyze


def parser():
    cli = argparse.ArgumentParser(prog="paircheck", allow_abbrev=False,
                                  description="What would it cost to book both requests?")
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("file", nargs="?", help=".csv, .json or - for stdin")
    source.add_argument("--demo", action=Once, nargs=0, help="four bookings, A and D by default")
    cli.add_argument("--pair", action=Once, nargs=2, metavar=("LEFT", "RIGHT"))
    cli.add_argument("--input-format", action=Once, choices=("csv", "json"), help="stdin only")
    cli.add_argument("--format", action=Once, choices=("text", "json", "html"), help="default text")
    return cli


def report(args, stream):
    if args.demo:
        if args.input_format:
            raise ValueError("--input-format is only for stdin (-)")
        data, kind = (HERE / "pair-demo.csv").read_bytes(), "csv"
        ids = args.pair or ["A", "D"]
    else:
        if not args.pair:
            raise ValueError("provide two IDs using --pair LEFT RIGHT")
        data, kind = read_source(args.file, args.input_format, stream)
        ids = args.pair
    return analyze(parse(data, kind), ids)


def as_text(result):
    a, b = result["pair"]
    now = result["current"]
    first, second = result["single_losses"]
    lines = [f"PAIR CHECK   /   {a} + {b}",
             f'Best score {now["score"]}   |   optimal plans {now["plans"]}',
             f"Loss for requiring one booking   {a} = {first}   {b} = {second}"]
    for label, key in (("Neither", "neither"), (a+" only", "left"), (b+" only", "right"),
                       ("Both", "both")):
        group = result["groups"][key]
        if group is None:
            lines.append("Both   impossible because the times overlap")
        else:
            route = " -> ".join(group["chosen"]) or "(empty)"
            lines.append(f'{label}   score {group["score"]}   best plans {group["plans"]}   {route}')
    if now["loss"] is not None:
        lines.append(f'Loss for requiring both = {now["loss"]}   |   '
                     f'joint optimal plans {now["joint_plans"]}/{now["plans"]}')
        lines.append("Hypothetical increases only. All other priorities stay fixed.")
        for key, goal in (("at_least_one", "at least one"), ("every", "every")):
            plan = result[key]
            if plan is None:
                detail = "unreachable within the priority limits"
            elif plan["left_min"] == plan["left_max"]:
                left = plan["left_min"]
                detail = f'total +{plan["total"]}, {a} +{left}, {b} +{plan["total"]-left}'
            else:
                detail = (f'total +{plan["total"]}, {a} +{plan["left_min"]} to +{plan["left_max"]}, '
                          f'{b} gets the rest')
            lines.append(f"Both in {goal} optimal plan   {detail}")
    return "\n".join(lines) + "\n"


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        result = report(args, sys.stdin.buffer)
    except (OSError, ValueError) as exc:
        cli.error("could not read input" if isinstance(exc, OSError) else str(exc))
    if args.format == "json":
        text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    elif args.format == "html":
        from pairview import render
        text = render(result)
    else:
        text = as_text(result)
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
