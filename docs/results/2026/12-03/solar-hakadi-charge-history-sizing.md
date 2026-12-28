# TalTech recharge screen with matched preceding discharge labels

The TalTech 2C stock comparison selects discharge traces at
2C. Requiring both recharge traces to follow a 2C discharge
in the archive excludes the 80-, 81- and 82-string
cases at their selected charge caps. This exclusion holds
with fixed window starts under the four-quarter 100 µA test,
the stated sensor bias bounds and the 1 W terminal reserve.
[EN-02 history screen](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-history-findings.md) ·
[Prior joint resource comparison](solar-hakadi-bidirectional-findings.md)

| Parallel two-cell strings | Cap per cell (V) | Pooled radius per trace (ms) | Radius with both recharge traces following 2C |
|---:|---:|---:|---|
| 80 | 4.0760 | 23.0 | Excluded at zero |
| 81 | 4.0400 | 10.5 | Excluded at zero |
| 82 | 4.0400 | 28.2 | Excluded at zero |

All pooled limits have witnesses from the 1C / 1C archive
stratum. With 82 strings and 4.0400 V per cell there is also
a 22.4 ms witness using the recharge after 2C for cell 1 and
after 1C for cell 2. That witness uses unequal histories across
the two cells. A successful screen using matched labels would
still need chronological stock continuity and synchronized
pack measurements before transfer to operation.
[Bound producer artifact and all ordered combinations](solar-hakadi-charge-history-sizing.json) ·
[Pooled radius screen](solar-hakadi-start-jitter-sizing.md)
