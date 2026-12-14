# TalTech sizing with exact charge agreement in each quarter

The TalTech 100-run dispatch witness needs **1,014.148331 W AC**
of charge, rounded, or **912.733498 W** at the pack terminals at
90% charge efficiency. The stricter EN-02 archive screen excludes
the four earlier minimum 2C counts when the cell currents must
match over every 2.5-second quarter of the ten-second window.
Both screens use the same AC rating, terminal power floor and
per-cell voltage caps.
[Verified dispatch and earlier count comparison](solar-hakadi-bidirectional-findings.md) ·
[EN-02 quarter-window certificate](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-quarter-window-findings.md)

| Per-cell charge cap | Earlier exact half-window count at 2C | Necessary strings at 2C with exact quarter matching |
|---:|---:|---:|
| 4.0227 V | 82 | At least 83 |
| 4.0650 V | 81 | At least 82 |
| 4.0704 V | 81 | At least 82 |
| 4.1000 V | 80 | At least 81 |

Agreement in both quarters of a five-second half implies
agreement over the half. The earlier exclusions for all smaller
counts therefore apply. The positive quarter discrepancies
exclude the earlier minima, giving the new necessary counts
across all 15 discharge cutoffs at each cap. The exact
minimum and sufficient count for quarter matching remain open.
[Exact inputs and verified lower bounds](solar-hakadi-quarter-window-sizing.json)
