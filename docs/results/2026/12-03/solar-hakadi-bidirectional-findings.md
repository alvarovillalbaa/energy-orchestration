# Joint TalTech charge and discharge sizing

The existing 100-run TalTech dispatch witness uses 1,014.148331 W AC
charge, 1,015 W AC discharge and 54.301999933 Wh of AC-deliverable
stock, rounded here. The exact stock is `814529999/15000000 Wh`.
The comparison uses 90% conversion in each direction and 0–2 s of
equivalent cutoff persistence.
[Dispatch witness](../../../../../solar-capture/docs/results/2026/12-03/pv-hakadi-minimum-replacements-findings.md) ·
[TalTech dataset](https://data.taltech.ee/records/6hayh-x0h25)

| Charge cap per cell (V) | Minimum strings at 2C over all 15 cutoff settings | Minimum strings at 1C for the fixed witness |
|---:|---:|---:|
| 4.0227 | 82 | 105–106 |
| 4.0650 | 81 | 105–106 |
| 4.0704 | 81 | 105–106 |
| 4.1000 | 80 | 105–106 |

Each count is the number of parallel two-cell strings. At 2C,
the charge minimum clears discharge power and stock at every tested
grid and error setting. The weakest selected 2C work lower bound
is 104.551737696 Wh at 80 strings. At 1C, 105 strings suffice in
13 of the 15 settings for every tested charge cap. On the 5 mV
and 10 mV grids with ±5 mV extra common cutoff error, the upper
stock bound at 105 strings is 53.011506713 Wh rounded up, so
the fixed witness requires 106. A different dispatch with lower
stock could still use 105 in those two settings.
[Charge count evidence](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-count-frontier-findings.md) ·
[Discharge grid evidence](solar-hakadi-grid-stock-findings.md)

At 1C on the 10 mV grid with ±2.5 mV extra error, the work
margin over the fixed witness at 105 strings is just 0.336 mWh
rounded. The inherited continuous-cutoff bound at 104 strings
is at most 1,012.29336 W even at the zero-timer, zero-offset
case that every robust design here must cover.
[Continuous cutoff evidence](../12-02/solar-hakadi-continuous-cutoff-findings.md)

Exact replay and an independent count scan checked all 120 rows
using a Gitless stage. Only JSON crossed repository boundaries.
The screen combines independent charge and discharge resources
under even sharing and a constant charge cap. Synchronized series
current and available charge power along the full stock trajectory
remain unverified.
[Study](../../../../successors/solar-hakadi-bidirectional-v1/README.md) ·
[Verification](solar-hakadi-bidirectional-verification.json)
