"""Exact comparison of two booking promises. No changes to the original solver."""
from app.intake import MAX_PRIORITY
from app.planning import Prefix, clock, order


def fits(a, b):
    return a.end <= b.start or b.end <= a.start


def family(others, required):
    """Others excludes both named bookings. Add exactly the named subset."""
    if len(required) == 2 and not fits(*required):
        return None
    free = (job for job in others if all(fits(job, must) for must in required))
    table = Prefix(free)
    best, count = table.best[-1]
    result = sorted(table.witness() + list(required), key=order)
    return dict(score=best + sum(j.priority for j in required),
                plans=str(count), chosen=[j.id for j in result])


def evaluate(groups, x, y):
    """Every member of the same family gains the same priority increment."""
    gains = {"neither": 0, "left": x, "right": y, "both": x + y}
    scores = {k: g["score"] + gains[k] for k, g in groups.items() if g is not None}
    best = max(scores.values())
    winners = [k for k in scores if scores[k] == best]
    count = sum(int(groups[k]["plans"]) for k in winners)
    joint = int(groups["both"]["plans"]) if "both" in winners else 0
    loss = best - scores["both"] if "both" in scores else None
    if loss is None:
        status = "overlap"
    else:
        status = "all" if joint == count else "some" if joint else "none"
    return dict(scores=scores, score=best, plans=str(count), joint_plans=str(joint),
                status=status, loss=loss, winners=winners)


def minimum(groups, caps, margin):
    """Smallest total increase and the full interval of minimizing splits.

    A tie is enough for one optimum (margin 0). For every optimum we must
    strictly beat the three other families (integer margin 1).
    """
    if groups["both"] is None:
        return None
    left_cap, right_cap = caps
    target = groups["both"]["score"]
    # Against right-only, the right increase cancels. Only the left can help.
    x_min = max(0, groups["right"]["score"] - target + margin)
    y_min = max(0, groups["left"]["score"] - target + margin)
    total = max(x_min + y_min, groups["neither"]["score"] - target + margin)
    # Substitute y = total - x into both lower bounds and both caps.
    lo = max(x_min, total - right_cap)
    hi = min(left_cap, total - y_min)
    if lo > hi:
        return None
    return dict(total=total, left_min=lo, left_max=hi)


def analyze(jobs, pair):
    first, second = pair
    if first == second:
        raise ValueError("the two request IDs must be different")
    index = {j.id: j for j in jobs}
    if first not in index or second not in index:
        raise ValueError("unknown request ID in --pair")
    a, b = index.pop(first), index.pop(second)
    groups = {name: family(index.values(), required) for name, required in
              (("neither", ()), ("left", (a,)), ("right", (b,)), ("both", (a, b)))}
    base = evaluate(groups, 0, 0)
    caps = [MAX_PRIORITY - j.priority for j in (a, b)]
    # For one promise the other booking may be included or omitted.
    single_losses = [
        base["score"] - max(v for k, v in base["scores"].items() if k in (single, "both"))
        for single in ("left", "right")
    ]
    requests = [dict(id=j.id, title=j.title, priority=j.priority, start=clock(j.start),
                     end=clock(j.end)) for j in sorted(jobs, key=lambda j: (j.start, j.end, j.id))]
    return dict(pair=[first, second], requests=requests, groups=groups, current=base,
                single_losses=single_losses, caps=caps,
                at_least_one=minimum(groups, caps, 0), every=minimum(groups, caps, 1))
