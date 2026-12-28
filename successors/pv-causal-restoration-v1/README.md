# Causal restoration from known photovoltaic block summaries

The [common-opening study](../pv-common-opening-v1/README.md)
gave one preselected stock for each day. Charge decisions could
still depend on the full ten-second trace. This successor supplies
the day's exact block summaries up front, then reveals each
ten-second PV value before its charge decision. The controller
uses the unspent sum and slot count within the current block.
[TalTech generation data](https://data.taltech.ee/records/6hayh-x0h25)

For any history let M be the minimum potential net stock increment
of its continuations, P the maximum prefix loss, and D the minimum
total mandatory discharge. With terminal target s, every causal
stock must lie between L = max(P,s−M) and U = min(capacity,s+D).
A stock below L cannot serve or restore one possible continuation.
A stock above U cannot dispose of the surplus on another.

The definitions give exact predecessor recurrences. For a negative
increment a, the successor is x+a. The predecessor bounds are the
successor bounds shifted by −a. For positive a, choose a successor
in [x,x+a], subject to capacity. Its lower predecessor bound is the
successor lower bound minus a. The upper predecessor bound is the
successor upper bound. Intersect these intervals over every possible
next power. If all continuation bands are nonempty, the controller
can choose the smallest successor consistent with its observed
power and next lower bound. This inductively closes at s exactly.
The parent noncausal band already enforces capacity, power and the
initial lower bound at every trace.

Within one residual block, M and P follow the concentrated
power multiset from the parent. The constant mean minimizes
mandatory discharge, giving max(remaining target minus remaining
generation, zero). As residual generation increases, each lower
constraint falls at most one deliverable-stock unit per extra AC
energy unit. This follows by increasing individual powers inside
their retained bounds. For residual totals below remaining target,
the minimum mandatory discharge falls at that full rate. Above
target it is constant. The critical residual sum thus equals the
remaining target projected onto the feasible sum range.

Test M+D ≥ 0 and s ≥ P−D at that critical sum for every block and
remaining slot count. The first gate detects incompatible
continuations for every opening. The second can tighten the
opening lower edge. The audit independently reconstructs the
stock increment by hinge sums, checks all registered states,
and replays a stepwise charge ledger.

The comparison uses exact restoration. The evaluated target levels
are the parent optimum, three specified fractions of it, and zero.
The day-level summaries are retrospective inputs. Forecast errors,
delayed telemetry and physical equipment performance remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_causal.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_causal.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-causal-restoration-findings.md) · [Verification](../../docs/results/2026/11-26/pv-causal-restoration-verification.json)
