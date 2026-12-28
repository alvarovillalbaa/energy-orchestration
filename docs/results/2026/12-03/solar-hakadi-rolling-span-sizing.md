# TalTech recharge screen by moving-average duration

Under the fixed TalTech demand and **1 W terminal reserve**,
the earliest moving-average durations satisfying the
100 µA difference limit are 9.7 s, 9.5 s and 8.9 s on
the 100 ms grid. The separate fixed-quarter condition
continues to apply.
[EN-02 exact duration grid](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-rolling-span-findings.md)

| Parallel two-cell strings | Cap per cell (V) | Last excluded duration (s) | First qualifying duration (s) |
|---:|---:|---:|---:|
| 80 | 4.0760 | 9.6 | 9.7 |
| 81 | 4.0400 | 9.4 | 9.5 |
| 82 | 4.0400 | 8.8 | 8.9 |

At the common 4.0400 V cap, the additional string makes
the 8.9–9.4 s grid band feasible under the modeled
comparison. This table describes the three selected
configurations with ±10 µA of independent current bias
and ±50 µV of voltage bias per cell.

The power floor remains the fixed TalTech terminal demand
of 912.733498 W plus the reserve, rounded. The time
comparison uses the independent archive windows at their
declared interpolation. Synchronized recharge along the
stock trajectory remains open.
[Prior moving-gap comparison](solar-hakadi-rolling-gap-sizing.md) ·
[Bound inputs and duration bands](solar-hakadi-rolling-span-sizing.json)
