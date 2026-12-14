# A fixed closing reserve increases delivery and reduces complete-service days

At 2,100 W with a closing reserve of 173.25 Wh, the reserve-only selector
delivered **715.172 kWh** across 56 days. The selector that also required
restoring opening stock in its historical tests delivered **555.574 kWh**.
Both met the closing reserve on all 56 days. Full service fell from **55 to
47 days**, so the primary criterion failed. The higher-delivery policy
added 37.96 Wh of aggregate unmet energy across the test dates.
[TalTech AC inverter data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Frozen protocol](../../../../successors/pv-terminal-reserve-v1/protocol.json)

| Directional cap | Closing reserve | Restore opening, delivered (kWh) | Reserve only, delivered (kWh) | Restore opening, full service and reserve | Reserve only, full service and reserve |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2,100 W | 25% | 555.574 | 715.172 | 55/56 | 47/56 |
| 2,100 W | 50% | 555.574 | 715.172 | 55/56 | 47/56 |
| 2,100 W | 75% | 555.574 | 715.172 | 55/56 | 47/56 |
| 4,620 W | 25% | 682.800 | 1,065.391 | 54/56 | 49/56 |
| 4,620 W | 50% | 676.063 | 1,051.146 | 54/56 | 49/56 |
| 4,620 W | 75% | 662.878 | 1,006.213 | 55/56 | 49/56 |

At 4,620 W and a 50% reserve, both selectors complete 55 daily delivery
schedules with the same aggregate unmet energy of 16.93 Wh. The combined
success count drops from 54 to 49 as the closing reserve becomes binding
more often. Aggregate closing-stock shortfall rises from 82.92 to 304.75 Wh.
At a 75% reserve and 4,620 W, both arms serve every scheduled bin across
all 56 dates. Closing reserve still distinguishes 55 from 49 passing days.
[Daily stock, curtailment and delivery ledgers](../../../../successors/pv-terminal-reserve-v1/results/study.json)

## Fixing the opening inventory isolates the scheduling effect

For each 2,100 W day at the 50% reserve, the retrospective comparison
holds the restore-opening arm's actual opening inventory fixed. Dropping
the requirement to return to that opening raises the maximum fully served
fraction on 50 of 56 days. The gains average **23.82 percentage points**
across all 56 dates, with a maximum of 47 points on the one-percent grid.
The retrospective result gives the available flexibility in the sampled
plant model. Before-day commitments choose their fraction using only
the most recent 14 complete observed dates and their own current opening.
The archived day enters dispatch and the hindsight calculation afterward.

The successor exactly reproduces 112 daily records of the predecessor's
trailing policy at zero fixed reserve. A reverse-time audit verifies the
historical support and next-grid refusal for each of the 672 new policy-day
decisions. It independently checks ten-second dispatch and actual stock
carry. The recorded AC generation comes from EN-01. The 346.5 Wh store,
81% round-trip efficiency, converter limits, current-bin feedback and gap
reset are modeled. Measured causality and latency, battery behavior and
transfer to another installation remain open.
[Predecessor](pv-cyclic-commitment-verification.json) · [Verification](pv-terminal-reserve-verification.json)
