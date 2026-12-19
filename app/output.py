"""Text, HTML and machine-readable views of exactly the same result."""
import json

from .report import page


def plain(report):
    index = {row["id"]: row for row in report["requests"]}
    n = len(report["chosen"])
    unit = "point" if report["score"] == 1 else "points"
    noun = "plan" if report["plans"] == "1" else "plans"
    lines = ["ROOMPLAN   /   ONE ROOM",
             f'{report["score"]} priority {unit}   |   {report["plans"]} optimal {noun}'
             f'   |   {n} of {len(index)} requests scheduled',
             "", "ONE OPTIMAL SCHEDULE"]
    if not n:
        lines.append("  No requests. The empty schedule is the only plan.")
    for key in report["chosen"]:
        row = index[key]
        lines.append(f'  {row["start"]}-{row["end"]}   {key}   {row["title"]}   (+{row["priority"]})')
    if index:
        lines.extend(["", "ACROSS ALL OPTIMAL PLANS"])
    for row in report["requests"]:
        explanation = f'{row["in_optima"]}/{report["plans"]} {noun}'
        if row["loss_if_required"]:
            explanation += f'   loss if required = {row["loss_if_required"]}'
        lines.append(f'  {row["status"]:<10} {row["id"]}   {row["title"]}   {explanation}')
    focus = report["explanation"]
    if focus:
        key = focus["id"]
        lines.extend(["", f'WHAT IF   /   {key}   {index[key]["title"]}'])
        for branch in ("with", "without"):
            condition = focus[branch]
            route = " -> ".join(condition["chosen"]) or "(empty)"
            unit = "point" if condition["score"] == 1 else "points"
            lines.append(f'  {branch:<8} {key}   {condition["score"]} {unit}   '
                         f'loss {condition["loss"]}   best plans {condition["plans"]}   {route}')
    return "\n".join(lines) + "\n"


def render(report, fmt):
    if fmt == "json":
        return json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if fmt == "html":
        return page(report)
    return plain(report)
