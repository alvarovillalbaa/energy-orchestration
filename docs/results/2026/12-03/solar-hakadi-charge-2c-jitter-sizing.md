# TalTech sizing with independent starts after 2C discharge

The fixed TalTech comparison requires **83 parallel two-cell
strings** for every start-error radius from zero through
**25.8 ms per trace** and every cap from **4.03545 to
4.0760 V per cell**. The charge screen uses two archived
recharges after 2C and the 100 µA fixed-quarter limit,
independent sensor biases and 1 W terminal reserve. For
82 strings or fewer, the fixed-start exclusion already
holds at the higher cap.
[EN-02 timing certificates](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-jitter-findings.md) ·
[Fixed-start sizing](solar-hakadi-charge-2c-count-sizing.md)

At 4.0400 V per cell, **84 strings also reach 25.8 ms and
are excluded at 25.9 ms**. On the common attaining pair the
83- and 84-string reserves are 2.638 W and 13.667 W,
respectively, rounded down. The 15 discharge cutoff
settings remain covered for 83 strings by the previous 2C
profile projection. Even sharing extends those discharge
lower bounds to 84 strings.

The two errors can differ by up to 51.6 ms when each
lies within the attained radius around its own nominal
start. The exact radius grid describes the interpolated
archive. A connected pack's synchronized timing and charge
availability along its stock trajectory remain unverified.
[Bound producer and dispatch inputs](solar-hakadi-charge-2c-jitter-sizing.json)
