# TalTech recharge screen with instantaneous current comparison

Each of the three configurations previously admitted by
the quarter-current screen has a minimum instantaneous
gap above **9 mA** when the archived Hakadi windows are
aligned by elapsed time. The 1 W terminal reserve, caps
and 100 µA quarter-current limit remain part of the
feasibility test.
[EN-02 exact waveform result](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-instantaneous-gap-findings.md)

| Parallel strings | Cap per cell (V) | Minimum instantaneous gap (mA), bounds rounded outward |
|---:|---:|---:|
| 80 | 4.0760 | 9.156–9.167 |
| 81 | 4.0400 | 9.799–9.809 |
| 82 | 4.0400 | 9.483–9.491 |

With ±10 µA of independent current bias and ±50 µV of
voltage bias per cell, applying the 100 µA tolerance at
every instant excludes all three selected counts at their
listed caps. The bound is specific to these configurations.

The power floor remains the fixed TalTech terminal demand
of 912.733498 W plus the 1 W reserve, rounded. The window
comparison uses the observed, independent cell records.
Availability during synchronized recharge along the stock
trajectory remains open.
[Prior bias sizing](solar-hakadi-bias-limit-sizing.md) ·
[Bound inputs and cases](solar-hakadi-instantaneous-gap-sizing.json)
