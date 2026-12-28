# The shortfall advantage disappears when requested PV energy is equal

At 385 Wh and 4,620 W in each direction, matching requested energy
exactly on each complete held-out day gave the loss-balanced schedule
**84.35 Wh less aggregate delivery** than the preceding-block mean.
It delivered more on **24 of 57 days** and less on **33**. The 2,100 W
gate gave 288.77 Wh less, with 19 days improving and 38 worsening.
The matched result isolates schedule shape using a retrospective
daily multiplier. [Frozen protocol](../../../../successors/pv-matched-service-v1/protocol.json) ·
[Per-chain results](../../../../successors/pv-matched-service-v1/results/study.json)

| Schedule at 4,620 W, 57 complete days | Requested (kWh) | Delivered (kWh) | Unmet (kWh) | Median daily unmet (Wh) |
|---|---:|---:|---:|---:|
| Previous five-minute mean | 1,155.667 | 1,131.738 | 23.929 | 422.64 |
| Loss-balanced previous block | 1,142.106 | 1,130.418 | 11.688 | 210.41 |
| Loss-balanced, scale fixed in June | 1,147.707 | 1,130.946 | 16.761 | 311.76 |
| Loss-balanced, matched after each chain | 1,155.667 | 1,131.654 | 24.013 | 429.26 |

The unscaled loss-balanced schedule reduced unmet demand by 12.241 kWh
while requesting 13.561 kWh less and delivering 1.320 kWh less.
The June calibration multiplier was 1.004904 over 4,303 windows.
It matched requested energy in June. In July–August it still
requested 7.960 kWh less than the preceding mean on complete days.
Every complete day had some shortfall under each schedule when
starting empty, even with the larger converter.

At 4,620 W, the model spilled zero energy on these chains. With
matched demand, the loss-balanced shape sent an extra 367.71 Wh
through battery discharge across the 57 days. Its conversion loss
increased by 86.06 Wh and its terminal stock fell by 1.72 Wh. Those
two changes account for the 84.35 Wh service difference. At 2,100 W,
additional curtailment accounted for 252.38 Wh of the 288.77 Wh
delivery difference.

The dispatch calculation starts with zero stock per contiguous chain.
It verifies both the physical ledger and tight upper bounds on
cumulative service and service plus deliverable stock in all 4,267,440
modeled bin dispatches. These bounds use equal value per delivered Wh
and zero terminal credit. The 67 chains re-use measured AC power from
one inverter, held constant within each ten-second accounting bin
with ideal local visibility. Actual converter response, stock
continuity across gaps and new-site transfer remain open.
[TalTech dataset](https://data.taltech.ee/records/6hayh-x0h25) ·
[Verification](pv-matched-service-verification.json)
