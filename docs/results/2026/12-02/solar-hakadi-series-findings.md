# First-cell cutoff changes the TalTech buffer screen

The lossy TalTech buffer needs approximately **125.603 Wh** and
**1,127.778 W** at the terminal boundary for the frozen 100 export
paths. This successor uses two Hakadi traces in series per rate with
first-cell cutoff. It admits independent ±25 mV cutoff offsets and a
0–50 mAh initial charge advance of either trace.
[Buffer requirement](solar-sodium-lossy-stock-findings.md) ·
[Series work bounds](../../../../../storage-density/docs/results/2026/12-02/hakadi-series-window-findings.md)

At **3.445–3.610 V**, inclusive on the 5 mV grid, scaling to the
discharge-power floor covers the stock requirement throughout the band
for 1C. For 2C a larger scale is needed to cover stock even at its greatest
admitted work. The classification is the same at the minimum, midpoint and
inherited charger ratings. The earlier standalone screen found the same
distinction from 3.465 to 3.670 V under its separate cell cutoff sensitivity.
The series calculation adds first-cell stopping and initial charge advance
and uses a common reference power floor per cutoff.

| Series pair | Power scale covers work through (V) | Energy dominates from (V) |
|---|---:|---:|
| 1C | 3.610 | 3.725 |
| 2C | 3.345 | 3.445 |

From 3.615 to 3.720 V the 1C comparison depends on the admitted variation.
At 3.670 V, for the minimum charger, the 1C pair needs 105.85–152.36
equivalent strings and the 2C pair needs 144.34–486.23, rounded outward.
These are continuous ratios at the cell terminal, with an imposed
discharge power floor. Actual parallel current distribution, charge
acceptance, duty, protection and thermal behavior need separate evidence.

The artifact-only replay staged 11 hash-pinned files, with no producer
library or raw measurement dependency. The audit cross-multiplied all
2,016 classifications and checked both resource constraints at the
reference scales. Both verification paths rejected an altered study hash.
[Captured screen](../../../../successors/solar-hakadi-series-v1/results/study.json) ·
[Verification](solar-hakadi-series-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_solar_hakadi_series_export.py \
  --freeze-sha256 82e27104ee2d6175e486331ea259c23d2dd908ca31d0762ecd83fd9686bde968 \
  --study-sha256 dd195bec2a6dd787fbf00acb6329a2743cbd5179a12aa89cb2fe19cf626a8fa6 \
  --replay-python python3.11 --audit-python python3.12
```
