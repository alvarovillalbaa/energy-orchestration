# TalTech sizing through 120 four-quarter-matched Hakadi strings

At 2C discharge, the fixed TalTech path requires **at least
121 parallel two-cell strings** at each registered charge cap
when the cells must have exactly equal current means in every
2.5-second quarter. At 4.1000 V per cell and 120 strings, the
EN-02 archive search excludes every pair that could meet the
required 7.606112481 W per string. A tighter cap removes
eligible windows and a smaller count raises the power floor.
[EN-02 exact frontier](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-quarter-frontier-findings.md)

| Per-cell charge cap | Previous necessary strings | Highest excluded count | New necessary strings |
|---:|---:|---:|---:|
| 4.0227 V | 85 | 120 | At least 121 |
| 4.0650 V | 84 | 120 | At least 121 |
| 4.0704 V | 84 | 120 | At least 121 |
| 4.1000 V | 83 | 120 | At least 121 |

The 54.302 Wh TalTech dispatch and its 1,014.148331 W AC charge
rating carry forward. The same 90% charge efficiency yields
a rounded 912.733498 W pack-terminal requirement. The recharge
exclusion applies to all 15 registered discharge cutoffs at
each cap. Sufficiency above 120 and charge availability along
the stock trajectory remain open.
[Fixed dispatch comparison](solar-hakadi-bidirectional-findings.md) ·
[Bound inputs and counts](solar-hakadi-quarter-frontier-sizing.json)
