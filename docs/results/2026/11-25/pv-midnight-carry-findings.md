# PV service with inventory carried across observed midnights

At 81% round-trip efficiency, carrying stock across midnight added
**2.374 Wh** to delivery on the preceding-block mean and **0.780 Wh**
on the equal-energy loss-balanced schedule over July and August.
Both power limits gave the same gains. The preceding mean carried
at most **0.0855 Wh** into any midnight at that efficiency, and
delivered about 1.23 MWh in total at 4,620 W.
[Frozen method](../../../../successors/pv-midnight-carry-v1/README.md) ·
[Measured generation](https://data.taltech.ee/records/6hayh-x0h25)

| Round-trip factor | Carry gain at 2,100 W, mean (Wh) | At 2,100 W, loss-balanced (Wh) | At 4,620 W, mean (Wh) | At 4,620 W, loss-balanced (Wh) |
|---:|---:|---:|---:|---:|
| 81% | 2.374 | 0.780 | 2.374 | 0.780 |
| 85% | 2.498 | 0.867 | 2.498 | 0.867 |
| 90% | 2.654 | 1.005 | 2.654 | 1.005 |
| 95% | 28.510 | 129.853 | 2.810 | 64.431 |
| 96% | 64.599 | 206.994 | 2.842 | 96.169 |

At 96% and 4,620 W, the loss-balanced shape gains 96.169 Wh from
carry, including **53.766 Wh on 17 July**. At 2,100 W, the same
shape gains 206.994 Wh and the reset policy discards 240.369 Wh
at otherwise continuous boundaries. Across all evaluated settings,
the aggregate service gain is bounded by that discarded inventory.

The preceding mean delivers more aggregate energy at matched
requests for **every modeled efficiency from 81% to 96%**,
with both midnight policies and both power limits. With carry,
its advantage is at least **31.45 Wh at 4,620 W** and **209.44 Wh
at 2,100 W**. At the 96% anchor and 4,620 W, carry narrows the
mean's advantage from 217.52 to 124.19 Wh. The continuous bounds
apply to the expanded 62-date tape including partial days.
[Per-segment inventory and certified efficiency intervals](../../../../successors/pv-midnight-carry-v1/results/study.json)

The source supplies 61 complete 00:00 origins and 60 continuous
midnight links. The 4 July midnight window failed the completeness
check. The two inventory policies use the same 17,842 windows and
restart empty after a data gap. At each newly admitted 00:00 origin,
both schedules use the preceding mean so that the original request
levels and each day's equal scheduled energy are preserved.
Standing consumption, actual battery response and transfer to other
inverters remain unmeasured.
[Verification](pv-midnight-carry-verification.json)
