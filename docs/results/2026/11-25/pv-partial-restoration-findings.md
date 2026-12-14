# June selection did not preserve the summer delivery and reliability gains

At 2,100 W, the June-only rule selected full restoration of opening
battery stock and 13 supporting historical days, the original reference.
It therefore tied the reference at **555.574 kWh** and **55 of 56 days**
of full delivery and reserve compliance. It did not satisfy the registered
requirement for more energy while preserving that count in both months.
At 4,620 W, June selected restoration of one quarter of the opening
excess above the fixed reserve, with support from 13 historical days.
Summer delivery rose from **676.063 to 1,039.397 kWh**, while complete
delivery with the reserve fell from **54 to 51 days**.
[TalTech inverter archive](https://data.taltech.ee/records/6hayh-x0h25) ·
[Frozen protocol](../../../../successors/pv-partial-restoration-v1/protocol.json)

| Opening excess restored | Historical days required | 2,100 W delivered (kWh) | 2,100 W passing days, July / August | 4,620 W delivered (kWh) | 4,620 W passing days, July / August |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 13 | 715.172 | 20 / 27 | 1,051.146 | 21 / 28 |
| 0% | 14 | 637.254 | 23 / 29 | 1,033.300 | 23 / 29 |
| 25% | 13 | 715.172 | 20 / 27 | 1,039.397 | 21 / 30 |
| 25% | 14 | 637.254 | 23 / 29 | 1,021.794 | 24 / 30 |
| 50% | 13 | 715.172 | 20 / 27 | 1,024.805 | 22 / 30 |
| 50% | 14 | 637.254 | 23 / 29 | 1,001.709 | 24 / 31 |
| 75% | 13 | 715.172 | 20 / 27 | 992.790 | 23 / 31 |
| 75% | 14 | 637.254 | 23 / 29 | 966.246 | 24 / 31 |
| 100%, reference | 13 | 555.574 | 24 / 31 | 676.063 | 23 / 31 |
| 100% | 14 | 515.675 | 24 / 31 | 593.897 | 24 / 31 |

## What changes the tradeoff

At 2,100 W, restoring 0%, 25%, 50% or 75% of the opening excess gave
identical day-ahead commitments on all 56 dates for each given support
requirement. Requiring all 14 historical days raised their combined
service and reserve count from 47 to 52. The reference passed 55 days.
Every policy met the modeled reserve on all 56 dates at this converter
limit. The differences in passing days came from incomplete delivery.

At 4,620 W, the chosen quarter-restoration rule left as much aggregate
delivery unmet as the reference, 16.93 Wh. Its three additional failed
dates all ended below the fixed reserve. Three other fixed grid arms
delivered more energy and equaled or exceeded the reference's number
of passing days in each month. The largest retrospective gain among
those arms was **325.647 kWh** with half restoration and 14 supporting
days. It delivered every scheduled bin and fell short of the closing
reserve on July 5 only. In June it tied the reference at ten passing
days and delivered 40.29 Wh less, so it was not chosen. This is a
retrospective grid comparison on the same dates.
[Frozen June selection](../../../../successors/pv-partial-restoration-v1/results/selection.json) ·
[Daily July and August records](../../../../successors/pv-partial-restoration-v1/results/study.json)

## Evidence and applicability

The first fourteen complete June dates seeded the histories. The next
eleven supplied the only policy selection outcomes. July began at the
same empty inventory for every arm, and exact closing stock carried across
adjacent observed dates. Both 13-day-support endpoints reproduce the
commitments, stocks and deliveries for all 224 corresponding predecessor
policy-days. The reverse-time check propagates required stock backward
from the desired closing balance. At any bin the requirement is the larger
of the zero-terminal requirement and the target closing stock minus the
remaining uncapped net charge. Exceeding capacity at any bin rules out
that terminal target. This checks every chosen fraction and its next
percentage point. A separate ledger checks ten-second dispatch. The
common fixed closing reserve is 173.25 Wh. Historical support is a policy
rule on this archive.
Actual telemetry availability and battery behavior, replication at new sites
and prospective selection under a different weather period remain open.
[Parent evidence](pv-terminal-reserve-verification.json) · [Verification](pv-partial-restoration-verification.json)
