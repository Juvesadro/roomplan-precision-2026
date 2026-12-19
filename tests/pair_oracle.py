"""Reference by exhaustive subset and weight search. No application imports."""
from itertools import product

from oracle import enumerate_plans

NAMES = ("neither", "left", "right", "both")


def check_pair(case, rows, pair, result, measure=None):
    """Only for tiny instances with small weights or small remaining headroom."""
    left, right = pair
    ref = enumerate_plans(rows)
    indexed = sorted(rows, key=lambda row: (row["end"], row["start"], row["id"]))
    bit = {r["id"]: 1 << i for i, r in enumerate(indexed)}
    plans = [(points, ids, left in ids, right in ids) for points, ids in ref]
    families = {name: [] for name in NAMES}
    for score, ids, a, b in plans:
        families[NAMES[a + 2*b]].append((score, ids))
    case.assertEqual(result["pair"], list(pair))
    case.assertEqual(result["requests"], sorted(rows, key=lambda r: (r["start"], r["end"], r["id"])))
    case.assertEqual(set(result["groups"]), set(NAMES))
    for name in NAMES:
        choices = families[name]
        expected = None
        if choices:
            top = max(s for s, _ in choices)
            tied = [ids for s, ids in choices if s == top]
            example = min(tied, key=lambda ids: sum(bit[i] for i in ids))
            expected = dict(score=top, plans=str(len(tied)), chosen=list(example))
        case.assertEqual(result["groups"][name], expected)
    best = max(v for v, _ in ref)
    case.assertEqual(result["single_losses"],
                     [best - max(v for v, ids in ref if k in ids) for k in pair])

    caps = [10**9-next(j["priority"] for j in rows if j["id"] == k) for k in pair]
    case.assertEqual(result["caps"], caps)
    # Beyond all other priorities combined, one more point already beats
    # every schedule dropping this booking, with the other booking held fixed.
    # No cheapest solution needs a larger increase on either side.
    limit = 1 + sum(r["priority"] for r in rows if r["id"] not in pair)
    bounds = [min(limit, available) for available in caps]
    if max(bounds) > 40:
        raise AssertionError("This reference only handles small bounded searches")
    answers = {"at_least_one": [], "every": []}
    for x, y in product(*(range(v+1) for v in bounds)):
        # Score each feasible subset again under the new priorities.
        rescored = [(v + a*x + b*y, a, b) for v, _, a, b in plans]
        high = max(t[0] for t in rescored)
        winners = [(a, b) for v, a, b in rescored if v == high]
        both_count = sum(a and b for a, b in winners)
        if both_count:
            answers["at_least_one"].append((x+y, x))
            if both_count == len(winners):
                answers["every"].append((x+y, x))
        if (x == y == 0) or measure:
            observed = result["current"] if x == y == 0 else measure(x, y)
            groups = {}
            for v, a, b in rescored:
                key = NAMES[a + 2*b]
                groups[key] = max(v, groups.get(key, -1))
            status = "all" if both_count == len(winners) else "some" if both_count else "none"
            if "both" not in groups:
                status = "overlap"
            expected = dict(status=status, score=high, scores=groups, plans=str(len(winners)),
                            joint_plans=str(both_count),
                            winners=[k for k in NAMES if groups.get(k) == high],
                            loss=high-groups["both"] if "both" in groups else None)
            case.assertEqual(observed, expected)
    for goal, possible in answers.items():
        if not possible:
            case.assertIsNone(result[goal])
        else:
            cost = min(t for t, _ in possible)
            values = [x for t, x in possible if t == cost]
            case.assertEqual(values, list(range(min(values), max(values)+1)))
            case.assertEqual(result[goal], dict(total=cost, left_min=min(values), left_max=max(values)))
