"""Independent reference for tiny instances. No imports from the planner."""
from itertools import combinations


def enumerate_plans(rows):
    """Check pair conflicts directly, using fixed-width clock strings as times."""
    valid = []
    for size in range(len(rows) + 1):
        for group in combinations(rows, size):
            if any(a["start"] < b["end"] and b["start"] < a["end"]
                   for a, b in combinations(group, 2)):
                continue
            chosen = tuple(r["id"] for r in sorted(group, key=lambda x: x["start"]))
            valid.append((sum(r["priority"] for r in group), chosen))
    return valid


def check_report(case, rows, report, focus=None):
    """Validate every score and witness, including all conditional claims."""
    valid = enumerate_plans(rows)
    # Among equal scores, reject the latest differing (end, start, ID) job.
    # A bit mask ordered by finish is an independent definition of that rule.
    ordered = sorted(rows, key=lambda x: (x["end"], x["start"], x["id"]))
    bits = {row["id"]: 1 << i for i, row in enumerate(ordered)}

    def best(group):
        top = max(value for value, _ in group)
        winners = [plan for value, plan in group if value == top]
        example = min(winners, key=lambda plan: sum(bits[i] for i in plan))
        return top, winners, list(example)

    score, winners, chosen = best(valid)
    expected = {"score": score, "plans": str(len(winners)), "chosen": chosen,
                "requests": [], "explanation": None}
    for row in sorted(rows, key=lambda x: (x["start"], x["end"], x["id"])):
        key = row["id"]
        including = [(v, ids) for v, ids in valid if key in ids]
        in_score, alternatives, witness = best(including)
        count = sum(key in plan for plan in winners)
        status = {0: "never", len(winners): "always"}.get(count, "sometimes")
        expected["requests"].append(dict(row, in_optima=str(count), best_with=in_score,
                                         loss_if_required=score-in_score, status=status))
        if focus == key:
            out_score, fallback, other = best([(v, ids) for v, ids in valid if key not in ids])
            expected["explanation"] = {
                "id": key,
                "with": {"score": in_score, "loss": score-in_score,
                         "plans": str(len(alternatives)), "chosen": witness},
                "without": {"score": out_score, "loss": score-out_score,
                            "plans": str(len(fallback)), "chosen": other},
            }
    case.assertEqual(report, expected)
