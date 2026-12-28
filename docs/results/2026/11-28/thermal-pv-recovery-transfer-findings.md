# Thermal recovery and site electrical sizing

Both verified EN-05 recovery schedules leave the exact site import
limit equal to the archived treatment in all 225 cases. The limits
hold with the original 2 kWh battery, 3 kW converter and 1 kWh
opening and closing floor. Every tight stock interval ends between
hour 7 and hour 7:15:10 of day one. The first changed thermal
command is at hour 20, so both schedules inherit the same lower
bound. Each also serves the full 48-hour trace at that bound.

| Heating scenario | Highest minimum import across 75 date pairs | Capacity reductions at matched baseline cap, per schedule | Largest reduction, absolute peak | Largest reduction, same-hour headroom | Common battery at the fixed scenario cap |
|---|---:|---:|---:|---:|---:|
| Cold | 3.841 kW | 1 | 9.277 Wh | 9.277 Wh | 2.936 kWh |
| Mild | 2.588 kW | 2 | 82.077 Wh | 82.077 Wh | 2.586 kWh |
| Warm | 1.944 kW | 6 | 846.864 Wh | 602.619 Wh | 2.796 kWh |

The two baseline cap policies answer different sizing questions.
The matched baseline cap comes from the corresponding date pair
without the thermal event. The fixed scenario cap is a single
baseline-derived limit for all 75 pairs in that heating scenario.
For both recovery schedules, the matched-cap battery gets smaller
in 9 of 225 cases. The fixed scenario cap allows a smaller battery
in one warm case, by 381.465 Wh. The common battery and opening
stock for all dates retain exactly their archived sizes in all
three scenarios. Across both cap policies, every individual
battery case retains its feasibility and minimum opening stock.

The largest saving occurs in the warm case for August 27–28 at
the matched cap of 1.654385 kW. The minimum capacity moves from
3.371121 kWh to 2.524258 kWh with the absolute-peak schedule and
to 2.768502 kWh with the same-hour-headroom schedule. The original
worst drawdown starts at hour 28 and ends around hour 37.02.
Minimizing the absolute recovery peak moves the binding drawdown
back to hours 5.25–7.25 on day one. Minimizing same-hour headroom
leaves a later binding interval from hour 28 to about hour 40.54.

At fixed import, the battery sizing uses the maximum admissible
energy increment in each ten-second bin, including the 3 kW power
ceiling and 90% charge and discharge efficiency. The minimum opening
stock is the larger of 1 kWh and the largest cumulative prefix
deficit. Minimum capacity is the larger of worst drawdown and
opening stock plus the largest terminal suffix deficit. The reverse
reserve check recomputes these bounds and verifies each grid
certificate on the full ordered solar sequence.

The six recovery traces and modeled heating service come from the
independently certified 24-hour solutions. The event and its
original electrical load through hour 19 are preserved. From hour
44 the site follows the baseline thermal commands. The analysis
pairs modeled wind and load with published residential PV from
June–August 2023. Validation against contemporaneous building
heat and installed battery measurements remains open. [EN-05 recovery findings](../../../../../demand-flexibility/docs/results/2026/11-28/thermal-recovery-deadline-findings.md) · [TalTech dataset](https://data.taltech.ee/records/6hayh-x0h25)

[Study method](../../../../successors/thermal-pv-recovery-transfer-v1/README.md) ·
[Exact paired results](../../../../successors/thermal-pv-recovery-transfer-v1/results/study.json) ·
[Verification](thermal-pv-recovery-transfer-verification.json)
