# Direct reserves use less stock and miss more service windows

The history-conditioned reserve cuts median usable stock allocated to
an active five-minute window from **364.36 to 295.51 Wh** (18.9%).
It serves every scored window on **25 of 62** held-out days. Propagating
the EN-01 constant-rate power band serves **61**. The history-conditioned
method therefore fails its registered joint criterion for lower stock
and at least the baseline day coverage.
[Frozen method](../../../../successors/pv-direct-reserve-v1/README.md) ·
[EN-01 input study](../../../../../solar-capture/successors/pv-causal-bands-v1/README.md).

| Reserve method | Median active stock reservation (stored Wh) | Active windows served / 9,515 | All windows served / 17,781 | Fully covered days / 62 |
| --- | ---: | ---: | ---: | ---: |
| Propagated power band | 364.36 | 9,515 | 17,780 | 61 |
| Direct, pooled | 319.03 | 9,460 | 17,726 | 45 |
| Direct, history-conditioned | 295.51 | 9,395 | 17,659 | 25 |

The pooled and history-conditioned arms both cover all 4,303
calibration windows. In the active holdout,
the conditioned arm misses the charge power requirement in 88 windows
and the charging headroom in 51. The causes can coincide. The initial
inventory median is 105.28 Wh for all three arms. The conditioned
median headroom is 189.16 Wh versus 259.08 Wh for propagation. Its
median charge power budget also falls from 3,483 to 3,294 W.
[Exact reserve budgets, calibration witnesses and miss ledger](../../../../successors/pv-direct-reserve-v1/results/study.json).

A terminal balance alone understates the needed initial stock in
**2,332 active windows**. On August 9 at 14:40 in the archive clock,
the balance at closing implies zero initial stock. Earlier deficits
require **51.06 Wh** of initial stock before later charging offsets
them. The diagnostic uses the same one-way 90% efficiencies as the
reserve comparison.

The comparison holds the most recent completed ten-second mean as
the delivery target, with exact power and stock accounting on the
recorded bin means. It allows a new initial inventory in every
window and measures day coverage over the scored windows. Actual
inverter and storage response, sub-bin transients, stock carry and
new-site transfer remain unverified.
[TalTech data](https://doi.org/10.48726/6hayh-x0h25) ·
[Verification](pv-direct-reserve-verification.json).
