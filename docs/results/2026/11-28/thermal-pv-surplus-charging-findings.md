# Site sizing when the battery can charge only from local surplus

With a 2 kWh battery, a 3 kW converter and a 1 kWh opening and
closing floor, charging only from unused PV and wind raises the
minimum grid import cap by **0.753–1.899 kW in all 675 modeled
paths**. The largest increment is in the cold August 2–3 case,
where the cap moves from 3.804 to 5.703 kW for all three thermal
paths. A tight full-window balance leaves exactly 1 kWh at
the end. Across the study, 64 of the 675 lower certificates
bind at the terminal floor. [TalTech AC PV measurements](https://data.taltech.ee/records/6hayh-x0h25)

Each thermal path covers the same 225 cases. Counts compare each
replacement with the original path under surplus-only charging.

| Thermal path | Cases with a lower import cap | Cases with a higher cap | Negative terminal balances at matched baseline cap | Negative terminal balances at fixed scenario cap |
|---|---:|---:|---:|---:|
| Original | — | — | 90 | 84 |
| Minimize absolute recovery peak | 27 | 5 | 62 | 56 |
| Minimize same-hour excess | 29 | 4 | 64 | 60 |

The largest drop from reshaping recovery is **419.460 W** in the
cold August 1–2 case. At the original surplus-only cap, the
same-hour recovery schedule raises the available charge in battery
units from 0.048 to 0.483 kWh, with the same mandatory discharge.
The largest increase is **60.631 W** for the mild case on the
same dates. Minimizing the absolute peak there cuts available
charge from 0.398 to 0.330 kWh at the earlier cap. The additional
import is needed to reduce battery discharge enough to restore
opening stock.

At the baseline-derived caps, **416 of 1,350** path and cap
combinations have negative terminal energy balance. Even without
upper stock clipping, the battery ends with less energy than it
started with. The converter limit is sufficient in all these
comparisons. Every scenario and recovery arm has at least one
such failure at the fixed scenario cap, so no common battery
size can restore opening stock across all dates at those caps.
The largest finite battery in the remaining cases is 5.471 kWh.

The independent audit works backward from the terminal floor
over the ordered ten-second samples. Each exact import cap has a
tight necessary stock interval that excludes every smaller cap.
The study uses measured historical solar inputs and modeled wind
and site loads. The inherited final quarter of each day uses zero
solar. Date pairs overlap, and the source of the opening 1 kWh
falls outside the modeled window. Field performance,
converter behavior and a site's physical charging constraints
remain open. [Study method](../../../../successors/thermal-pv-surplus-charging-v1/README.md) ·
[Exact results](../../../../successors/thermal-pv-surplus-charging-v1/results/study.json) ·
[Verification](thermal-pv-surplus-charging-verification.json)
