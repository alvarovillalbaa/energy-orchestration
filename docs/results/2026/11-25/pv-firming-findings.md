# Power limits and curtailment in five-minute DC firming

The fixed-coefficient schedule can be delivered in **114 of 144 runs**
with sample-linear generation, a symmetric 50 W per-module converter
and mandatory surplus capture. Allowing surplus curtailment raises that
count to **127 of 144**. The other 17 runs have a power deficit above 50 W
even with freely chosen initial inventory and capacity. In the wider
retrospective ramp case, the corresponding counts are **84 and 91**.
[EN-01 schedule input](../../../../../solar-capture/successors/pv-firming-input-v1/README.md) ·
[IEA PVPS Task 13 dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/).

| Generation model, fixed-coefficient schedule | Largest charge / discharge power (W) | Largest no-spill capacity (stored Wh) | Runs at 50 W, capture / spill | Runs at 100 W, capture / spill |
| --- | ---: | ---: | ---: | ---: |
| Sample-linear | 153.29 / 152.51 | 13.69 | 114 / 127 | 138 / 140 |
| 1× ramp | 156.93 / 162.56 | 437.53 | 107 / 113 | 135 / 136 |
| 2× ramp | 234.34 / 218.33 | 882.16 | 84 / 91 | 116 / 117 |

Power and energy refer to one module. Capacity in the table assumes
the available directional power meets each run's limits. Feasibility
counts require exact service at all times throughout a run. At 50 W
and sample-linear generation, the largest minimum spill-allowed capacity
among the 127 feasible fixed-coefficient runs is 9.43 stored Wh.

The schedule with persistence has a smaller maximum sample-linear
no-spill capacity than the fixed coefficient, 9.10 versus 13.69 Wh,
and higher maximum discharge power, 186.65 versus 152.51 W. At 50 W
and sample-linear generation it delivers 96 runs with capture and 120
with spill. The comparison makes both the power and energy constraints
visible when choosing a schedule.

The lossless ablation recovered all 1,728 EN-01 knot capacities. In the
2× ramp case, the fixed-coefficient schedule needs more capacity when
the bound covers interval interiors in 142 of 144 runs. The largest
increase is 1.83 Wh, from 47.10 to 48.93 Wh on August 14 from 10:45 to
11:05 on the archive clock. Sample-linear stock reaches its extrema
on the knots in all runs.

The converter model uses 90% efficiency in each direction, instantaneous
local DC mismatch, free terminal stock and one initial inventory chosen
per run for all admitted PV paths. The input observations are I-V sweep
maximum-power estimates. The within-interval generation, ramp limits,
converter behavior and availability of immediate curtailment are modeled.
Measured storage behavior and delivered AC output remain unverified.
[Frozen method](../../../../successors/pv-firming-v1.0.1/README.md) ·
[Exact result with binding witnesses](../../../../successors/pv-firming-v1.0.1/results/study.json) ·
[Verification](pv-firming-verification.json).
