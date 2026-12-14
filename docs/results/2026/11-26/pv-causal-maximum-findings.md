# Exact maximum PV delivery with causal daily restoration

With five-minute means alone, the maximum is **zero on all 56 days**
at both converter limits under the exact closing-stock condition. With
means and extrema, every day permits positive delivery. The maximum daily
fractions average **80.685% at 2,100 W** and **95.655% at 4,620 W**.
The fractions refer to the delivery schedule based on the preceding
five-minute window. The controller receives exact whole-day block summaries
before opening and sees the current PV value at each ten-second step.
[TalTech PV data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Preceding comparison](pv-causal-restoration-findings.md)

| Converter limit | Summary | Days with positive maximum | Days retaining inherited optimum | Mean maximum | Mean inherited optimum | Worst loss to inherited optimum |
|---:|:---|---:|---:|---:|---:|---:|
| 2,100 W | Mean only | 0/56 | 0/56 | 0% | 50.663% | 57.48 pp |
| 2,100 W | Mean and extrema | 56/56 | 53/56 | 80.685% | 80.903% | 8.16 pp |
| 4,620 W | Mean only | 0/56 | 0/56 | 0% | 86.313% | 88.37 pp |
| 4,620 W | Mean and extrema | 56/56 | 40/56 | 95.655% | 96.870% | 16.55 pp |

On August 2, the inherited optimum was 97.30% with extrema at both
gates. The exact causal maximum was 94.48% at each. The largest
extrema-based loss at 4,620 W was on August 24, from 96.95% to 80.40%.
Bigger converter limits expand the feasible set for a given target.
Each gate has its own inherited optimum, so the gap to that optimum
can grow even when the causal guarantee improves.

The same August 2 trace illustrates why reducing the request to one
basis point can still fail with means alone. At 2,100 W, one compatible
history leaves 29 slots and 16.111 µWh of PV budget in the final block.
One allowed continuation needs about 2.956 µWh more stock than the
closing target, even if the controller captures every permitted surplus.
Another allowed continuation requires no discharge, so there is no way
to reduce stock to the target from above it.

The daily certificates cover 775,090 rejected integer levels across
224 date, gate and summary combinations. Each rejection interval fixes
one admissible observed history and bounds its negative continuation
slack over the full interval. The independent audit checks every
interval, the causal opening band at each maximum, and 672 online
charge ledgers. The ledgers use the recorded trace and both directions
of sorted concentrated block power.

The result applies to this one-site cohort and the modeled 346.5 Wh
deliverable battery with 81% round-trip efficiency. The controller's
advance summaries are retrospective. Forecast error, delayed
measurements, stock carried between days, and equipment behavior remain
unverified.

[Protocol](../../../../successors/pv-causal-maximum-v1/protocol.json) ·
[Exact daily certificates](../../../../successors/pv-causal-maximum-v1/results/study.json) ·
[Verification](pv-causal-maximum-verification.json)
