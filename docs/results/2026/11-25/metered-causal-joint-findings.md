# Hourly joint EV planning raises the import peak

On the same 73 charging days, hourly joint EV and battery planning
increased the mean daily import peak by **60.5 W** over the EN-05
clock schedule when the battery could track realized net power
within each modeled hour. It improved 7 days, worsened 20 and tied 46.
With battery requests issued from the forecast, the mean increase
was **97.0 W**. All 103 inferred EV energy obligations were fulfilled
in every arm. The primary improvement criterion failed.
[Frozen protocol](../../../../successors/metered-causal-joint-v1/protocol.json) ·
[OPSD household data](https://data.open-power-system-data.org/household_data/2020-04-15)

| Battery actuation and EV schedule | Mean daily hourly peak (kW) | Days at least 20% below recorded peak |
| --- | ---: | ---: |
| Tracking, EN-05 clock | 1.400 | 23/73 |
| Tracking, joint | 1.461 | 21/73 |
| Scheduled, EN-05 clock | 1.544 | 10/73 |
| Scheduled, joint | 1.641 | 7/73 |
| Joint perfect-foresight reference | 1.275 | 34/73 |

All 14 no-charge controls give identical results between the EV
policies at a fixed actuation mode. Across those days, tracking met
the 20% reduction on seven days and scheduled actuation on zero.
[Paired metrics and source dispositions](../../../../successors/metered-causal-joint-v1/results/study.json) ·
[Perfect-foresight benchmark](metered-joint-ev-storage-findings.md)

## Where the peak difference arises

A post-capture diagnostic fixed each EV schedule as issued and gave its
battery perfect foresight. This separates the change in the best peak
attainable with those EV hours from the change in the remaining battery
dispatch gap.

| Battery mode used to issue the EV schedules | Peak change from EV timing (W) | Change in battery dispatch gap (W) | Total peak change (W) |
| --- | ---: | ---: | ---: |
| Tracking | +60.44 | +0.06 | +60.50 |
| Scheduled | +65.27 | +31.74 | +97.01 |

In the tracking arm, almost all the mean increase remains even when
both batteries are dispatched optimally after the EV schedules are
fixed. The diagnostic checks 292 fixed-schedule optima and closes the
two terms on every paired day. [Exact diagnostic](../../../../successors/metered-causal-joint-v1/results/hindsight-audit.json)

## Replay scope

Planning uses the per-hour median of up to seven earlier admitted
days and opens an inferred session card at its modeled release. No
meter value from the current hour enters the EV command. Tracking
uses the interval mean as a stand-in for net power available to local
battery feedback. Scheduled requests only use the current reading
to limit charge to available surplus or discharge to local demand.
Both modes use the same 2 kWh, 1 kW battery, 90% one-way efficiency
and empty daily start. The source covers one residence with substantial
gaps. Actual connection telemetry, subhour peaks and new sites remain
unverified. [Verification](metered-causal-joint-verification.json)
