# Thermal offer shifts raise the import capacity needed for full service

Across all **225 paired comparisons**, the thermal treatment requires
a larger constant import cap than the matched baseline. The study
crosses three admitted heating scenarios with 75 overlapping two-day
windows from 83 complete TalTech solar dates. With the 2 kWh battery
and a 1 kWh final stock floor, the minimum-cap increase ranges from
**0.089 to 0.612 kW** across the comparisons.
[Thermal offers](../../../../../demand-flexibility/successors/thermal-offer-exchange-v1/README.md) ·
[Recorded solar](https://data.taltech.ee/records/6hayh-x0h25) ·
[Exact caps](../../../../successors/thermal-pv-grid-cap-v1/results/study.json)

| Heating scenario | Increase with 2 kWh storage, minimum to maximum (kW) | Median with storage (kW) | Median without storage (kW) |
| --- | ---: | ---: | ---: |
| Cold | 0.348–0.612 | 0.488 | 1.830 |
| Mild | 0.172–0.401 | 0.300 | 1.545 |
| Warm | 0.089–0.302 | 0.214 | 1.389 |

Every minimum with storage is set by finite battery energy within
the first morning. The treatment's binding intervals start between
05:15 and 06:00 and end between 07:00 and 07:15 on day one, before
the modeled event at 18:00–20:00. The largest required cap with
storage is **3.841 kW**, in the cold treatment with August 30–31
solar profiles. The independent audit checks each cap by propagating
the reserve requirement backward. It also verifies the binding stock
constraint that excludes every smaller cap.
[Independent audit](../../../../successors/thermal-pv-grid-cap-v1/results/audit.json) ·
[Verification](thermal-pv-grid-cap-verification.json)

The quarter averages keep the solar archive's complete-date roster.
The final unobserved quarter of each date contributes zero guaranteed
PV. The thermal demand and wind paths come from the earlier authored
site comparison and are aligned by relative quarter index. The
windows overlap, and heating conditions are independent scenario
inputs whose clocks are separate from the solar records. Field
supply, true demand and sub-quarter grid transients remain open.
[Site precursor](../../../../successors/thermal-dispatch-exchange-v1/README.md) ·
[Solar exchange](../../../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md)
