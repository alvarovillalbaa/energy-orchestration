# TalTech sizing with recharge after 2C discharge

With both recharge traces tied to a preceding 2C discharge,
the fixed TalTech comparison requires **83 parallel two-cell
strings** for any per-cell cap from **4.03655 to 4.0760 V**.
The charge certificate includes the four-quarter 100 µA
constraint, independent ±10 µA and ±50 µV sensor biases,
and 1 W of terminal reserve. For 82 strings the charge screen
is excluded even at 4.0760 V and with fixed starts.
[EN-02 count certificates](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-count-findings.md)

The prior even-sharing discharge proof extends to 83 strings.
Across the 15 tested cutoff-grid and common-error settings
its worst lower bounds are **1,504.543 W AC** of discharge
power and **108.472 Wh AC** of deliverable stock, rounded
down. The fixed TalTech witness requires **1,015 W AC** and
**54.302 Wh AC**, with stock rounded here. The exact stock
requirement is `814529999/15000000 Wh`. Charge sets the
minimum across all fifteen fixed-dispatch resource screens.
[Prior discharge profile projection](solar-hakadi-bidirectional-findings.md) ·
[TalTech dataset](https://data.taltech.ee/records/6hayh-x0h25)

The discharge proof retains its existing 0–2 s cutoff
persistence range. The 83-string bound combines resources
from separately reconstructed measurements. The transfer to
a connected pack still requires synchronized recharge and
proof that the charge window is available along its stock
trajectory.
[Bound input and sizing record](solar-hakadi-charge-2c-count-sizing.json) ·
[Earlier history screen](solar-hakadi-charge-history-sizing.md)
