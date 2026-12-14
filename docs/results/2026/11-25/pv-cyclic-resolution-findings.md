# Five-minute averaging overstates cyclic PV delivery at a tight power limit

At **2,100 W per direction**, averaging inverter power over five
minutes raised the maximum fraction of the delivery schedule on all
**56 complete days**, by **11.08 percentage points** on average. Both
resolutions use the same measured generation energy and the same
preceding-window target in every five-minute block. Both require
the modeled battery to end each day at its opening inventory.
[EN-01 power projection](../../../../../solar-capture/successors/pv-ten-second-ramps-v1/README.md)

| Converter limit per direction | Median schedule fraction at 10 s | Median schedule fraction at 5 min | Mean increase from averaging | Largest increase |
| --- | ---: | ---: | ---: | ---: |
| 2,100 W | 78.805% | 97.170% | 11.084 pp | 43.17 pp |
| 4,620 W | 97.455% | 97.820% | 0.439 pp | 1.50 pp |

At 2,100 W, discharge power blocks the next 0.01-percentage-point
step on 40 days at ten seconds and 21 at five minutes. On July 16,
the finer model can supply 52.76% of the schedule and the averaged
model can supply 95.93%. The discharge power limit binds at ten
seconds. At five minutes, energy capacity binds.

At 4,620 W the remaining difference comes from the energy limits.
At ten seconds, replenishment blocks the next step on 36 days and
capacity on 20. With averaging, those counts are 40 and 16. Neither
resolution can deliver the full preceding-window schedule on any
admitted day at either power limit with the modeled 346.5 Wh of
deliverable stock and 81% round-trip efficiency. Averaging removes
some short deficits and surplus-to-deficit conversion loss, even
with matched source energy. [Exact daily records](../../../../successors/pv-cyclic-resolution-v1/results/study.json)

The independent backward stock calculation checked all 224 lower
and upper fraction brackets and the full-service endpoints. It
also verified the periodic dispatch across 999,936 accounting bins.
Six of 62 dates are excluded due to missing generation or prior
midnight history. The generation values are measured ten-second
AC means at one site. The battery and its efficiency are modeled.
Targets use prior measured windows, and both the maximum daily
fraction and opening stock use the recorded day retrospectively.
[Publisher data](https://data.taltech.ee/records/6hayh-x0h25) · [Verification](pv-cyclic-resolution-verification.json)
