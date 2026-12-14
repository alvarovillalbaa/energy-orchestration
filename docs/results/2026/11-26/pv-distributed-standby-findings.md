# Equal standby energy at different times

With a **2.1 kW converter** and five-minute PV means and extrema,
a **1 W** auxiliary draw requires a **24-basis-point** reduction of
the original delivery fraction when applied every ten seconds.
Charging the same **24 Wh per day** at day end requires
**50 basis points**. The modeled AC delivery reductions are
2.713 and 5.653 kWh across the 56 dates. Both placements support
the original targets at 6 mW on the registered 1 mW grid. At
7 mW the July 13, 2023 drawdown exceeds the stock capacity in
both comparisons.

| Converter | PV summary | Day order | Zero draw | 0.1 W | 1 W | 5 W |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 2.10 kW | Mean | Observed | 13 | 19 / 21 | 75 / 94 | 327 / 420 |
| 2.10 kW | Mean | Any | 115 | 119 / 120 | 162 / 169 | 449 / 458 |
| 2.10 kW | Mean + extrema | Observed | 0 | 2 / 5 | 24 / 50 | 138 / 253 |
| 2.10 kW | Mean + extrema | Any | 16 | 18 / 18 | 87 / 87 | 437 / 437 |
| 4.62 kW | Mean | Observed | 74 | 77 / 78 | 108 / 121 | 315 / 619 |
| 4.62 kW | Mean | Any | 119 | 122 / 124 | 156 / 178 | 411 / 622 |
| 4.62 kW | Mean + extrema | Observed | 21 | 23 / 23 | 36 / 55 | 255 / 404 |
| 4.62 kW | Mean + extrema | Any | 39 | 41 / 41 | 87 / 87 | 437 / 437 |

Values are minimum uniform reductions in basis points of delivery
fraction. Paired entries give distributed draw and end-of-day
charge, respectively. With extrema and an arbitrary day order,
their reductions coincide at both converter limits throughout
the tested range. [Protocol](../../../../successors/pv-distributed-standby-v1/protocol.json) ·
[Machine results](../../../../successors/pv-distributed-standby-v1/results/study.json)

## Why the time of the draw matters

The auxiliary draw is paid directly from the model's 346.5 Wh of
deliverable stock. A distributed charge applies before the
capacity clip. It can use incoming energy that would otherwise
spill when the battery is full. A charge at day end must come
from the stock remaining after all capacity clips. Earlier draws
can also deepen an intraday deficit. The figures quantify the
net effect for the retained profiles.

Every admitted date pays the same standby energy in both
placements, including the final day of a run and the solitary
day. The earlier midnight analysis charged only linked
midnights. The observed chronology can use initial inventory to
cover a day with negative net replenishment. The arbitrary-order
guarantee also requires every admissible profile to support
repetition. [Earlier midnight study](pv-carry-midnight-debit-findings.md)

## Evidence and scope

The exact bounds keep each five-minute PV sum and its registered
range. With constant auxiliary draw, the stock increment remains
a concave piecewise-linear function of PV power in a slot.
Concentrated powers minimize net gain and negative partial
increments. Their possible ordering sets the prefix, suffix and
capacity requirements. The independent audit uses block transfers
to reproduce 64 rate cases and both milliwatt frontiers. It also
reconstructs 336 native day ledgers at 1 W from the measured
order and two stress orders. [Verification](pv-distributed-standby-verification.json)

EN-03 reuses the pinned ten-second EN-01 projection of one
Estonian house. Both daily placements are hypothetical stock
loads under exact retrospectively supplied summaries. Field
auxiliary power, converter behavior, self-discharge and
unseen PV profiles remain unverified. [TalTech source](https://data.taltech.ee/records/6hayh-x0h25)
