# TalTech sizing with modeled Hakadi charge power margin

At 100 µA per quarter, the best archive power margin for 80
strings at the first qualifying voltage cap is about **26 mW**
at the pack terminals. An extra 1 mV per cell improves the
maximum by less than 1 mW within the certified bounds.
The same bound on improvement holds for 81 and 82 strings.
[EN-02 exact power bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-power-headroom-findings.md)

| Parallel strings | Caps evaluated (V per cell) | Headroom at either cap (W), bounds rounded outward |
|---:|---:|---:|
| 80 | 4.0706 and 4.0716 | 0.025154–0.025884 |
| 81 | 4.0374 and 4.0384 | 1.982253–1.983030 |
| 82 | 3.9812 and 3.9822 | 0.111068–0.112043 |

Increasing the pack-terminal requirement by 1 W gives
these cap bands on the 0.1 mV grid within the earlier
4.1000 V ceiling. The lower endpoint of every band has
an attaining witness. Smaller counts require more power
per string. The 79-string power exclusion still applies.

| Per-cell charge cap on the grid | Minimum parallel strings with the 1 W margin |
|---:|---:|
| 3.9963 V or below | At least 83 |
| 3.9964–4.0373 V | 82 |
| 4.0374–4.0752 V | 81 |
| 4.0753–4.1000 V | 80 |

The fixed dispatch still uses a terminal charge requirement
of 912.733498 W, rounded, for the 54.302 Wh path. The
additional-voltage comparison varies the allowed maximum
while keeping the current tolerance and the dispatch fixed.
The reserve sensitivity adds 1 W at the terminals with the
same underlying dispatch. The model uses separate recorded
windows for the two cells. Calibrated voltage control and
recharge availability along the stock trajectory remain open.
[Original cap bands](solar-hakadi-voltage-tolerance-sizing.md) ·
[Bound inputs and sensitivity results](solar-hakadi-power-headroom-sizing.json)
