# Compact PV summaries improve the guaranteed delivery floor

At the **2,100 W** converter limit, recording 256 W band counts and
sums raises the mean guaranteed service fraction from **74.12%**
with attained extrema to **78.07%**. The bands improve **77 of 83**
complete service windows. Keeping means alone guarantees **43.39%**
on average. The constant-mean calculation gives an optimistic
ceiling of **84.39%**.
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[EN-01 exchange](../../../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md)

| Converter limit | Means only | Means and extrema | Extrema and 256 W bands | Constant-mean ceiling | Windows improved by bands |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2,100 W | 43.39% | 74.12% | 78.07% | 84.39% | 77 of 83 |
| 4,620 W | 46.19% | 75.00% | 79.78% | 84.39% | 82 of 83 |

At 2,100 W the largest improvement is **12.38 percentage points**
on June 3. The bands raise the 74.98% extrema-only floor to 87.36%.
At that converter limit, storage capacity blocks the next grid
point in 63 band-summary cases, discharge power in 17 and net
replenishment in three. All comparisons use the same plant and
target within each date.

Each result is the greatest fraction of the **preceding-quarter
mean power** that meets every ten-second delivery step and closes
the stock balance under every compatible generation sequence.
There are 94 service quarters per admitted source date, from
00:15 to 23:45. The first quarter supplies the initial target
and the final quarter is outside inherited coverage. Nine dates
have missing summaries and their missing positions are retained
in the exact result. Within-date opening stock can vary with the
compatible trajectory.

The isolated EN-03 replay uses the compact payload as its sole
input from the producer. The independent audit checks **1,328**
feasible and next-blocked dispatch points. The constant-mean
ceiling relaxes the discarded timing and distribution information.
Timing of available summaries, battery behavior and field dispatch
feasibility remain unresolved.
[Frozen method](../../../../successors/pv-compact-cyclic-service-v1/README.md) ·
[Exact results](../../../../successors/pv-compact-cyclic-service-v1/results/study.json) ·
[Consumer verification](pv-compact-cyclic-service-verification.json)
