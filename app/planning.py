"""Exact weighted interval scheduling, including all ties. Time is in minutes."""
from bisect import bisect_right
from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Request:
    id: str
    title: str
    start: int
    end: int
    priority: int


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def order(job):
    return job.end, job.start, job.id


class Prefix:
    """best[i] is (maximum score, ways to attain it) for the first i jobs."""

    def __init__(self, jobs):
        self.jobs = sorted(jobs, key=order)
        self.ends = [job.end for job in self.jobs]
        self.best = [(0, 1)]  # There is one empty plan.
        for job in self.jobs:
            left, left_count = self.until(job.start)
            take = left + job.priority
            skip, skip_count = self.best[-1]
            if take > skip:
                self.best.append((take, left_count))
            elif take < skip:
                self.best.append((skip, skip_count))
            else:
                # The two families are disjoint. Only one contains this job.
                self.best.append((take, left_count + skip_count))

    def until(self, limit):
        # All jobs ending at limit are compatible. Positive durations ensure
        # the matching prefix was already computed when called from __init__.
        return self.best[bisect_right(self.ends, limit)]

    def witness(self):
        """On a tie, prefer skipping the last job. Counts retain both choices."""
        chosen = []
        i = len(self.jobs)
        while i:
            if self.best[i][0] == self.best[i - 1][0]:
                i -= 1
            else:
                job = self.jobs[i - 1]
                chosen.append(job)
                i = bisect_right(self.ends, job.start)
        return chosen[::-1]


def constrained(jobs, target, include, optimum):
    """A witness for a what-if question, found without enumerating alternatives."""
    if include:
        candidates = [j for j in jobs if j.end <= target.start or target.end <= j.start]
    else:
        candidates = [j for j in jobs if j.id != target.id]
    table = Prefix(candidates)
    score, count = table.best[-1]
    picked = table.witness()
    if include:
        picked.append(target)
        picked.sort(key=order)
        score += target.priority
    return {"score": score, "plans": str(count), "loss": optimum - score,
            "chosen": [j.id for j in picked]}


def solve(jobs, focus=None):
    """Inputs are unique, validated requests. Counts are decimal strings in JSON."""
    forward = Prefix(jobs)
    # Mirroring turns 'starts at or after t' into 'ends at or before -t'.
    reverse = Prefix(replace(j, start=-j.end, end=-j.start) for j in jobs)
    optimum, total = forward.best[-1]
    rows = []
    explanation = None
    for job in sorted(jobs, key=lambda j: (j.start, j.end, j.id)):
        left, left_count = forward.until(job.start)
        right, right_count = reverse.until(-job.end)
        # With this job included, the two remaining time ranges are independent.
        forced = left + job.priority + right
        support = left_count * right_count if forced == optimum else 0
        status = "always" if support == total else "sometimes" if support else "never"
        rows.append({
            "id": job.id, "title": job.title, "start": clock(job.start),
            "end": clock(job.end), "priority": job.priority, "status": status,
            "in_optima": str(support), "best_with": forced, "loss_if_required": optimum - forced,
        })
        if job.id == focus:
            explanation = {"id": job.id,
                           "with": constrained(jobs, job, True, optimum),
                           "without": constrained(jobs, job, False, optimum)}
    if focus is not None and explanation is None:
        raise ValueError("unknown request ID for --explain")
    return {"score": optimum, "plans": str(total),
            "chosen": [j.id for j in forward.witness()],
            "requests": rows, "explanation": explanation}
