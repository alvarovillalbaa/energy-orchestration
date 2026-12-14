# Refined timing limit for the fixed TalTech recharge comparison

The fixed 83-string recharge admits **±15.7471 ms** of independent start
error per trace and excludes **±15.7472 ms** throughout the following range.

| Parameter | Certified range |
| --- | ---: |
| Cell voltage cap | 4.06035–4.0760 V |
| Opening-charge allowance | 149–150 mAh |
| Pack terminal power target | 912.7335–913.7335 W, rounded |

One pair of recharge windows qualifies for the full power reserve and
149 mAh at the lower cap. Its fixed opening correction covers all timing
pairs within the attaining radius. The exclusion at 150 mAh, the base
power target and the upper cap covers the rest of the range. On the
0.001 mAh grid at 4.0760 V, the first-attained allowance goes from 148.753
to 152.381 mAh across the two radii.

The consumer verified the producer JSON and retained the fixed 54.302 Wh
AC-deliverable stock requirement. This comparison uses two interpolated
archive traces. Instrument timing accuracy and simultaneous pack recharge
on the dispatch trajectory remain unmeasured.

[Storage archive bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-jitter-transition-findings.md) ·
[Consumer method](../../../../successors/solar-hakadi-jitter-transition-v1/README.md) ·
[Results](../../../../successors/solar-hakadi-jitter-transition-v1/results/study.json) ·
[Verification](solar-hakadi-jitter-transition-verification.json)
