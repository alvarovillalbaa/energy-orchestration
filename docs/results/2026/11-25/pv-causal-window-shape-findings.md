# The flat PV target delivers more at equal five-minute energy

The June calibration selects the flat request in all three storage
settings. In July and August, each of the six variable requests
delivers less total energy than flat. Each schedule commits the
same volume before each five-minute block, using only the preceding
block's ten-second PV observations. In total, each schedule requests
1,258.277 kWh across 17,842 blocks on 62 dates.
[TalTech generation measurements](https://doi.org/10.48726/6hayh-x0h25) ·
[Frozen study](../../../../successors/pv-causal-window-shape-v1.0.1/README.md)

| Target shape | Delivered difference vs flat, no stock | 2.10 kW converter | 4.62 kW converter |
| --- | ---: | ---: | ---: |
| Quarter ramp | −1.716 kWh | −0.465 kWh | −0.325 kWh |
| Half ramp | −4.154 kWh | −1.322 kWh | −0.786 kWh |
| Full ramp | −11.865 kWh | −4.430 kWh | −2.247 kWh |
| Quarter replay | −2.151 kWh | −0.758 kWh | −0.407 kWh |
| Half replay | −5.700 kWh | −2.398 kWh | −1.080 kWh |
| Full replay | −18.041 kWh | −9.192 kWh | −3.419 kWh |

The quarter ramp gives the closest delivery to flat in all three
settings. At 2.10 kW it gains 0.058 Wh on July 2 and loses on the
other 61 dates. At 4.62 kW it loses on all 62 dates. At that limit,
the quarter ramp uses 1.716 kWh less generation directly, draws
1.391 kWh more from the battery and adds 0.326 kWh of modeled
conversion loss. Across both schedules requested energy is equal
even on incomplete dates and every admitted midnight.

The flat target delivers 1,225.873 and 1,231.055 kWh at 2.10 and
4.62 kW. A separate retrospective calculation uses each window's
future generation to allocate the same energy budget under the
original ten-second limits. It attains the exact maximum gains of
**6.810 kWh** and **4.138 kWh** above flat. The coarser five-minute
upper bound overstates the gain by 0.758 kWh at 2.10 kW and agrees
exactly at 4.62 kW. Without battery stock the exact gain bound is
21.827 kWh. These gains quantify the headroom for choosing the
timing with perfect generation information.
[Exact calibration selection](../../../../successors/pv-causal-window-shape-v1.0.1/results/june-selection.json) ·
[Day and segment ledgers](../../../../successors/pv-causal-window-shape-v1.0.1/results/study.json) ·
[Ten-second attainment proof](../../../../successors/pv-window-timing-oracle-v1/README.md) ·
[Exact timing result](../../../../successors/pv-window-timing-oracle-v1/results/study.json)

The analysis holds the modeled battery at 346.5 Wh of deliverable
stock and 81% round-trip efficiency. Stock carries through the 60
admitted midnight links and starts empty after unobserved gaps.
The source is one residential inverter. Field validation would
require a measured battery and converter, known telemetry latency
and a service agreement allowing ten-second requests to vary
within each committed five-minute energy budget.

Version 1.0.0 stopped before June selection because the daily
aggregation iterated date-label characters. Version 1.0.1
corrects the aggregation and retains the same experiment design.
[First attempt](../../../../successors/pv-causal-window-shape-v1/results/failure.json) ·
[Verification](pv-causal-window-shape-verification.json)
