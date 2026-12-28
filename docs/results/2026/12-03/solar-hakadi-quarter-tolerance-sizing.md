# TalTech sizing with 100 µA of quarter-current difference

For the fixed 54.302 Wh TalTech dispatch, the Hakadi archive
supports a minimum of **82, 81, 81 and 80** parallel
two-cell strings at the four charge voltage caps if every
2.5-second mean may differ by up to 100 µA. The same
1,014.148331 W AC charge requirement at 90% efficiency
gives the rounded pack-terminal floor of 912.733498 W.
[EN-02 tolerance result](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-quarter-tolerance-findings.md) ·
[Fixed dispatch comparison](solar-hakadi-bidirectional-findings.md)

| Per-cell charge cap | Power-only lower count | Exact minimum at 100 µA | Necessary count with exact current equality | Minimum tolerance for the lower count (µA) |
|---:|---:|---:|---:|---:|
| 4.0227 V | 81 | 82 | At least 121 | 2,466.480–2,467.363 |
| 4.0650 V | 80 | 81 | At least 121 | 3,086.420–3,087.368 |
| 4.0704 V | 80 | 81 | At least 121 | 421.726–422.693 |
| 4.1000 V | 80 | 80 | At least 121 | ≤20.461 |

The minima close for the archive recharge screen at all
15 registered 2C discharge cutoffs per cap. They combine
the power-only lower limits, the new low-count exclusions
and the inherited attaining window pairs. The threshold
brackets are rounded outward. The exact-equality comparison
uses the same fixed power requirement.
Calibrated current uncertainty and recharge availability
along the stock trajectory remain open.
[Exact-equality sizing](solar-hakadi-quarter-frontier-sizing.md) ·
[Bound inputs and counts](solar-hakadi-quarter-tolerance-sizing.json)
