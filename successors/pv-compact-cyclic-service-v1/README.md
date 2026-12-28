# Cyclic PV service from portable quarter-hour summaries

This EN-03 study consumes the exact
[EN-01 quarter-hour exchange](../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md).
The source is one TalTech installation in summer 2023. Retain dates with
all 95 delivered quarter-hour summaries. Use the first quarter-hour
to initialize the preceding-quarter mean, then use the remaining
94 quarters as the service window. Record dates with any missing
quarter. The omitted quarter before midnight remains outside the
cyclic accounting window. [Source dataset](https://data.taltech.ee/records/6hayh-x0h25)

Use the plant from the [earlier five-minute study](../pv-summary-bounds-v1/README.md).
With 346.5 Wh of deliverable stock, 81% conversion and symmetric
2,100 or 4,620 W directional converter limits, deliver one uniform
fraction of the preceding-quarter mean for every ten-second bin.
Curtailed generation is allowed. Opening stock may depend on the
compatible trace and must be restored at the end of the service window.
The exact maximum guaranteed fraction is computed on a one-basis-point grid.

Each block's generation additions to stock are concave in generation.
Their negative parts are also concave. In each group with fixed
count, sum and box constraints, allocate power at the box endpoints
with at most one residual. This minimizes both the full stock sum
and the sum of its negative terms, and provides the smallest eligible
single-slot generation. Keep attained extrema separately. Within each
quarter, sample ordering is free. A partial circular interval can
collect all negative terms, and a full interval uses the total stock
sum. The prior cyclic gates combine these per-block sharp minima.

Compare mean only, mean with attained extrema, and extrema with
256 W band counts and sums. Compute the mean-only optimistic ceiling
by holding each quarter at its constant mean. It is also an upper
bound on the other families. The audit reconstructs reachable endpoint
allocations one slot at a time and enumerates all ordered pairs of
boundary blocks to verify the optimum and the next blocked grid point.

The figures are information bounds conditional on completed
summaries, ideal tracking, free substep ordering and trace-dependent
cyclic opening. They leave forecast availability, fine-scale plant
response, physical storage sizing and realized dispatch unresolved.
