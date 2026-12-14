# Hakadi discharge windows against a lossy TalTech storage requirement

For the 100 frozen TalTech export paths at 90% efficiency in
each direction, the cell-terminal resource needs **125.603 Wh**
of usable work and **1,127.778 W** of discharge power. The
stock-to-power ratio is approximately **6.6823 minutes** at all
three registered AC charge ratings.
[Verified EN-01 stock and charger sizing](../../../../../solar-capture/docs/results/2026/12-02/pv-slew-lossy-stock-findings.md)

At nominal cell cutoffs from **3.465 to 3.670 V**, the scale set
by discharge power also meets work for both Hakadi 1C traces.
Both 2C traces need a larger scale to meet work. The result
holds across the registered ±25 mV sensitivity and includes
the adjacent-contact work brackets. The prior ideal buffer
certified the same distinction from 3.480 to 3.665 V using its
capacity enclosure.
[Ideal comparator](solar-sodium-duration-findings.md) ·
[Measured discharge exchange](../../../../../storage-density/successors/hakadi-terminal-window-exchange-v1/README.md)

| Cell | Discharge rate | Power scale covers work through (V) | Energy dominates from (V) |
|---|---:|---:|---:|
| 1 | 1C | 3.705 | 3.760 |
| 2 | 1C | 3.670 | 3.725 |
| 1 | 2C | 3.410 | 3.465 |
| 2 | 2C | 3.390 | 3.445 |

The three charger cases give identical classifications on the
5 mV grid. At 3.0 V, the continuous resource scales range from
253.17 to 259.39 across the 1C traces and from 126.19 to 128.71
across the 2C traces, rounded outward. These factors multiply
the observed terminal work and power of an individual trace.
Pack topology, charge acceptance, cycling and variable-current
performance need separate measurements.
[Exact rows and scale bounds](../../../../successors/solar-sodium-lossy-stock-v1/results/study.json)

The Gitless consumer stage used 23 files from the three owners.
It reproduced the study byte for byte and independently checked
4,212 window classifications by cross multiplication. Thirteen
base and two focused unit tests passed.
[Consumer protocol](../../../../successors/solar-sodium-lossy-stock-v1/README.md) ·
[Verification](solar-sodium-lossy-stock-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_solar_sodium_lossy_export.py \
  --freeze-sha256 5ca881ee9cbf5e084cd778e22ecfb813214262c4c8a4c3ea13388f3126b86886 \
  --study-sha256 7bfe06ebf301e8be8d1636f4485201b836ec3bae38ca5769d643b0610bbde2da \
  --replay-python python3.11 --audit-python python3.12
```
