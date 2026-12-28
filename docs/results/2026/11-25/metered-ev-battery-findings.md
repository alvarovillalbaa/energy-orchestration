# EV charging and battery dispatch on matched household days

Shifting EV charging by clock while using a 2 kWh battery reduced the daily
peak relative to battery-only dispatch on 17 of 73 charging days and raised
it on 8. The mean daily peak reduction was 0.042 kW. The combined case
increased total modeled grid imports by 2.830 kWh relative to battery-only
dispatch across those days.

| Comparison | Lower daily peak | Equal | Higher | Mean reduction |
| --- | ---: | ---: | ---: | ---: |
| Clock shift vs. recorded | 18 | 44 | 11 | 0.028 kW |
| Battery vs. recorded | 37 | 36 | 0 | 0.087 kW |
| Clock shift and battery vs. recorded | 47 | 21 | 5 | 0.129 kW |
| Clock shift and battery vs. battery | 17 | 48 | 8 | 0.042 kW |
| Conditional optimum with shift vs. with recorded EV | 17 | 49 | 7 | 0.031 kW |

The combined evening peak was lower than the battery-only peak on 8 days
and higher on 6. The full-day interaction between the policies was positive
on 8 days, zero on 58 and negative on 7, with a mean of +0.014 kW. On January
22 the interaction was +0.4659 kW while the combined peak was 1.8636 kW
against 1.566 kW recorded. The battery offset part of the 2.3295 kW peak
created by the shift, which illustrates what a positive interaction measures.
On December 6, the shift and battery together reached 1.761 kW, compared
with 1.702 kW under battery-only dispatch. The exact feasible peaks under
the two fixed EV profiles were also 1.761 and 1.702 kW that day.

The conditional optimum comes from the continuous stock and power constraints
with a fixed EV profile. Across the charging days, the battery policy's mean
gap to that bound was 0.104 kW with recorded EV charging and 0.094 kW
with the shifted profile. The [study design and proof](../../../../successors/metered-ev-battery-v1/README.md)
derive the bound from consecutive intervals and audit its attainment backwards.

The frozen EN-05 schedule contains 103 sessions across 73 analyzed days.
The audit reconstructed all 1,752 schedule intervals from the source,
checked 4,176 dispatch intervals and certified 174 exact conditional peaks.
All 14 no-charge controls agreed within the EV pairs. The ledger also
retains 8 boundary-censored and 271 unavailable days. The comparison uses
one-hour values and assumes daily empty stock, inferred connection windows
and ideal current-interval observation. Real connection availability, meter
latency and field performance still require measurement.

[Exact day ledger](../../../../successors/metered-ev-battery-v1/results/study.json) ·
[Audit](../../../../successors/metered-ev-battery-v1/results/audit.json) ·
[Verification](metered-ev-battery-verification.json) ·
[Source data and licensing](https://data.open-power-system-data.org/household_data/2020-04-15).
