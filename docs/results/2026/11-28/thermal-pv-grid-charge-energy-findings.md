# Less grid charging can coincide with more total grid import

Across **675 modeled two-day paths**, the smallest import cap
requires **1.111–4.950 kWh** of AC grid energy for battery charging.
Halfway from that cap to the local-surplus-only cap, the minimum
falls to **0.469–1.867 kWh**. The midpoint needs **22.35–50.00%**
of the grid charging energy at the smallest cap on its own path.
The medians of the two energy distributions are **1.111** and
**0.528 kWh**. The battery is 2 kWh with a 3 kW converter and a
1 kWh opening and terminal floor. [TalTech AC PV data](https://data.taltech.ee/records/6hayh-x0h25)

| Import cap for each path | Paths needing grid charging | Minimum grid charging (kWh AC) | Median (kWh AC) | Maximum (kWh AC) |
|---|---:|---:|---:|---:|
| Smallest feasible with grid charging | 675 | 1.111 | 1.111 | 4.950 |
| Midpoint between the two caps | 675 | 0.469 | 0.528 | 1.867 |
| Smallest feasible using only local surplus | 0 | 0.000 | 0.000 | 0.000 |

Total AC import also includes direct service to load. Under the
inherited grid-first rule for nonnegative net load, the midpoint
increases total import in **253 of 675** paths, by as much as
**0.943 kWh**. The median total change is **−0.078 kWh**.
At the surplus-only minimum cap, **223** paths still use more total
grid energy than at their assisted minimum.

Each EN-05 recovery schedule reduces minimum grid charging in 83
of its 225 comparisons at the corresponding assisted minima and
in 49 at the midpoints. Both schedules tie the original in their
remaining cases. The largest reduction at the assisted minima is
**2.712 kWh** with the same-hour excess schedule. Each comparison
uses the cap appropriate to its own thermal path.

The analysis uses the ordered TalTech PV projection, modeled wind
and other site loads, and the three frozen thermal paths. The two-day
windows overlap. Opening battery inventory, information about future
loads and the inherited zero-solar end-of-day quarter are fixed inputs.
The results quantify energy under the specified dispatch priority.
Field performance, contractual grid limits and tariff effects remain open.

The independent audit verifies minimum grid charging and total imported
energy for 2,025 cases using the backward value function over 34,992,000
ten-second steps. [Method](../../../../successors/thermal-pv-grid-charge-energy-v1/README.md) ·
[Exact results](../../../../successors/thermal-pv-grid-charge-energy-v1/results/study.json) ·
[Verification](thermal-pv-grid-charge-energy-verification.json)
