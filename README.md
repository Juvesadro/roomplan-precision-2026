# Roomplan

**Code Olympics Winter Championship 2026 · Precision**

One room, one day, several overlapping requests. Which bookings maximize total priority? Which ones can the organizer change for free? Roomplan gives one optimal schedule, counts **every** optimal schedule and shows the exact price of requiring or excluding a particular request.

## Run from a clean checkout

Use CPython 3.12 or 3.13. Everything here uses the Python standard library. Run from this directory. No installation, account, server or network access is required.

**Run the entire test suite with one command**

```sh
python3 -I -B -S -m unittest discover -s tests -v
```

**Try the demo**

```sh
python3 -I -B -S . --demo
python3 -I -B -S . app/examples/studio.csv --explain D
python3 -I -B -S . app/examples/studio.json --explain E --format json
python3 -I -B -S . --demo --format html > schedule.html
```

The flags isolate Python from user settings and installed packages, and prevent bytecode writes. The HTML file contains its own styles and no scripts. Open it locally in a browser. For a live calculation, use the command line.

## A two-minute decision

The synthetic studio example has five requests. E offers the largest individual priority, eight, and occupies the whole morning. C and D touch at 10:15 and together earn nine. A and B fit into C's time and have exactly C's score.

| Question | Best with | Best without | Decision |
|---|---|---|---|
| Can we insist on C? | C + D · 9 | A + B + D · 9 | Either choice preserves the optimum. |
| Can we cancel D? | C + D · 9 | E · 8 | Both optimal schedules need D. Losing D costs one point. |
| Can we insist on E? | E · 8 | C + D · 9 | Requiring E costs one point. Two schedules reach nine without E. |

`--demo` uses the bundled CSV and explains C by default. Try `--demo --explain E`. A file or standard input produces the basic report unless you add `--explain ID`.

## Can we promise two bookings together?

On two different mornings, **every** request appears in one of two optimal schedules. Requiring or dropping any one request costs zero. On both days A and D have identical times and priorities, and the maximum is eight. Only the times of the other requests change.

| Synthetic example | Both optimal schedules | Best score requiring A and D | What to tell the organizer |
|---|---|---|---|
| [First morning](examples/morning-one.csv) | A+C or E+B+D | 6 | Promising both costs two points. |
| [Second morning](examples/morning-two.csv) | B+C or E+A+D | 8 | Both fit in one optimal schedule. |

Individual frequencies alone cannot tell these cases apart. Run the optional pair check to see one example and the exact count for **each** of the four possibilities.

```sh
python3 -I -B -S paircheck.py examples/morning-one.csv --pair A D
python3 -I -B -S paircheck.py examples/morning-two.csv --pair A D
python3 -I -B -S paircheck.py --demo --format html > pair-demo.html
```

Open `pair-demo.html` locally and select a cell with the mouse or arrow keys. This smaller four-request example makes the distinction between **lost points** and **changed priorities** easy to see.

| Increases in A and D | Best score at those priorities | Optimal schedules with both |
|---|---|---|
| Original priorities | 8 | 0 of 2 |
| +2 each | 10 | 1 of 3 |
| +3 each | 12 | 1 of 1 |

A+C and B+D start at 8. A+D starts at 6. Raising A helps A+C and A+D equally, so only D can close that two-point gap. Against B+D only A can help. The minimum combined increase is four for a tie or six for a strict win. These are hypothetical changes. The maximum at the original priorities stays eight.

The companion reads the same CSV, JSON and standard input formats as the main program. Supply two different existing IDs with `--pair LEFT RIGHT`. Only `--demo` supplies a default pair, A and D. The grid samples changes at zero, one where allowed and the endpoints of the cheapest splits. The minimum totals cover **all** legal integer increases. For the proof, JSON fields and tests see [Pair check](PAIR-TESTS.md).

## Bring your own requests

Use a UTF-8 file ending in `.csv` or `.json`, with an optional leading UTF-8 byte order mark. A file extension is case-insensitive. For standard input use `-` and choose the input type explicitly.

```sh
python3 -I -B -S . - --input-format csv --format json < app/examples/studio.csv
python3 -I -B -S . - --input-format json --explain C < app/examples/studio.json
```

CSV requires a header with the five names exactly once in any order. Use one physical line of at most 256 characters per record. Separate fields with commas, quote fields containing commas and double any embedded quotes. A header alone represents no requests. Blank lines, multiline fields, bare quotes, trailing columns and missing cells are invalid.

```csv
id,title,start,end,priority
A,"Sound, live",09:00,09:30,2
B,Editing,09:30,10:15,3
```

JSON requires an array of flat objects with these five distinct keys. An empty array is valid. The top-level object form, duplicate keys and nested containers within a request are invalid.

```json
[
  {"id":"A","title":"Sound, live","start":"09:00","end":"09:30","priority":2},
  {"id":"B","title":"Editing","start":"09:30","end":"10:15","priority":3}
]
```

| Field | Accepted values |
|---|---|
| `id` | Unique, case-sensitive ASCII identifier matching `[A-Za-z0-9][A-Za-z0-9_-]{0,31}`. Two different IDs at identical times represent alternatives. |
| `title` | 1 to 80 Unicode code points, printable according to Python `str.isprintable()`, with no surrounding spaces. Repeated titles are allowed. |
| `start`, `end` | Zero-padded 24-hour `HH:MM` times with ASCII digits on a single abstract day. Only an end may be `24:00`. The end must be strictly later than the start. |
| `priority` | Integer from 1 through 1,000,000,000. CSV uses decimal digits without signs, leading zeros or spaces. JSON uses an integer literal. Strings, booleans, fractions, exponents and nonfinite numbers are rejected. |

Limits apply to each run. At most **2,048 requests** and **1,048,576 input bytes**, including a byte order mark, are accepted. A zero-byte input lacks a schema and fails. A valid empty collection scores zero in exactly one way.

Errors in input, unknown IDs, repeated options, unsupported extensions and conflicting sources produce a diagnostic on standard error, exit code 2 and no partial schedule. Use `--help` for syntax. On success the result goes to standard output with exit code 0. When redirecting output, choose a different file from the input.

## What the numbers mean

A schedule is a subset of request IDs. Time intervals include their start and exclude their end, so one request may start exactly when another ends. The sole objective is the sum of the selected priorities. Duration and the number of accepted requests carry no extra reward. A and B can jointly replace C even though that changes the number of bookings.

`--format text` is the default. `--format html` generates a static report. `--format json` includes the following values.

| Field | Meaning |
|---|---|
| `score`, `plans`, `chosen` | Maximum total priority, exact number of distinct optimal ID sets and one deterministic chronological example. |
| `requests` | Rows ordered by start, end and ID. Each includes the original fields plus the values below. |
| `in_optima`, `status` | Number of optimal schedules containing the request. All gives `always`, zero gives `never`, any intermediate count gives `sometimes`. These counts describe the schedules for this input. |
| `best_with`, `loss_if_required` | Maximum score when the request is mandatory, and the gap to the unrestricted maximum. |
| `explanation` | `null` without a focus. With a focus, `with` and `without` each give `score`, `loss`, `plans` and `chosen` under that constraint. A branch counts its own best plans even when its score is lower. |

Counts are decimal **strings** so tools with fixed-width numbers can preserve them exactly. Scores and losses are integers. The planner returns examples and counts without listing an exponential number of schedules.

## How the result is obtained

1. Sort by end, then start, then ID. The empty prefix has score 0 and count 1. For request `i`, binary search finds the number `p` of requests ending by its start.
2. Compare skipping it, which scores `best[i-1]`, with taking it, which scores `best[p] + priority[i]`. These two families cover every possible plan. On a tie add their counts because only one family contains `i`.
3. Trace back from the last row. To choose one witness, skip the latest differing request when both choices tie. This makes the selected schedule independent of input order.
4. Mirror the clock by changing each interval to `[-end, -start)`. The same prefix calculation now answers questions about the part of the day after a request. Requiring the request splits the day into two independent sides. Add the two best scores and its priority. If the sum reaches the global optimum, multiply the two counts to get its exact number of appearances. Otherwise that number is zero.
5. For a focused comparison, solve twice more. In one run keep only compatible requests and add the requested booking. In the other remove that booking. Both branches return a complete feasible witness and the gap from the original optimum.

A constant number of sorts and binary searches takes `O(n log n)` comparisons and `O(n)` table entries. Exact-integer arithmetic and printing large counts cost more as the counts grow. The exponential reference solver runs only on tiny test cases.

## Evidence and boundaries

- `tests/oracle.py` enumerates subsets, checks every pair of clock strings directly and chooses the minimum finish-ordered bit mask on a tie. It imports no planner code. It checks scores, counts, IDs, per-request support and both constrained witnesses.
- `tests/test_optimality.py` checks every subset of 12 requests formed from four endpoints and two weights. That is 4,096 cases through the command parser and handler. It also checks 96 seeded cases in two input orders and formats, competing greedy choices and ties on both sides of a request.
- `tests/test_cli.py` starts fresh Python processes. It exercises files and pipes, malformed encodings, duplicate keys and IDs, ambiguous options, Unicode, quoting, invalid times, boundary sizes and a 2,048-request case with exactly `2^1024` optimal schedules.
- `tests/test_tilings.py` uses a second 2,048-request case. It checks an overlapping chain of 1,024 singles, 1,023 doubles and one inferior full-length request. Every optimal schedule tiles 1,024 minutes exactly. With `d` two-minute choices there are `1024-d` tiles, and choosing the `d` double positions gives `C(1024-d, d)` distinct schedules. Summing these binomial coefficients checks the exact count independently. The test also checks every inclusion count, both focused alternatives, and identical JSON output after reversing the rows and changing the input format.
- `tests/test_report.py` reads back the static report, checks each row against oracle-verified values and verifies that markup in a title remains text. `tests/test_build.py` compares two isolated builds byte for byte and exercises the detached program with valid and invalid inputs.

The model excludes multiple rooms, setup buffers, time zones, dates, overnight sessions, split bookings, dependencies and arbitrary groups of mandatory requests. It does not resolve conflicts by fairness or business policy. The main CLI checks one requirement. The optional pair command checks two named requests and hypothetical increases to their priorities. Unicode normalization, visual lookalike detection, spreadsheet import conventions and interactive editing are outside the contract. Tests cover a finite domain and representative boundary cases.

## Portable offline build

```sh
python3 -I -B -S build.py
python3 -I -B -S dist/roomplan.pyz --demo
python3 -I -B -S dist/roomplan.pyz dist/studio.json --explain E
```

If you have the offline demo ZIP, extract it first. Open `demo.html` or run `python3 -I -B -S roomplan.pyz --demo` from the extracted folder. The source test suite runs from the repository root.

The build writes six named files in `dist/` under the current directory. Rebuilding replaces those outputs. The standalone `roomplan.pyz` includes both example inputs and the report styles. It requires a local Python interpreter. The three ready-made pages `demo.html`, `require-E.html` and `omit-D.html` can be viewed offline without Python. Their content is generated by running the packaged CLI.

**Optional offline pair demo**

Run `python3 -I -B -S build_pairs.py` to create `dist/roomplan-pairs-demo.zip`. Extract it to a new directory. Open `pair-demo.html` for the interactive example, or compare `morning-one.html` and `morning-two.html`. These reports need no Python or scripts once generated. Keep the extracted companion files together to run `python3 -I -B -S paircheck.py --demo` with the bundled `roomplan.pyz`. The original build command still produces the same six files.

## AI disclosure

OpenAI Codex provided substantial assistance. Given the project brief, it designed and wrote the planner, input validation, CLI, reports, synthetic examples, build script, tests and this documentation. It ran the checks and revised the implementation in response to failures. It also designed, wrote and tested the pair extension, its examples and the offline grid. The exhaustive oracles use separate algorithms written by the same AI assistant. It is an independent calculation, with no claim of a separate human audit. The participant is responsible for reviewing and being able to explain every part of the project.
