# Five-minute battery requirements grow when stock carries forward

With the preceding-five-minute mean as the delivery target, a 385 Wh
store with 4,620 W directional limits can serve the windows independently
on **57 of 57 gap-free days**. One opening stock for the whole day reduces
that count to **7 of 57**. An efficiency-balanced target raises it to
**15** and reduces the median carried capacity by 26.9%, from **673.61
to 492.26 Wh**. It schedules **1.22% less AC energy** over the same support.
[Frozen method](../../../../successors/pv-stock-carry-v1/README.md) ·
[TalTech dataset](https://doi.org/10.48726/6hayh-x0h25).

| Causal delivery target, 90% each way | Median maximum capacity with five-minute reset (Wh) | Median carried capacity (Wh) | Largest carried capacity (Wh) | Gap-free days through both gates with carry / 57 |
| --- | ---: | ---: | ---: | ---: |
| Last ten-second mean | 196.96 | 558.93 | 1,648.89 | 19 |
| Previous five-minute mean | 184.10 | 673.61 | 1,098.63 | 7 |
| Previous block balanced for losses | 181.42 | 492.26 | 735.05 | 15 |

The efficiency balance lowers capacity versus the previous mean in
63 of the 67 chains, raises it in three and ties in one. The last-sample
schedule covers more days at the 385 Wh and 4,620 W gates, despite its
higher median and worst capacity. At 2,100 W per direction and the same
capacity, the three schedules cover 9, 6 and 10 gap-free days respectively.
[Complete chain ledger and capacity witnesses](../../../../successors/pv-stock-carry-v1/results/study.json).

The preceding-mean schedule telescopes exactly at unit efficiency.
All 57 complete scored days have zero terminal stock change in
that ablation and satisfy the gates at 385 Wh and 4,620 W.
Capacity is still needed for swings inside the day. With 90% one-way
efficiencies, the same schedule's median modeled conversion loss
is 464.85 Wh per supported chain. Its median carried capacity rises
from 347.69 to 673.61 Wh, reversing the capacity ranking against
the last-sample schedule.

The comparison covers 17,781 windows in 67 uninterrupted chains on
62 source-clock days. Gap-free scored days start at 00:05. Opening
inventory is selected retrospectively once per chain for the exact
capacity certificate. The schedule is set from completed bins only.
The source is one inverter's ten-second AC means. Actual battery
response, inventory across days and new-site transfer remain open.
[Verification](pv-stock-carry-verification.json).
