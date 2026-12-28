# The common PV commitment is limited by storage within one day

Across all 83 complete TalTech dates, including every indefinite
ordering of those profiles, the common commitment increases from
**48.49%** of the preceding-quarter target with means and extrema
to **52.54%** when the summaries retain counts and sums in 256 W
bands. Both limits hold at 2,100 W and 4,620 W. They hold with zero
opening stock and every carryover retention from 0% to 100%.
[EN-01 compact exchange](../../../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md) ·
[Exact thresholds](../../../../successors/pv-compact-carryover-v1/results/study.json)

| Summary | No stock carried | 50%, 75%, 90% or 100% retained | First failing target with 50% retention |
| --- | ---: | ---: | ---: |
| Means | 0.00% | 34.90% | 34.91% |
| Means and extrema | 48.49% | 48.49% | 48.50% |
| Extrema and 256 W bands | 52.54% | 52.54% | 52.55% |

Both the eight observed runs and arbitrary repetition give this
table. The nine omitted dates split the observed runs and retain
their missing quarter indices. At 52.55%, the July 22 band summary
admits an arrangement requiring **346.528434 Wh** within that day
against **346.5 Wh** installed. At 48.50%, the July 20 extrema
summary admits a requirement of **346.520059 Wh**. More energy
retained at handoff cannot increase the within-day capacity. The
passing zero-stock endpoints and those within-day exclusions extend
the two bounds to every intermediate retention.

Keeping means alone leaves opening-quarter deficits compatible with
the input on some days. At zero retention, the next positive grid
point requires 0.000049444 Wh before service on June 3 in the observed
run. At 50% retention the means-only limit reaches 34.90%, and July
23 blocks 34.91% through within-day capacity. The exact transition
between 0% and 50% retention is outside the sampled means-only cases.
[Adjacent exclusions and minimum stock audit](../../../../successors/pv-compact-carryover-v1/results/audit.json)

The audit verifies 60 feasible maxima and the 60 adjacent exclusions
over both plant power ratings. A separate replay uses only the
sealed quarter-hour payload from EN-01. The scenario uses retrospective
summary compatibility, one hypothetical stock and converter model,
and an assumed proportional handoff loss. It leaves the timing of data
availability, field delivery and transferable storage requirements open.
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[Consumer verification](pv-compact-carryover-verification.json)
