# Causal control can lose exact daily battery restoration

At 2,100 W with five-minute means and extrema, a causal controller
keeps the inherited delivery guarantee on **53 of 56 days** while
closing at the opening stock. At 4,620 W it keeps that gate's inherited
guarantee on **40 of 56 days**. Each gate has its own inherited delivery
targets. With means alone, the inherited level fails on all 56 days
at either gate. The controller receives all daily block summaries
in advance and then sees power one ten-second step at a time.
[TalTech PV data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Trace-dependent comparison](pv-common-opening-findings.md)

| Converter limit | Summary | Retain inherited level | Of those days, need higher opening lower edge | Pass at 75% of inherited level |
|---:|:---|---:|---:|---:|
| 2,100 W | Mean only | 0/56 | 0 | 0/56 |
| 2,100 W | Mean and extrema | 53/56 | 44 | 56/56 |
| 4,620 W | Mean only | 0/56 | 0 | 0/56 |
| 4,620 W | Mean and extrema | 40/56 | 21 | 56/56 |

On August 2 at 2,100 W, the inherited delivery factor is 97.30%.
Consider a history with 25 slots left in the block starting at
20:00 and 52.718 Wh of generation remaining in that block.
One compatible future requires stock at least 59.594 Wh above
the closing target, even with the maximum allowed charge. A
different compatible future can discharge at most 59.016 Wh,
so it requires stock no higher than that amount above the target.
The gap is about **0.578 Wh**, regardless of the opening selected.

Both extrema-based arms also pass on all 56 days at the registered
25% and 50% levels. The mean-only arms fail on all 56 days at all
four positive tested levels, and all arms pass the zero-service
control. The maximum feasible causal level remains open.

For every feasible inherited level, the causal policy was replayed
on the actual trace and two tapes with the extreme PV blocks sorted
in opposite directions. Each replay closes at the opening stock.
The first audit caught two stress tapes using the same order.
Version 1.0.1 regenerates the ascending tape and verifies every
classification and interval against the first capture.
[Initial audit failure](pv-causal-restoration-initial-audit.json)

The guarantee is conditional on the block summaries, observed
current power and the modeled 346.5 Wh, 81%-efficient battery.
Availability of advance summaries, approximation and timing errors,
voluntary discharge and field performance remain open.

[Protocol](../../../../successors/pv-causal-restoration-v1/protocol.json) ·
[Exact daily certificates](../../../../successors/pv-causal-restoration-v1.0.1/results/study.json) ·
[Verification](pv-causal-restoration-verification.json)
