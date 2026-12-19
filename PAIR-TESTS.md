# Pair check · acceptance criteria

Recorded on 19 December 2026 before implementing the extension. The original CLI, planner, examples, build script and original tests must remain unchanged. The six original build products must remain byte-identical across the two supported Python versions. Keep this experiment local.

## Question

Can two individually optimal requests that do not overlap still lose points when promised together? Can the four possible inclusion patterns tell us the smallest combined integer increase to the two priorities that puts both in at least one, or in every, optimal schedule? Increases are capped at one billion **per final priority**. They are hypothetical. All other data stays fixed.

## Pass criteria

No mismatches against a separate subset enumerator on small cases. Check scores, counts, representative schedules, the price of each promise, the complete range of cheapest increases, and the result of changing the weights. Independently search all increments up to a mathematically sufficient bound on small instances. Check true overlaps, touching intervals, no change needed, alternative cheapest splits, out-of-range priorities and unreachable outcomes. For larger cases check known combinatorial counts. Check CLI files, stdin, malformed data, duplicate and unknown IDs, an extracted portable demo and the standalone HTML. Test the original controls from a clean checkout. Avoid any new mandatory package or online service.

## Example fixed in advance

Four requests A, B, C and D have priorities 3, 5, 5 and 3. The best two schedules are A+C and B+D, each scoring 8. A and D are disjoint, yet the best schedule containing both scores 6. Requiring both costs 2 original points. Increasing A alone or D alone cannot make A+D optimal. Adding 2 to each creates three tied schedules. Adding 3 to each makes the pair mandatory in all optima. These new scores use a changed objective and cannot be treated as an improvement of the original score.
