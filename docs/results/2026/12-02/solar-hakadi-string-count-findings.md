# Whole-string sizing with reoptimized TalTech export

The fixed TalTech schedules need 113.042636 Wh at the AC boundary.
Reoptimizing export gave a 70 Wh sufficient witness at the same
1,015 W converter rating and no more than 1 mWh less export per run.
This screen scales reconstructed two-cell Hakadi strings in whole
parallel copies. It keeps EN-02's power floor and worst work over
independent ±25 mV cell cutoff offsets and up to 50 mAh of initial
charge advance.
[Solar capacity certificates](../../../../../solar-capture/docs/results/2026/12-02/pv-slew-stock-reoptimization-findings.md) ·
[Hakadi work enclosures](../../../../../storage-density/docs/results/2026/12-02/hakadi-series-window-findings.md)

| AC-deliverable capacity case | 1C minimum strings | 2C minimum strings |
|---|---:|---:|
| 113.043 Wh, fixed schedules | 108 | 58 |
| 70 Wh, witnessed reoptimization | 106 | 56 |
| 54.744 Wh, refined dispatch witness | **105** | **55** |
| 50.380 Wh, theoretical lower bound | 105 | 55 |

The bottom row gives necessary counts for any admissible solar
reoptimization under the string screen. A solar schedule at the
capacity lower bound has yet to be demonstrated. For the 70 Wh witness,
106 strings work at nominal cutoffs from 3.665 to 3.680 V at 1C.
The 56-string 2C range is 3.445–3.475 V. The common derating of
work and power that these minimum counts can tolerate reaches about
0.413% at 3.680 V for 1C and 0.853% at 3.475 V for 2C.

| Smaller count | Nominal cutoff giving the most work at adequate power (V) | Maximum AC-deliverable stock (Wh) |
|---|---:|---:|
| 105 at 1C | 3.700 | 60.8932478385–60.8932479330 |
| 55 at 2C | 3.510 | 54.7441790445–54.7441790940 |

The small intervals in the last column come from the EN-02 work
enclosures. At any stock below the lower endpoint, the corresponding
count suffices in the model. Above the upper endpoint it falls short
at every power-admissible cutoff. Lowering stock further cannot
remove a string once the power floor or the solar capacity
certificate rules out the next smaller count.

The refined dispatch closes both count minima. At 1C, 105 strings
at 3.700 V cover the 54.744 Wh witness and the power floor rules out
104 across the grid. At 2C, 55 strings at 3.510 V cover the witness
with less than **0.18 mWh** of extra deliverable work under the
screen. A group of 54 strings can support at most 35.938268 Wh,
below the solar lower certificate even at its best power-admissible
cutoff. The minimum solar capacity remains enclosed by the certified
stock interval.
[Refined solar dispatch](../../../../../solar-capture/docs/results/2026/12-02/pv-slew-hakadi-threshold-findings.md) ·
[Joined count certificate](solar-hakadi-string-count-closure-verification.json)

The audit checked 4,032 integer minima directly, including the failure
at one fewer string, and independently scanned all 336 voltage points
at each of 11 stock thresholds. Replay staged 16 hash-pinned files
from three owners without producer code or raw traces. The study is a
sizing calculation with additive work and power under even sharing.
Converter voltage compatibility, charge acceptance, pack interaction
and field export remain unverified.
[Captured results](../../../../successors/solar-hakadi-string-count-v1/results/study.json) ·
[Verification](solar-hakadi-string-count-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_solar_hakadi_count_export.py \
  --freeze-sha256 bbad15d97d8902877db38c16e987aad22ccc82a8eab83d0477be2e8be51d125d \
  --study-sha256 07c501de83422dd062f31c2343109a4cf7ddb92face7763f7aecaf5a3eccf88c \
  --replay-python python3.11 --audit-python python3.12
python3.12 -B tools/verify_solar_hakadi_count_closure.py
```
