# TalTech charge sizing with exact current matching by quarter

At 2C discharge, the Hakadi archive requires at least **85,
84, 84 and 83** parallel two-cell strings across the four
registered charge caps. EN-02 excludes both counts immediately
above each exact half-window minimum when the cells must
match current over every 2.5-second quarter. At each cap,
fewer strings would require more terminal power per string
and are also excluded.
[EN-02 exact-match certificate](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-quarter-exact-findings.md)

| Per-cell charge cap | Prior lower bound | Highest excluded count | New lower bound |
|---:|---:|---:|---:|
| 4.0227 V | 83 | 84 | 85 |
| 4.0650 V | 82 | 83 | 84 |
| 4.0704 V | 82 | 83 | 84 |
| 4.1000 V | 81 | 82 | 83 |

The fixed 54.302 Wh TalTech dispatch witness still needs
1,014.148331 W AC of charge, equivalent to 912.733498 W at
the pack terminals with 90% charge efficiency. The lower
bounds apply to all 15 discharge cutoffs at each cap because
the recharge test uses that same terminal power requirement
for every cutoff. The first sufficient count and synchronized
recharge along the modeled stock trajectory remain open.
[Fixed dispatch comparison](solar-hakadi-bidirectional-findings.md) ·
[Bound inputs and exact counts](solar-hakadi-quarter-exact-sizing.json)
