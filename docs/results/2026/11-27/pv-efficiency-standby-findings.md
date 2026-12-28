# Efficiency can offset standby loss only up to a stock limit

With **346.5 Wh** of deliverable stock, a **2.1 kW converter** and
five-minute PV means and extrema, a constant **1 W** of standby
requires **86.3924%** conversion efficiency to meet the original
commitments across the four observed runs. Serving arbitrary
repetitions of the 56 days requires **88.3150%**. Here efficiency is
the fraction of incoming AC charge added to deliverable AC stock.
The thresholds are rounded displays of exact rational values.
[Exact polygons](../../../../successors/pv-efficiency-standby-v1/results/study.json) ·
[Prior capacity comparison](pv-standby-capacity-findings.md)

| Conversion efficiency | Maximum standby in observed order | Maximum standby under arbitrary repetition |
| ---: | ---: | ---: |
| 81% | 0.006309 W | Infeasible at 0 W |
| 85% | 0.750647 W | 0.528962 W |
| 90% | 1.643175 W | 1.239434 W |
| 95% | 2.534473 W | 1.949907 W |
| 100% | 3.425720 W | 2.660297 W |

At 1 W and at the 100% efficiency limit, the binding observed
window crosses from July 12 to July 13. Arbitrary order replaces
the July 13 prefix with a longer loss through the August 28
prefix. This splice is allowed by the profile catalogue. Both
constraints bind at 346.5 Wh of stock. No efficiency through
100% supports 5 W for these commitments with extrema.

The 4.62 kW converter with means and extrema requires 86.4095%
in observed order and 88.3150% under arbitrary repetition at 1 W.
The mean-only arms use their own lower-information commitments.
A direct comparison of their standby ceilings includes those
differences in contracted delivery and summary sets.

Each of the eight feasible regions is continuous in efficiency
and standby power. The audit reconstructed the **52** attainable
constraints and checked **47** surviving vertices with forward
stock settlement and backward reserves. It independently reproduced
all **64** requested slices. The 24 matched fixed-capacity anchors
at 81% agree with the previous study.
[Method](../../../../successors/pv-efficiency-standby-v1/README.md) ·
[Verification](pv-efficiency-standby-verification.json)

The EN-01 source owns the generation data. The EN-03 result uses
56 admitted days from one installation and supplies initial stock
for each run. Conversion and standby are constant sensitivity
parameters. Real efficiency maps, standby behavior, pack nameplate
capacity and performance beyond the catalogue remain open.
[TalTech observations](https://data.taltech.ee/records/6hayh-x0h25)
