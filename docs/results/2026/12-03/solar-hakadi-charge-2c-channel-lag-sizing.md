# TalTech sizing with voltage-to-current lag after 2C

The **83-string** TalTech sizing certificate retains its
**±25.8 ms** of independent start error per trace under
an additional **±20 ms** voltage-to-current lag on each
archive trace. The admissible witness caps run from **4.03545
to 4.0760 V per cell**. The witness guarantees at least
2.6341 W of terminal reserve above the fixed TalTech
charge requirement, exceeding the required 1 W.
[EN-02 channel-lag certificate](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-channel-lag-findings.md)

| Additional lag radius (ms) | Certified per-cell cap interval (V) | Largest start-error radius per trace on the grid (ms) |
|---:|---:|---:|
| 20 | 4.03545–4.0760 | 25.8 |
| 250 | 4.03545–4.0760 | 25.8 |
| 500 | 4.03565–4.0760 | 25.8 |

The 82-string and 25.9 ms exclusions hold with zero lag and
therefore apply to the larger uncertainty sets. The
inherited 2C discharge bounds still cover all 15 cutoff
settings. The added lag applies to the voltage channel of
the archived charge windows. The sizing proof uses the fixed
dispatch and even sharing, with measurements of charge
availability along a connected pack's stock trajectory
still pending.
[Bound producer and dispatch inputs](solar-hakadi-charge-2c-channel-lag-sizing.json) ·
[Prior timing and discharge screen](solar-hakadi-charge-2c-jitter-sizing.md)
