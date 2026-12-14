# Closing-stock tolerance for causal photovoltaic delivery

The [maximum-service study](../pv-causal-maximum-v1/README.md) used exact
daily restoration. This successor holds its inherited noncausal delivery
targets fixed and computes the smallest relaxation of terminal stock.
Opening stock is selected before any ten-second power is revealed.

For opening stock s, a shortfall allowance a and surplus allowance b,
let l and u denote the terminal endpoints after clipping to capacity.
For a compatible history define M as its worst potential net increment,
P as its greatest future prefix loss and D as its least mandatory
future withdrawal. The viable stock band is
`[max(P,l-M), min(capacity,u+D)]`. A positive surplus allows selection
of the lowest feasible next stock. A deficit fixes the withdrawal.
Intersecting over successor observations proves the band recursion.

At the inherited deliverable targets, daily worst replenishment is
nonnegative. Let A be the largest initial prefix loss and H the
noncausal upper opening bound from the maximum suffix loss. Let E be
the maximum of P minus D over histories, and G the nonnegative value
of the largest deficit in M plus D. The terminal conditions are
`s >= A`, `l <= H`, `u >= E` and `u-l >= G`. Clipping gives an opening
interval with lower edge `max(A,E-b,G-b)` and upper edge
`min(capacity,H+a,capacity-G+a)`, subject to `a+b >= G`.
Intersect these intervals for a common opening across all dates.
The audit verifies minimality by solving the clipped endpoint
inequalities on integer stock for the reported allowance and the
immediately preceding lattice level.

All day summaries are retrospective. The range characterizes feasible
operation in this stock model with declared inputs and optional curtailment.
Field forecasts, interday carryover, equipment behavior and operating
thresholds remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_tolerance.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_tolerance.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-causal-tolerance-findings.md) · [Verification](../../docs/results/2026/11-26/pv-causal-tolerance-verification.json)
