# TalTech sizing with bounded Hakadi measurement biases

For the fixed TalTech dispatch and modeled 1 W of terminal
reserve, a ±25 µA current bias gives these count bands on
the 0.1 mV cap grid. Each case includes a ±50 µV voltage
bias per cell and holds the four quarter-current
differences within 100 µA.
[EN-02 exact bias comparison](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-bias-reserve-findings.md)

| Minimum parallel two-cell strings | Per-cell cap with shared current bias (V) | Per-cell cap with independent current biases (V) |
|---:|---:|---:|
| 82 | 3.9965–4.0373 | 3.9965–4.0467 |
| 81 | 4.0374–4.0753 | 4.0468–4.0759 |
| 80 | 4.0754–4.1000 | 4.0760–4.1000 |

At 4.0400 V, the shared model requires 81 strings and the
independent model requires 82. The bands are for the archive
recharge screen at the fixed 912.733498 W terminal floor
plus 1 W. Each lower endpoint has a pair of windows that
meets all worst-case requirements. Below 3.9965 V, both
cases require at least 83 strings.

If the independent current bias radius is raised to
50 µA, the archive excludes up to 120 strings within
4.1000 V per cell. That case requires exact quarter-current
agreement before applying the biases. These cases quantify
assumption sensitivity. Current and voltage calibration,
pack response and recharge along the dispatch stock
trajectory remain open.
[Bound inputs and cap bands](solar-hakadi-bias-reserve-sizing.json)
