# Opening allowance required by TalTech recharge timing

For the fixed 83-string recharge at **4.0760 V per cell**, the minimum
opening-charge allowance rises from **148.753 mAh** at **±15.7 ms** of
independent start error per trace to **152.381 mAh** at **±15.8 ms**.
Both minima are on the 0.001 mAh grid and apply from the base terminal
power through the 1 W reserve.

A **150 mAh allowance** therefore supports ±15.7 ms and excludes ±15.8 ms
throughout the power range. At 152.381 mAh the ±15.8 ms case qualifies with
reserve. A further increase to **152.531 mAh** qualifies **±25.8 ms** on the
same traces. At 4.0600 V per cell the minimum for ±1.1 ms is 147.637 mAh.

The comparison binds the fixed TalTech charging power, 83 two-cell strings,
and the 54.302 Wh AC-deliverable stock requirement. The consumer reconstructs
all 16 producer witnesses using only pinned JSON. Feasibility at the reserve
and exclusion at base power establish eight common grid minima across the
continuous terminal-power range. The fixed correction covers the independent
shifted starts for each witness.

These are bounds for separately acquired recharge traces with interpolated
current and voltage. Actual timing, charge alignment and installed series
recharge under the stock trajectory remain unmeasured.

[Storage archive bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-jitter-allowance-findings.md) ·
[Consumer method](../../../../successors/solar-hakadi-jitter-allowance-v1/README.md) ·
[Results](../../../../successors/solar-hakadi-jitter-allowance-v1/results/study.json) ·
[Verification](solar-hakadi-jitter-allowance-verification.json)
