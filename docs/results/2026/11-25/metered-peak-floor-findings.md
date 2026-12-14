# A same-day threshold retains most of the modeled peak-shaving opportunity

A 1 kW, 2 kWh battery with 90% efficiency in each direction meets
the 20% peak reduction target on **468 of 623 days** when its
threshold follows the uncontrolled peak observed so far that day.
That result includes the rule that conserves energy below the
controlled peak already incurred. The same-day threshold alone
reaches 465 days, the previous-day threshold reaches 234, and the
perfect-foresight maximum is 529.
[Metered household archive](https://data.open-power-system-data.org/household_data/2020-04-15) ·
[Frozen comparison](../../../../successors/metered-peak-floor-v1/protocol.json)

| Capacity (kWh) | Self-consumption, ordinary → peak floor | Previous-day threshold, ordinary → peak floor | Same-day threshold, ordinary → peak floor | Perfect-foresight maximum |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 112 → 214 | 180 → 181 | 380 → 388 | 490 |
| 2 | 185 → 297 | 234 → 234 | 465 → 468 | 529 |
| 5 | 303 → 373 | 265 → 265 | 504 → 506 | 546 |

At 2 kWh, reserving energy below the peak lowers daily peak power
on 252 days for self-consumption, five for the previous-day
threshold and eleven for the same-day threshold. The target count
can stay unchanged when both versions already meet or both miss
the 20% target. For the same-day rule with the floor, the three
residences attain 260 of 294, 63 of 102 and 145 of 227 positive-peak
days. The metrics preserve all four complete zero-peak days for
inventory carry.
[Complete run and site results](../../../../successors/metered-peak-floor-v1/results/study.json)

## Inventory and peak ordering

The ordinary threshold depends on uncontrolled inputs shared by
both versions of each rule. The modified version discharges only
toward the higher of that threshold and the maximum controlled
import since midnight. A higher target preserves at least as much
stock given the same initial stock. At any hour, retaining more
stock weakly lowers the following peak. For the same starting stock
and already incurred peak, applying the floor gives exactly the same
updated peak. The paired state and peak inequalities follow by
induction, including across midnight when the peak resets.
[Algebraic proof](../../../../successors/metered-peak-floor-v1/README.md)

With the 2 kWh battery, the self-consumption floor reduces modeled
discharged energy from 699.762 to 660.423 kWh and conversion losses
from 164.456 to 157.193 kWh across the archive. The metrics describe
an authored battery and a peak-minimization rule. They provide
separate measures of throughput, losses and hourly net import.

## Evidence boundary

All rules receive the same ideal current-hour net rate. The
same-day threshold can use that hour to update the running
uncontrolled peak. The final realized daily peak enters the score.
Actual meter latency, operation within the hour, battery aging and
field response remain open. The 27 contiguous runs begin empty.
The audit verifies that unused terminal charge can be removed
retrospectively while preserving the discharge sequence.

An independent reader and recurrence verify 135,432 paired hourly
stock and peak inequalities. The earlier self-consumption and
previous-day traces match exactly. Python 3.11 and 3.12 reproduce
the results and audit byte for byte.
[Independent audit](../../../../successors/metered-peak-floor-v1/results/audit.json) ·
[Verification](metered-peak-floor-verification.json)
