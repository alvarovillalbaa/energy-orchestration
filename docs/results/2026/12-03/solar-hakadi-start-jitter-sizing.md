# TalTech recharge screen with independent start-time uncertainty

At 4.0400 V per cell, the 82-string case accommodates
±28.2 ms of start uncertainty on each independent 10 s
trace. The 81-string case accommodates ±10.5 ms. The grid
step is 0.1 ms. The four fixed-quarter current differences
stay within 100 µA under ±10 µA current bias, and the voltage
cap includes ±50 µV voltage bias.
[EN-02 exact radius search](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-start-jitter-findings.md)

| Parallel two-cell strings | Cap per cell (V) | Largest qualifying radius per trace (ms) | First excluded radius (ms) | Largest difference between start errors in the witness (ms) |
|---:|---:|---:|---:|---:|
| 80 | 4.0760 | 23.0 | 23.1 | 46.0 |
| 81 | 4.0400 | 10.5 | 10.6 | 21.0 |
| 82 | 4.0400 | 28.2 | 28.3 | 56.4 |

The terminal-power requirement remains 912.733498 W plus
1 W of reserve, rounded. The power guarantee also covers
every allowed pair of shifts. This result applies to interpolation
within independent archive traces for the fixed dispatch
case. Calibrated time alignment and simultaneous recharge
along the stock trajectory remain open.
[Bound inputs, units and radius decisions](solar-hakadi-start-jitter-sizing.json) ·
[Earlier duration screen](solar-hakadi-rolling-span-sizing.md)
