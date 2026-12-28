# Carried inventory and robust PV commitments across midnight

With block means and extrema at **2.1 kW**, the full inherited
delivery targets are feasible across the observed chronological
links. Guaranteeing delivery across any order of the 56 fixed
day profiles requires a reduction of **16 basis points** from
each day's target. At **4.62 kW**, the corresponding reductions
are **21** and **39 basis points**.
[TalTech PV data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Previous day-level tolerance study](pv-causal-tolerance-findings.md)

| Converter | Summary | Minimum chronological reduction | Chronological scheduled energy reduction | Minimum any-order reduction | Any-order scheduled energy reduction |
|---:|:---|---:|---:|---:|---:|
| 2.1 kW | Means | 13 bp | 1.470 kWh | 115 bp | 13.002 kWh |
| 2.1 kW | Means and extrema | 0 bp | 0 kWh | 16 bp | 1.809 kWh |
| 4.62 kW | Means | 74 bp | 8.366 kWh | 119 bp | 13.454 kWh |
| 4.62 kW | Means and extrema | 21 bp | 2.374 kWh | 39 bp | 4.409 kWh |

Each reduction is subtracted from the original daily fraction of
the preceding-window delivery schedule. A basis point is 0.01
percentage points of that fraction. Each summary and converter
combination starts from its own inherited targets.

At 2.1 kW with extrema and no reduction, all **52 observed
midnight links** can carry stock. The four consecutive runs need
initial stocks of 0, 0, 3.922 and 0 Wh, in chronological order.
With means alone at the same converter limit, August 21 cannot
pass enough stock to its chronological successor at the original
target. A reduction of 12 basis points still leaves a worst-case
shortfall of about 0.047 Wh at that boundary. The exact minimum
uniform reduction is 13 basis points.

The any-order result is a different service obligation. Its roster
uses the same per-date block summaries and their fixed first-window
requests. At 2.1 kW with extrema and a 15-basis-point reduction, a worst
July 13 profile can hand off less inventory than August 1 needs.
At 16 basis points, an opening of 7.324 Wh or more lies in an invariant
stock interval. The archive's observed chronological guarantee uses
known ordering when sizing the run-start stock. Both policies
dispatch on current stock and the just-revealed power.

The independent audit checks the service optima and the stock passed
at each simulated midnight. The four runs begin at chosen initial
stocks, and six excluded dates break the observed calendar.
Predicting the block summaries, admitting unseen days, and measuring
actual battery behavior across midnight remain open.

[Protocol](../../../../successors/pv-causal-carry-v1/protocol.json) ·
[Exact results](../../../../successors/pv-causal-carry-v1/results/study.json) ·
[Verification](pv-causal-carry-verification.json)
