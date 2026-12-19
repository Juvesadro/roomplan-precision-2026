"""A script-free, offline comparison. Only validated IDs are used in labels."""
from html import escape
from pathlib import Path

from pairlogic import evaluate


def axes(result):
    """Sample zero, a one-point nudge, and all cheapest split endpoints."""
    columns, rows = ({0, min(cap, 1)} for cap in result["caps"])
    for goal in ("at_least_one", "every"):
        change = result[goal]
        if change is not None:
            for x in (change["left_min"], change["left_max"]):
                columns.add(x)
                rows.add(change["total"] - x)
    return sorted(columns), sorted(rows)


def labels(pair):
    return {"left": f"{pair[0]} only", "right": f"{pair[1]} only",
            "both": "Both", "neither": "Neither"}


def slot(row):
    return f"""<div class="slot"><b>{row["id"]}</b>
      <div><strong>{escape(row["title"])}</strong>
      <span>{row["start"]} – {row["end"]} · priority {row["priority"]}</span></div></div>"""


def route(ids, shorten=False):
    if not ids:
        return "Empty plan"
    if shorten and sum(map(len, ids)) + len(ids) * 3 > 29:
        return f"{len(ids)} bookings"
    return " → ".join(ids)


def outcome(result, view, x, y):
    a, b = result["pair"]
    label = "Original priorities" if x == y == 0 else f"{a} +{x} &nbsp; / &nbsp; {b} +{y}"
    lines = []
    for key, name in labels(result["pair"]).items():
        group = result["groups"][key]
        wins = key in view["winners"]
        tag = '<span class="win">Best</span>' if wins else ""
        lines.append(f"""<tr class="{'winner' if wins else 'other'}"><th>{name}</th>
          <td>{route(group["chosen"], True)}</td><td>{tag}</td><td>{view["scores"][key]}</td></tr>""")
    long = " long" if len(view["plans"]) > 11 else ""
    return f"""<article class="result" aria-live="polite">
      <div class="caption"><span>{label}</span><b>Loss {view["loss"]}</b></div>
      <h3 class="count{long}">{view["joint_plans"]} of {view["plans"]}
      <span>optimal plans with both bookings</span></h3>
      <table><thead><tr><th>Selected pair</th><th>Example plan</th><th></th><th>Score</th></tr></thead>
      <tbody>{''.join(lines)}</tbody></table>
    </article>"""


def interactive(result):
    a, b = result["pair"]
    columns, rows = axes(result)
    cells = ['<div class="corner">↓ &nbsp; →</div>']
    for x in columns:
        cells.append(f'<div class="axis">+{x}</div>')
    for y in rows:
        cells.append(f'<div class="axis">+{y}</div>')
        for x in columns:
            view = evaluate(result["groups"], x, y)
            state = view["status"]
            text = {"none": "None", "some": "Some", "all": "All"}[state]
            cell = f"p{x}-{y}"
            checked = "checked" if x == y == 0 else ""
            cells.append(f"""<input id="{cell}" type="radio" name="scenario" {checked}
              aria-label="{a} plus {x}, {b} plus {y}. Both in {text.lower()} of the best plans.">
              <label for="{cell}" class="{state}">{text}</label>
              {outcome(result, view, x, y)}""")
    return f"""<section class="try">
      <div class="section-head"><h2>Try a priority change</h2><span class="kicker">What if</span></div>
      <p>Pick a cell. Columns add points to <b>{a}</b>, rows to <b>{b}</b>.
      See whether both appear in none, some or all optimal plans.</p>
      <div class="board" role="radiogroup" aria-label="Sample priority increases"
           style="--nx:{len(columns)}; --ny:{len(rows)}">{''.join(cells)}</div>
      <p class="note">These are sample changes. Each score uses the new priorities.
      All other requests stay fixed.</p>
    </section>"""


def recommendation(result, goal, label):
    a, b = result["pair"]
    data = result[goal]
    if data is None:
        cost, split = "Out of range", "No legal increase can do this."
    else:
        total, low, high = (data[key] for key in ("total", "left_min", "left_max"))
        cost = f"+{total} total"
        if total == 0:
            split = "Already true at the original priorities."
        elif low == high:
            split = f"{a} +{low} and {b} +{total-low}"
        else:
            split = f"Give {a} any whole increase from {low} to {high}. Give {b} the rest."
    return f"""<div class="threshold"><span>{label}</span>
      <strong>{cost}</strong><p>{split}</p></div>"""


def reason(result):
    """Explain a joint penalty even when the two individual losses are zero."""
    gap = result["current"]["loss"]
    if not gap or any(result["single_losses"]):
        return ""
    a, b = result["pair"]
    return f"""<p class="reason"><b>Why two increases?</b> Raising {a} helps both the pair and
      the best plan with {a} but no {b}. Only {b} can close that {gap}-point gap.
      The best plan with {b} but no {a} requires the same increase for {a}.</p>"""


def details(result):
    routes = []
    for key, label in labels(result["pair"]).items():
        family = result["groups"][key]
        if family is not None:
            routes.append(f"""<li><b>{label}</b> · {family["score"]} points ·
              best plans in this group {family["plans"]}<div>{route(family["chosen"])}</div></li>""")
    entries = "".join(f"""<li><b>{r["id"]}</b> · {escape(r["title"])} · {r["start"]} – {r["end"]}
                        · priority {r["priority"]}</li>""" for r in result["requests"])
    return f"""<details><summary>Inspect all {len(result["requests"])} requests and example plans</summary>
      <h3>Original requests</h3><ul>{entries}</ul>
      <h3>One best schedule per group</h3><ul>{''.join(routes)}</ul>
      <p>“Only” refers to the two selected IDs. Other bookings are free to join.
      Every plan in a group receives the same increase. Each group’s best example stays valid.</p></details>"""


def render(result):
    css = Path(__file__).with_name("pairview.css").read_text(encoding="utf-8")
    a, b = result["pair"]
    index = {r["id"]: r for r in result["requests"]}
    now = result["current"]
    first, second = result["single_losses"]
    extra = ""
    if now["status"] == "overlap":
        headline = "These times overlap."
        explanation = "One room cannot hold both bookings. Changing priorities cannot fix that."
        badge, unit = "No", "joint plan"
    else:
        badge, unit = str(now["loss"]), "point lost" if now["loss"] == 1 else "points lost"
        if first == second == 0 and now["loss"]:
            headline = "They fit. Booking both costs points."
            explanation = (f"Each fits an optimal plan. Requiring both cuts "
                           f'the score from {now["score"]} to {now["scores"]["both"]}.')
        elif now["loss"]:
            headline = "The times fit."
            explanation = (f"Requiring {a} costs {first} and requiring {b} costs {second}. "
                           f'Together they take the score from {now["score"]} to {now["scores"]["both"]}.')
        else:
            headline = "Both fit at full score."
            explanation = (f'The original optimum is {now["score"]}. '
                           f'Both bookings appear together in {now["joint_plans"]} of {now["plans"]} best plans.')
        extra = interactive(result) + f"""<section class="targets">
          <h2>Smallest combined increase</h2>{reason(result)}
          <div class="cards">{recommendation(result,"at_least_one","Both in at least one best plan")}
          {recommendation(result,"every","Both in every best plan")}</div>
          <p class="note">These totals cover all legal integer increases, including changes outside the grid.
          Each final priority is capped at 1,000,000,000.</p></section>"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Roomplan · Pair check</title><style>{css}</style></head>
<body><main>
<header><div class="brand"><i aria-hidden="true"></i>Roomplan <small>Pair check</small></div>
<span class="kicker">One room / one day</span></header>
<section class="hero">
  <div><div class="kicker">Original priorities</div><h1>{headline}</h1><p>{explanation}</p></div>
  <div class="price"><strong>{badge}</strong><span>{unit}</span></div>
</section>
<div class="slots">{slot(index[a])}{slot(index[b])}</div>
{extra}{details(result)}
<footer>Roomplan · Exact counts of distinct booking sets · Offline report</footer>
</main></body></html>
"""
