# One opening stock for cyclic photovoltaic delivery

On the 56 Tallinn dates, a single opening stock **per day** preserves
the previous guarantee on every date, with either summary and either
converter limit. That stock applies to all compatible ten-second
profiles for its day. Requiring the **same opening on all 56 days**
costs some service. At 2,100 W with block extrema, opening at 7.5 Wh
limits the loss to **0.16 percentage points** against each day's
previous guarantee. This is the smallest possible worst loss on
the registered one-basis-point grid. [TalTech archive](https://data.taltech.ee/records/6hayh-x0h25)

| Converter limit per direction | Block summary | Mean guaranteed delivery with common stock per day | Mean with 50% opening | Smallest worst loss with one opening for all days | Opening band for that loss, approximately (Wh) |
|---:|:---|---:|---:|---:|---:|
| 2,100 W | Mean only | 50.66% | 50.08% | 1.15 pp | 90.294–90.688 |
| 2,100 W | Mean and extrema | 80.90% | 80.46% | 0.16 pp | 7.324–7.802 |
| 4,620 W | Mean only | 86.31% | 81.78% | 1.19 pp | 37.556–37.990 |
| 4,620 W | Mean and extrema | 96.87% | 94.64% | 0.39 pp | 17.138–17.877 |

At 2,100 W with extrema, 173.25 Wh of opening stock (50%) reduces
the guarantee on 12 dates. The largest loss is 3.65 points. At the
optimal shared loss of 0.16 points, the lower bound on stock comes
from August 1 and the upper bound from July 13. At 0.15 points the
two bounds are incompatible. The empty and full openings both
yield zero guaranteed service with mean-only data at either gate.

The band accounts for two distinct needs. Opening energy covers the
worst prefix deficit. Initial headroom allows the battery to restore
its opening inventory after the worst suffix deficit. The 346.5 Wh
capacity and 81% conversion assumption are inherited. The cross-date
range is retrospective and uses completed block summaries from one
site. Dispatch can still depend on the full trace. A causal dispatch
with partial information and performance on new days remain open.

[Protocol](../../../../successors/pv-common-opening-v1/protocol.json) ·
[Exact results](../../../../successors/pv-common-opening-v1/results/study.json) ·
[Verification](pv-common-opening-verification.json)
