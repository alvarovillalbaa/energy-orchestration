# The preparation phase can bind before the thermal window starts

Of the 225 treatments in the sizing study, **204** have a complete
preceding solar date. At the matched baseline cap, **172** of those
need more than 1 kWh at the start of service. Every one can obtain
its required stock starting at **23:45** on the preceding date,
with 1 kWh already available at that time. Each uses the same grid
limit and battery capacity as its two-day service design.
[Sizing study](thermal-pv-battery-sizing-findings.md) ·
[TalTech solar archive](https://data.taltech.ee/records/6hayh-x0h25)

Starting at 00:00 on the preceding date adds a full day of baseline
demand. At the matched cap, **97 of the 204** eligible treatments
cannot sustain that demand from 1 kWh at the earlier start, even
with unlimited nameplate capacity. In a diagnostic pass, every one
of those cases runs out of stock during the preparation morning,
with first negative unbounded stock between 06:30 and 08:00. The
diagnostic retains the same cap, converter limits and energy rates.

| Heating scenario | Full preparation day, matched cap | Full preparation day, fixed scenario cap | Latest common start, fixed scenario cap |
| --- | ---: | ---: | ---: |
| Cold | 36 of 68 | 68 of 68 | 23:45 preceding day |
| Mild | 35 of 68 | 68 of 68 | 00:00 at service opening |
| Warm | 36 of 68 | 68 of 68 | 00:00 at service opening |

The fixed scenario cap is the largest baseline cap in each heating
scenario. It uses the common battery and opening stock from the sizing
study. That makes every complete preceding-day case feasible from
00:00, including the 68 cold cases that need a higher service opening.
The mild and warm common designs already open at 1 kWh.

The comparison enumerates all 97 possible start boundaries per
eligible case. The audit checks **39,576** exact bounds and **408**
reachable openings with subsequent service. A larger battery improves
neither the latest start nor full-day feasibility in this cohort.
The 21 outcomes without a complete preceding date remain in the
record without an imputed solar path.
[Exact start ranges](../../../../successors/thermal-pv-preparation-v1/results/study.json) ·
[Method](../../../../successors/thermal-pv-preparation-v1/README.md) ·
[Verification](thermal-pv-preparation-verification.json)

A late start assumes the initial 1 kWh is available then. The late
scenario leaves earlier load outside its service interval. The
preparation day repeats authored baseline demand and wind, and only
battery stock carries into treatment. This provides an exact control
bound for the modeled quarter averages. Field charging availability
and simultaneous thermal continuity remain unresolved.
