# Closing-stock tolerance at the inherited PV delivery targets

With an opening stock chosen separately for each of the 56 dates,
the worst minimum symmetric closing tolerance is **126.70 Wh at
2.1 kW** and **122.24 Wh at 4.62 kW** using five-minute means alone.
With means and extrema, the corresponding worst tolerances are
**0.289 Wh** and **0.559 Wh**. Each arm preserves its own inherited
noncausal delivery targets. [Previous exact-restoration study](pv-causal-maximum-findings.md) ·
[TalTech PV data](https://data.taltech.ee/records/6hayh-x0h25)

| Converter | Five-minute summary | Mean per-date tolerance | Worst per-date tolerance | Dates needing zero | Tolerance with one common opening |
|---:|:---|---:|---:|---:|---:|
| 2.1 kW | Means | 56.973 Wh | 126.697 Wh | 0/56 | 126.697 Wh |
| 2.1 kW | Means and extrema | 0.0065 Wh | 0.289 Wh | 53/56 | 28.765 Wh |
| 4.62 kW | Means | 46.606 Wh | 122.241 Wh | 0/56 | 122.241 Wh |
| 4.62 kW | Means and extrema | 0.0384 Wh | 0.559 Wh | 40/56 | 65.770 Wh |

Holding one opening across dates changes the binding constraints.
With extrema at 4.62 kW, the stock must start at or above 65.937 Wh
to cover the July 21 prefix loss. The July 5 suffix condition limits
the guaranteed terminal floor to 0.167 Wh. This requires at least
65.770 Wh of permitted shortfall, regardless of permitted surplus.
The model selects 65.937 Wh as its common opening.

Every date admits a policy that finishes at or above its chosen
opening when a suitable surplus allowance is available. The largest
required one-sided surplus ranges from 0.578 to 253.394 Wh across
the four gate and information arms. With one opening shared across
dates, all four arms require some shortfall allowance. These are
guarantees of a closing interval under every compatible continuation.

The certificates use a modeled battery with 346.5 Wh deliverable
capacity and 81% round-trip efficiency. They incorporate terminal
clipping, converter limits, capacity, and the worst compatible
continuations after each observation. The independent audit solves
the clipped opening inequalities and checks the measured and
concentrated-tape dispatch ledgers. The whole-day summaries are
retrospective. Forecast errors, interday inventory, and field
equipment behavior remain open.

[Protocol](../../../../successors/pv-causal-tolerance-v1/protocol.json) ·
[Exact daily and cohort certificates](../../../../successors/pv-causal-tolerance-v1/results/study.json) ·
[Verification](pv-causal-tolerance-verification.json)
