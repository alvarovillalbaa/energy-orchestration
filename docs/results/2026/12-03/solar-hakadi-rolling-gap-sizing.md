# TalTech recharge screen with moving current averages

All three selected Hakadi configurations satisfy the
100 µA limit when the ten-second window is divided into
four fixed quarters. Applying the same limit to every
moving 2.5-second window excludes those configurations
at their tested caps, with the same 1 W terminal reserve.
A 1-second moving average also excludes all three.
[EN-02 exact moving gap bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-rolling-gap-findings.md)

| Parallel strings | Cap per cell (V) | Minimum peak gap at 1 s (mA) | Minimum peak gap at 2.5 s (mA) |
|---:|---:|---:|---:|
| 80 | 4.0760 | 2.685–2.695 | 1.419–1.429 |
| 81 | 4.0400 | 2.369–2.379 | 1.348–1.358 |
| 82 | 4.0400 | 1.497–1.508 | 0.703–0.712 |

The 2.5-second gap drops by more than 47% with the 82nd
string at 4.0400 V, and the lower bound still exceeds
seven times the 100 µA limit. The comparison varies the
averaging convention under the same fixed TalTech demand,
±10 µA independent current bias and ±50 µV voltage bias.
These results apply to the selected archive cases.
Synchronous charge availability remains open.
[Instantaneous comparison](solar-hakadi-instantaneous-gap-sizing.md) ·
[Bound inputs and cases](solar-hakadi-rolling-gap-sizing.json)
