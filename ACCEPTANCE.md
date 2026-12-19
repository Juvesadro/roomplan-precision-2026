# Roomplan • Precision acceptance tests

Written before the build, 19 December 2026. The earlier five-request feasibility exercise was run during this event. This implementation is being written in this folder for this competition. Only synthetic examples are used.

## Claim

For a single room and nonempty half-open time intervals, maximize the sum of positive integer priorities. Distinct subsets of request IDs are distinct schedules. Report an optimal schedule, the exact number of optima, and each request's inclusion count and cost of insisting on it. For one named request, also show the best schedules and counts with and without it.

## Decision rule

No discrepancy is allowed. An independent subset enumerator must agree on the optimum, multiplicity, membership, costs and actual selected schedules. Check all 4,096 subsets of 12 interval and priority combinations through the command handler, plus end-to-end tests driven by separate Python processes with files, standard input and the packaged entry point. Include reordered rows, equal endpoints, duplicate slots with different IDs, ties, all-day bookings, empty sets and a greedy counterexample. Test both constrained branches. Verify the human and machine reports against the same evidence.

Reject malformed and ambiguous data without a traceback or partial result. Probe missing and duplicate keys, CSV shape and quoting, invalid bytes and controls, invalid times and numbers, duplicate IDs, input and request limits, unknown focus and incompatible options. Exercise the maximum supported case with exact counts beyond fixed-width integers.

Test from an empty output folder and fresh checkout with no package installs, including a detached offline build. Compare builds byte for byte. A sample with no external assets must work entirely locally. These checks measure correctness. The judges assign the competition score.
