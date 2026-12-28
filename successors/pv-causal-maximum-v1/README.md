# Maximum causal PV delivery with exact daily stock restoration

This EN-03 successor finds the largest feasible integer basis point of the
preceding-window delivery schedule. It uses the same dates, battery, converter,
whole-day block summaries and ten-second observations as the [causal restoration
study](../pv-causal-restoration-v1.0.1/README.md). It selects the opening stock
per date before ten-second observations. Every sequence compatible with the
retained summary must admit causal service and close at that stock.

The frozen common-opening optimum bounds each search. For an infeasible level,
fix one compatible history with negative continuation slack. Holding that
history fixed keeps the admissible future PV sequences independent of service
level. The minimum potential stock change comes from a concentrated multiset
of allowed powers in each remaining block. Each group's stock increment is
affine between the levels where its power equals the delivery target or where
its surplus reaches the converter cap. Minimum mandatory discharge adds a
hinge at each remaining block's PV mean. The resulting exact piecewise affine
slack excludes a contiguous interval of integer levels ending at the rejected
trial. If the opening band alone fails, exclude just that trial. Descending
certificates cover the whole domain above the reported maximum, regardless of
whether feasibility is monotone. The independent audit tests rejection ranges
with integer finite differences and checks the causal stock bounds from the
PV budgets and the archived converter parameters.

Each maximum includes exact charge ledgers for the recorded PV values and for
both orders of concentrated PV within each block. These are policy replays.
The whole-history stock-band calculation establishes the model guarantee.
Advance availability of the summaries, forecasts, carried inventory and field
battery behavior remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B study.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-causal-maximum-findings.md) · [Verification](../../docs/results/2026/11-26/pv-causal-maximum-verification.json)
