# TalTech sizing by the independent current-bias limit

With the same 1 W terminal reserve and ±50 µV of voltage
bias per cell, **±25 µA of independent current bias**
admits 82 strings and excludes 81 at 4.0400 V per cell.
The new brackets locate the transition for each count.
[EN-02 exact bias limits](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-bias-limit-findings.md)

| Parallel two-cell strings | Cap per cell (V) | Maximum current-bias radius (µA), bounds rounded outward |
|---:|---:|---:|
| 80 | 4.0760 | 29.256–29.356 |
| 81 | 4.0400 | 20.696–20.796 |
| 82 | 4.0400 | 46.926–47.012 |

A bias radius up to the lower bracket endpoint has an
attaining archived pair. A radius above the upper endpoint
is excluded. For 81 and 82 strings at 4.0400 V, the
brackets locate how much independent error each count can
absorb at the same cap and power requirement.

These sensitivities use the fixed TalTech path with a
912.733498 W terminal requirement plus 1 W, rounded,
and 100 µA of allowed quarter-current difference.
Measured instrument uncertainty and stock-dependent pack
acceptance remain open.
[Prior bias bands](solar-hakadi-bias-reserve-sizing.md) ·
[Exact bounds and inputs](solar-hakadi-bias-limit-sizing.json)
