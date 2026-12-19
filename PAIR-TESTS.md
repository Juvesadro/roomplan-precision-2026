# Pair check · acceptance criteria

Recorded on 19 December 2026 before implementing the extension. The original CLI, planner, examples, build script and original tests must remain unchanged. The six original build products must remain byte-identical across the two supported Python versions. Keep this experiment local.

## Question

Can two individually optimal requests that do not overlap still lose points when promised together? Can the four possible inclusion patterns tell us the smallest combined integer increase to the two priorities that puts both in at least one, or in every, optimal schedule? Increases are capped at one billion **per final priority**. They are hypothetical. All other data stays fixed.

## Pass criteria

No mismatches against a separate subset enumerator on small cases. Check scores, counts, representative schedules, the price of each promise, the complete range of cheapest increases, and the result of changing the weights. Independently search all increments up to a mathematically sufficient bound on small instances. Check true overlaps, touching intervals, no change needed, alternative cheapest splits, out-of-range priorities and unreachable outcomes. For larger cases check known combinatorial counts. Check CLI files, stdin, malformed data, duplicate and unknown IDs, an extracted portable demo and the standalone HTML. Test the original controls from a clean checkout. Avoid any new mandatory package or online service.

## Example fixed in advance

Four requests A, B, C and D have priorities 3, 5, 5 and 3. The best two schedules are A+C and B+D, each scoring 8. A and D are disjoint, yet the best schedule containing both scores 6. Requiring both costs 2 original points. Increasing A alone or D alone cannot make A+D optimal. Adding 2 to each creates three tied schedules. Adding 3 to each makes the pair mandatory in all optima. These new scores use a changed objective and cannot be treated as an improvement of the original score.

## How to verify a pair

1. Place each schedule in exactly one group according to the two requested IDs. It includes neither, just the first, just the second, or both. Other bookings may appear in any group.
2. For each group set aside both named requests and remove all jobs overlapping a required one. Solve the free jobs with the original prefix algorithm, then add the required ones. There is a one-to-one correspondence between the free schedules and that group's schedules. If the two times overlap, the joint group is impossible.
3. When priorities increase by `x` and `y`, all schedules in each group gain the same amount. Compare the four original group maxima `N`, `L`, `R` and `B` after adding zero, `x`, `y` and `x+y` respectively. Add counts across winning groups. All examples within their groups remain valid.
4. To put the pair in at least one best schedule, a tie suffices. To put it in every best schedule it has to beat all three other groups. Use margin `m=0` for a tie or `m=1` for a strict win, because priorities are integers.

The three comparisons give the following bounds.

```text
x >= u = max(0, R - B + m)
y >= v = max(0, L - B + m)
x + y >= N - B + m
```

The least possible total is `T = max(u + v, N - B + m)`. With at most `p` and `q` available before hitting the two priority caps, choose any integer `x` in `[max(u, T - q), min(p, T - v)]` and take `y = T - x`. Every such split works. If this interval is empty, an individual lower bound exceeds its cap or the total exceeds both caps combined. More points cannot help in either case. Sorting and solving four groups takes `O(n log n)` comparisons with `O(n)` table entries. Repricing compares at most four scores, independent of how many schedules attained them. Exact-integer operations still depend on the size of the counts.

## JSON contract

Run `python3 -I -B -S paircheck.py --demo --format json`. The pair is ordered as supplied. `requests` gives the original data. The four `groups` are `neither`, `left`, `right` and `both`. Each gives its best score, a count of its best plans and one example. `current` reports the original scores, winning groups, overall and joint winner counts, the loss from requiring both and a status of `none`, `some`, `all` or `overlap`. Counts are decimal strings.

`single_losses` gives the losses for requiring one request at a time. `caps` gives each remaining legal increase. `at_least_one` and `every` report `total`, `left_min` and `left_max` as defined above. A null result means no feasible increase for that goal. An actual time conflict also produces a null joint group and null joint loss. The HTML report displays a selection of changes, preserving all original requests and complete example schedules under the expandable section.

## Independent checks

- `tests/pair_oracle.py` enumerates every compatible subset and recomputes scores for each trial increase. If all *other* priorities sum to W, increasing either named request by more than W+1 cannot be part of a cheapest split. At W+1 a joint schedule already beats every schedule omitting that request, holding the other increase fixed. The search also respects each cap.
- `tests/test_paircheck.py` checks all 11,616 unordered pairs from every two- to five-request subset of 12 fixed jobs. It covers 96 more seeded problems with irregular times or near-limit priorities, illegal options, caps and a 2,048-request example with `2^1024` optimal plans and `2^1022` containing both selected bookings.
- `tests/test_mornings.py` verifies both synthetic mornings with the original and companion commands and independently enumerates the solutions.
- `tests/test_pairview.py` rechecks every visible demo cell and its witnesses, escaping, overlaps, limits, two isolated builds and the extracted ZIP.

These finite checks use an algorithm independent of the planner. The same AI assistant wrote both implementations.
