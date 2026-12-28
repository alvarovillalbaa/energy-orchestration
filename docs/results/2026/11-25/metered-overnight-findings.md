# Overnight carry raises the attainable peak-reduction count

At **1 kW, 2 kWh and 90% efficiency in each direction**, carrying
charge overnight raises the maximum count from **321 to 529 of 623
positive-peak days**. All 321 daily-empty successes can be preserved.
The previous-day threshold rule reaches 234 and the self-consumption
rule reaches 185. All arms use the same 20% reduction target on each
day's realized peak hourly net import.
[Original household data](https://data.open-power-system-data.org/household_data/2020-04-15) ·
[Registered comparison](../../../../successors/metered-overnight-v1.0.1/protocol.json)

## Same meter records, different inventory boundaries

| Capacity (kWh) | Daily-empty optimum | Overnight optimum | Overnight, preserving daily-empty successes | Self-consumption rule | Previous-day threshold rule |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 317 | 490 | 489 | 112 | 180 |
| 2 | 321 | 529 | 529 | 185 | 234 |
| 5 | 321 | 546 | 546 | 303 | 265 |

At 2 kWh, the overnight optimum reaches 286 of 294 positive-peak
days at residence 3, 83 of 102 at residence 4, and 160 of 227 at
residence 6. Moving to 5 kWh adds 17 days to the offline maximum.
The two rule rankings reverse at 5 kWh. The 295-day difference
between the best tested 2 kWh rule and the optimum includes both
policy choice and perfect information.

The 627 complete days form **27 consecutive runs**, the longest
with 167 days. Four zero-peak days can contribute charging and
carry but never count toward the target. The 471 unavailable
site-days cut continuity. The model imposes empty inventory at
each run's start and end.

## Exact state and timing checks

The forward solve keeps the maximum reachable inventory at each
attainment count. Each day's upper transition is a shifted and
capped affine map on its admissible starting-stock interval.
A backward pass constructs an attaining empty-terminal trajectory.
The audit reparses the meter counters and independently optimizes
minimum required stock for every count. It certifies 162 exact
optima and checks 162 inventory witnesses.

Both rules replay the current hour's realized net rate as an ideal
available observation. Their input history ends at that hour.
The day's final baseline peak enters only scoring. The previous-day threshold uses an
authored 1 kW value at the start of each run. For comparison with
the empty-terminal bound, the audit verifies that omitting part
of the original charging can leave terminal inventory empty while
preserving every original discharge and peak score.

The original invocation stopped before solving because the 1 kW
rule threshold had been documented in prose and omitted from the
executable fields. Version 1.0.1 adds the field and binds the
unchanged model. The corrected study and audit reproduce exactly
on Python 3.11 and 3.12.
[Deviation](../../../../successors/metered-overnight-v1.0.1/deviation.md)

The result covers hourly netted measurements from three residences
and an authored battery. Verification of current-hour telemetry,
subhour peaks, battery life and field control remain open.

[Exact study](../../../../successors/metered-overnight-v1.0.1/results/study.json) ·
[Independent audit](../../../../successors/metered-overnight-v1.0.1/results/audit.json) ·
[Verification](metered-overnight-verification.json)
