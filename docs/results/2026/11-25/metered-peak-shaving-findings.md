# Battery capacity and the timing of household export

With a **1 kW battery and 90% efficiency in each direction**, a
2 kWh capacity could reduce the daily peak of hourly net import
by 20% on **321 of 623 complete days with a positive baseline
peak**. On the other 302 days, the recorded same-day surplus
could not support the cap from empty inventory, even with no
capacity limit. The highest minimum capacity among feasible days
was **1.6174 kWh**, rounded up. [Open Power System Data release](https://data.open-power-system-data.org/household_data/2020-04-15) ·
[Frozen protocol](../../../../successors/metered-peak-shaving-v1/protocol.json)

## What limited peak reduction

The three residences have recorded directional grid counters and
documented PV channels. The post-hoc decomposition compares the
total charge supply to mandatory withdrawals and then checks their
order in time.

| Residence | Complete days with a positive peak | Target attainable | Enough total charge, available too late | Insufficient charge even if reordered |
| --- | ---: | ---: | ---: | ---: |
| 3 | 294 | 216 | 44 | 34 |
| 4 | 102 | 38 | 41 | 23 |
| 6 | 227 | 67 | 63 | 97 |
| All | 623 | 321 | 148 | 154 |

Increasing power from 1 to 3 kW changed neither the
classifications nor the minimum feasible capacities. The
lossless comparison admits three more positive-peak days. There
are four additional complete days with a zero net-import peak.

At a fixed peak cap, every excess import determines a mandatory
stored-energy withdrawal. Charging comes from the other hours'
net exports, limited by power and efficiency. Beginning with an
empty terminal state, the backwards calculation gives the least
stock needed at every boundary. A positive required stock at
the start certifies an empty-start obstruction. The largest
required stock gives the minimum capacity when a feasible path
exists. This result uses the whole day's observations.

## Measurement boundary

The release contains 38,454 hourly register labels. The study
schedules 26,352 hour roles in the selected 2016 UTC calendar.
Of 1,098 site-days, 471 remain unavailable because at least one
hour has a missing counter or a publisher interpolation flag.
Each admitted increment uses two consecutive labels. The source
pipeline retains the last reading in each hourly bucket, so the
increments are assigned to the later bucket.

Both directional counters increased in 4,912 hours of admitted
days. The study nets those increments at hourly scale. It preserves
no within-hour ordering, power spike or export opportunity. Charging
uses the net export profile. The same 24-hour UTC boundary resets
inventory to zero between days. Limits for multi-day operation,
interval tariff peaks, causal dispatch or other households require
their own evaluation. [Publisher processing description](https://github.com/isc-konstanz/household_data/blob/2020-04-15/processing.ipynb)

## Verification

The separate reader and sizing audit reconstruct all 2,508 model
roles, check 815,100 interval lower bounds and verify 1,306 feasible
inventory paths. Both Python runtimes reproduce the same study,
audit and timing decomposition.

[Acquisition](../../../../successors/metered-peak-shaving-v1/acquisition.json) ·
[Exact study](../../../../successors/metered-peak-shaving-v1/results/study.json) ·
[Independent audit](../../../../successors/metered-peak-shaving-v1/results/audit.json) ·
[Timing decomposition](metered-peak-shaving-timing.json) ·
[Verification](metered-peak-shaving-verification.json)
