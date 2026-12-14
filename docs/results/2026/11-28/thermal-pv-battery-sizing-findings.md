# Battery sizing at the thermal baseline’s grid cap

All **225** thermal treatments can retain their matched baseline grid
cap and restore their opening battery stock by the end of the two-day
window. Every case needs a battery larger than the original 2 kWh.
In **193** cases, capacity alone cannot compensate for a shortfall at
07:00–07:15 on day one. Those cases also require a higher opening stock.
In the remaining **32** cases a larger battery suffices with the original
1 kWh at opening.
[Previous grid-cap study](thermal-pv-grid-cap-findings.md) ·
[TalTech PV archive](https://data.taltech.ee/records/6hayh-x0h25)

For the matched caps, the minimum nameplate across the 225 windows
ranges from **2.170 to 3.369 kWh**. Opening stock reaches **1.148 kWh**
in the cold scenario. The calculation uses the smallest eligible
opening and does not spend that extra stock over the full window.

For a design shared across dates, fix each scenario’s cap to the
largest of its 75 baseline caps. The following approximate values
give the least opening stock and capacity shared by that scenario's
75 treatment windows. Exact fractions are retained in the results.

| Heating scenario | Fixed cap (kW) | Common opening (kWh) | Common capacity (kWh) | Windows requiring higher opening |
| --- | ---: | ---: | ---: | ---: |
| Cold | 3.239558 | 1.015776 | 2.935755 | 7 of 75 |
| Mild | 2.237415 | 1.000000 | 2.585755 | 0 of 75 |
| Warm | 1.719762 | 1.000000 | 2.795763 | 0 of 75 |

At each cap, the greatest within-window drawdown determines the minimum
capacity in all 450 comparisons. Restoring the opening stock also imposes
a distinct terminal constraint, which is preserved in the feasible region
for openings above the minimum.
[Exact per-window regions](../../../../successors/thermal-pv-battery-sizing-v1/results/study.json)

The independent audit checks 225 inherited baseline caps, 450 treatment
regions and all 225 paths for the three common designs by propagating
minimum stock backward. The study reproduces byte for byte in a Gitless
stage using the same pinned EN-01 and EN-05 artifacts.
[Method](../../../../successors/thermal-pv-battery-sizing-v1/README.md) ·
[Verification](thermal-pv-battery-sizing-verification.json)

These are continuous-energy sizing bounds for quarter averages with a
fixed 3 kW charge and discharge limit and separate 90% efficiencies.
The thermal and wind paths are authored scenarios. The required opening
inventory must be available before the window. The study leaves its
acquisition, sub-quarter operation and field reliability unresolved.
