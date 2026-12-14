# Equal-energy PV schedule ranking survives 81–96% storage efficiency

Across the same 57 complete days, the preceding-five-minute mean
delivered more aggregate AC energy than the equal-energy,
loss-balanced shape for **every round-trip efficiency from
81% to 96%**. The continuous certificates bound its advantage
below by **25.84 Wh at 4,620 W** and **202.58 Wh at 2,100 W**.
Both comparisons hold 346.5 Wh of deliverable capacity fixed and
start each chain empty.
[Frozen analysis](../../../../successors/pv-efficiency-frontier-v1/README.md) ·
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

| Round-trip factor | Mean schedule advantage at 2,100 W (Wh) | Mean schedule advantage at 4,620 W (Wh) | Days favoring loss-balanced shape at 4,620 W, out of 57 |
|---:|---:|---:|---:|
| 81% | 288.77 | 84.35 | 24 |
| 85% | 280.74 | 66.22 | 24 |
| 90% | 271.64 | 43.60 | 24 |
| 95% | 379.21 | 94.85 | 26 |
| 96% | 359.05 | 202.11 | 26 |

Four efficiency segments per power limit cover the whole interval.
At 2,100 W, the certified overall advantage lies in
**[202.58, 471.55] Wh**. At 4,620 W it lies in
**[25.84, 202.12] Wh**. These are outward enclosures. The sampled
advantage varies with efficiency, and the continuous certificate
uses chords and supporting slopes to enclose the intervening values.
All 1,140 day, power, efficiency and schedule results agree with
separately accumulated stock witnesses. The 81% results match
the original per-day values exactly.
[Certified cover and endpoint results](../../../../successors/pv-efficiency-frontier-v1/results/study.json)

The study keeps the same retrospective daily energy match and
the same loss-balanced schedule as the original 81% comparison.
It varies the conversion factor in dispatch while holding usable
capacity fixed. EN-02's LG M50 cell-terminal recovery values inform
the numeric span. Actual AC round-trip efficiency also depends on
pack overhead and converter behavior. The archive represents one
inverter, ideal local access to each ten-second generation mean,
and modeled storage.
[EN-02 terminal measurements](../../../../../storage-density/docs/results/2026/11-25/m50-energy-recovery-findings.md) ·
[Verification](pv-efficiency-frontier-verification.json)
