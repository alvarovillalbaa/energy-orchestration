# Cutoff grids against the TalTech dispatch capacity bracket

At **2C**, a **10 mV cutoff grid** with **±5 mV of extra common
error** requires **56 parallel Hakadi strings** under the modeled
TalTech dispatch constraints. The strongest 55-string setting
provides at most **50.079554 Wh** after rounding up. The necessary
dispatch capacity is **50.379937 Wh** after rounding down. The
56-string setting passes the existing **54.744 Wh** witness.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Dispatch capacity evidence](../../../../../solar-capture/docs/results/2026/12-02/pv-slew-hakadi-threshold-findings.md)

| Rate and smaller count | Extra common error | Grid spacing | Best robust AC stock, rounded (Wh) | Proven minimum or bracket |
|---|---:|---:|---:|---:|
| 1C, 105 | ±5 mV | 1 mV | 54.972703 | 105 |
| 1C, 105 | ±5 mV | 5 or 10 mV | 53.011507 | 105–106 |
| 2C, 55 | ±0.5 mV | 1 mV | 54.938788 | 55 |
| 2C, 55 | ±0.5 mV | 5 or 10 mV | 54.584884 | 55–56 |
| 2C, 55 | ±5 mV | 5 mV | 51.492109 | 55–56 |
| 2C, 55 | ±5 mV | 10 mV | 50.079554 | 56 |

At ±0.5 mV on either coarser 2C grid, a revised dispatch
that meets the same service requirements would need to use
at least about **0.159116 Wh less** than the current witness
to establish 55 strings. The 1C comparison at ±5 mV on the
coarser grids requires a reduction of about **1.732494 Wh**.
Out of the 30 tested rate, grid and error settings, **17 have a
proven minimum** and 13 need a tighter dispatch capacity bound.
[Exact resource and count intervals](../../../../successors/solar-hakadi-grid-stock-v1/results/study.json)

Each setting uses the smallest grid cutoff that meets the 1,015 W
AC requirement at the longest timer and lowest offset. That
setting gives the greatest usable work at the other extreme,
the shortest timer and highest offset. The independent EN-02
audit rebuilt 60 cases from 106,363 measured trace samples. The
EN-03 join reproduced its 60 source cases byte for byte with
28 pinned files across the three repositories. The solar and
storage inputs in the join are versioned JSON artifacts.
[Cell measurements](https://github.com/MaxMax-embedded/hakadi_soidum_ion_18650) ·
[EN-02 verification](../../../../../storage-density/docs/results/2026/12-03/hakadi-grid-stock-verification.json) ·
[EN-03 verification](solar-hakadi-grid-stock-verification.json)

The limits concern the reconstructed discharges and the archived
service requirements. The model uses additive work and power and
a fixed conversion efficiency. Actual charging, hardware sharing
and causal dispatch remain open.

## Reproduce the join

```sh
python3.12 -B tools/verify_solar_hakadi_grid_stock_export.py \
  --freeze-sha256 23aa7ca0876825dfd10f36e81faacf3caafa6de1516262040cea915bc419fdba \
  --study-sha256 2003f035d16e2b69d24787c14e7816aef9db60708a44873778958e4ba2292c37 \
  --export-python python3.11
```

Run the producer verification from the storage-density checkout.

```sh
python3.12 -B tools/verify_hakadi_grid_stock_export.py \
  --freeze-sha256 798eaf427402dd985f9a2a0a3efb335f296ce9d5f886cda0d10f506717fb966a \
  --study-sha256 611ff7cd84fa8762dbd5a81c74d161b0e36ea877f35492423379bd534770c785 \
  --replay-python python3.11 --audit-python python3.12
```
