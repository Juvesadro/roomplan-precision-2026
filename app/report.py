"""A self-contained, static report. All user text is escaped at the boundary."""
from html import escape
from importlib.resources import files


def points(value):
    return f"{value} point" if value == 1 else f"{value} points"


def booking(row):
    return f"""<li class="slot">
      <span class="key">{escape(row["id"])}</span>
      <div><span class="time">{row["start"]} – {row["end"]}</span>
      <strong>{escape(row["title"])}</strong></div>
      <b class="plus">+{row["priority"]}</b></li>"""


def branch(label, key, option):
    sequence = " → ".join(escape(i) for i in option["chosen"]) or "Empty schedule"
    plural = "" if option["plans"] == "1" else "s"
    return f"""<section class="option">
      <h3>{label} {escape(key)}</h3>
      <strong>{points(option["score"])}</strong>
      <div class="route">{sequence}</div>
      <p>Loss {option["loss"]} · {option["plans"]} best plan{plural}</p>
    </section>"""


def compare(focus, index):
    if focus is None:
        return ""
    key = focus["id"]
    take, skip = focus["with"], focus["without"]
    if take["loss"]:
        summary = f'Requiring {escape(key)} costs {points(take["loss"])}.'
    elif skip["loss"]:
        summary = f'Leaving out {escape(key)} costs {points(skip["loss"])}.'
    else:
        summary = "Both choices reach the maximum."
    return f"""<section class="comparison">
      <div><span class="eyebrow">What if</span>
        <h2>{escape(key)} · {escape(index[key]["title"])}</h2><p>{summary}</p>
      </div>
      {branch("With", key, take)}
      {branch("Without", key, skip)}
    </section>"""


def detail(row, total):
    status = row["status"]
    return f"""<tr>
      <th scope="row"><b>{escape(row["id"])}</b> {escape(row["title"])}</th>
      <td class="time">{row["start"]} – {row["end"]}</td>
      <td data-label="Priority">{row["priority"]}</td>
      <td data-label="In best plans"><span class="tag {status}">{status}</span></td>
      <td data-label="Appears in">{row["in_optima"]} / {total}</td>
      <td data-label="Best if required">{row["best_with"]}</td>
      <td data-label="Loss if required">{row["loss_if_required"]}</td>
    </tr>"""


def page(report):
    css = files("app").joinpath("roomplan.css").read_text(encoding="utf-8")
    index = {r["id"]: r for r in report["requests"]}
    chosen = report["chosen"]
    total = report["plans"]
    slots = "".join(booking(index[key]) for key in chosen)
    body = "".join(detail(row, total) for row in report["requests"])
    plans = "optimal plan" if total == "1" else "optimal plans"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Roomplan · Schedule analysis</title>
<style>{css}</style>
</head>
<body><main>
<header><div class="brand"><i aria-hidden="true"></i>Roomplan</div>
<span class="eyebrow">One room &nbsp; / &nbsp; One day</span></header>
<section class="overview">
  <div><h1>One optimal schedule</h1>
    <p>Maximize total priority. Back-to-back bookings fit.</p></div>
  <div class="metrics">
    <div><strong>{report["score"]}</strong>priority score</div>
    <div><strong>{total}</strong>{plans}</div>
    <div><strong>{len(chosen)} <small>/ {len(index)}</small></strong>scheduled</div>
  </div>
</section>
<ol class="schedule">{slots or "<li>No requests. The empty schedule is the only plan.</li>"}</ol>
{compare(report["explanation"], index)}
<section class="details">
<h2>All requests</h2>
<p>“Always” means every optimal plan needs this request. Loss is the score given up to include it.</p>
<table><thead><tr><th scope="col">Request</th><th scope="col">Time</th>
<th scope="col">Priority</th><th scope="col">In best plans</th><th scope="col">Appears in</th>
<th scope="col">Best if required</th><th scope="col">Loss if required</th></tr></thead>
<tbody>{body}</tbody></table>
</section>
<footer>Each distinct set of request IDs counts once. The chosen schedule is one example.</footer>
</main></body>
</html>
"""
