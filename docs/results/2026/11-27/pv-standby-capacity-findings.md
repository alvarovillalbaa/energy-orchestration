# Capacity can preserve the observed PV chronology while repetition needs more energy

With a **2.1 kW converter**, five-minute PV means and extrema,
and 1 W of continuous standby, **359.428 Wh of deliverable stock**
is enough to preserve the original commitments across the observed
chronology. This is 12.928 Wh above the earlier 346.5 Wh. Charging
the same 24 Wh of standby at day end raises the minimum to
**370.337 Wh**. Each of the four observed runs chooses its own
opening stock. Consecutive days carry stock, and omitted dates
break the chain. [Earlier fixed-capacity result](../11-26/pv-distributed-standby-findings.md) ·
[TalTech observations](https://data.taltech.ee/records/6hayh-x0h25)

| Same original commitments at 1 W standby | Distributed draw, Wh | End-of-day charge, Wh |
| --- | ---: | ---: |
| Four observed runs | 359.428 | 370.337 |
| Any one day | 354.757 | 370.337 |
| Any two days | 389.845 | 394.254 |
| Any seven days | 509.431 | 513.840 |
| Any fourteen days | 676.851 | 681.260 |
| Any 56 days | 1,681.372 | 1,685.781 |
| Indefinite repetition or ordering | Infeasible at every finite capacity | Infeasible at every finite capacity |

Arbitrary order allows any admitted profile to repeat. For the
original commitments under either standby placement, the August 30
profile can draw down **23.917 Wh net per repeat**. Extra opening
stock covers a finite number of those days. For indefinite service
at 2.1 kW, the minimum reduction in every day's delivery fraction
is **87 basis points** even when capacity is free to increase.
At that reduction the required capacity is 323.465 Wh for
distributed standby and 328.989 Wh for the end-of-day charge.

All 32 registered scenarios have a finite capacity for the
original commitments in observed order. All 24 positive-standby
scenarios admit a repeated day with negative net replenishment at
those commitments, so extra capacity alone cannot deliver them
indefinitely. Increasing capacity lowers the minimum indefinite
reduction in 22 of the 32 scenarios compared with the prior
fixed-capacity result.

The capacity proof uses a day's largest prefix and suffix losses,
least net gain, and largest intraday drawdown. It composes these
over the exact archived dates or under arbitrary repetition.
An independent reconstruction works from ten-second power values
and backward block transfers. It checks 311 reduction anchors,
1,555 finite horizons, and all 64 previous fixed-capacity decisions.
The original audit entry point hit an import collision. The
versioned audit loader correction preserves the original refusal,
first capture and exact arithmetic. [Method](../../../../successors/pv-standby-capacity-v1/README.md) ·
[Audit correction](../../../../successors/pv-standby-capacity-v1/audit-v1.0.1/README.md) ·
[Verification](pv-standby-capacity-verification.json)

The numerical results refer to deliverable AC-side stock for the
inherited per-date commitments and retrospectively available
summary sets. Initial inventory is supplied. Real pack sizing,
self-discharge, aging, auxiliary demand and dates beyond the
catalogue remain open.
