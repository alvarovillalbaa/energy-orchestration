# A cutoff-dependent change in the solar buffer sizing constraint

The ideal TalTech buffer needs **6.309–6.726 minutes** of usable
stock per watt of converter rating, expressed as an equivalent
duration. In the **3.480–3.665 V** nominal cutoff interval,
scaling to the rating also covers stock in both Hakadi 1C
traces. Both 2C traces require a larger scale to cover stock.
The comparison includes the ±25 mV cutoff sensitivity and the
uncertainty in the ideal solar stock requirement.
[Exact results](../../../../successors/solar-sodium-duration-v1/results/study.json)

The TalTech case uses 100 observed ten-second generation runs,
a 2,100 W export cap and a symmetric 420 W/min ramp limit. At
the exact 1,015 W minimum converter rating, the ideal lossless
buffer needs 106.7416–113.7818 Wh of usable stock, with the bounds
rounded outward. The Hakadi inputs come from two standalone
cells at 1C and 2C. Work is integrated through first voltage
contact. The power floor multiplies the effective cutoff by the
minimum measured current through contact.
[Solar producer](../../../../../solar-capture/docs/results/2026/11-28/pv-slew-converter-findings.md) ·
[Cell exchange](../../../../../storage-density/successors/hakadi-terminal-window-exchange-v1/README.md)

| Cell | Discharge rate | Work per watt at 3.0 V, min | Power scale covers stock through, V | Energy sets the larger scale from, V |
|---|---:|---:|---:|---:|
| 1 | 1C | 35.195–37.320 | 3.705 | 3.770 |
| 2 | 1C | 32.834–34.925 | 3.665 | 3.735 |
| 1 | 2C | 15.714–16.764 | 3.410 | 3.480 |
| 2 | 2C | 15.032–16.054 | 3.390 | 3.465 |

Intervals in the table are rounded outward. The voltage bounds
use a 5 mV grid. Monotonicity carries each certificate to the
nearer end of the admitted 2.05–3.80 V range. The gap between
certified regions includes the PV stock bracket, cutoff sensitivity
and grid resolution. At 3.0 V the shortest bracketing duration
is still over twice the upper PV requirement.
[Protocol and derivation](../../../../successors/solar-sodium-duration-v1/README.md)

The comparison assumes linear scaling of each recorded discharge
resource and the ideal EN-01 storage model. Recharge, multipulse
and thermal behavior, hardware losses and realized ramp control
require separate evidence.

The EN-02 producer published 1,404 exact windows with an FND-01
manifest. Independent readback reconstructed them from 106,363
archived samples. The EN-03 consumer replayed in a Gitless
stage with only twelve files. Its audit independently checked
all window classifications by cross multiplication. Altering
either producer payload caused admission to fail.
[Producer verification](../../../../../storage-density/docs/results/2026/12-02/hakadi-terminal-window-exchange-verification.json) ·
[Consumer verification](solar-sodium-duration-verification.json)

## Reproduce the consumer

From the EN-03 study directory with both sibling checkouts available:

```sh
freeze=42ebc0891b8bf2b5da224301f102e366c33b2fbdd1f931a5902ab1851fd122c8
study=a4b0b2e47dc10de0410a701d220ab273726bcfc5967c3a5c88fcc90d939d0043
python3.11 -B run_duration.py replay --freeze-sha256 "$freeze" --study-sha256 "$study"
python3.12 -B run_duration.py audit --freeze-sha256 "$freeze" --study-sha256 "$study"
```
