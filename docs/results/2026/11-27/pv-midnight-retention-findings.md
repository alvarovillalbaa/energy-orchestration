# Midnight stock loss makes chronological order more valuable

With **346.5 Wh** of deliverable stock, a **2.1 kW**
converter, five-minute means and extrema, and **1 W** of
continuous standby, a modeled 10% loss of closing stock at
midnight raises the required conversion efficiency to
**86.6077%** across the four observed runs and **88.6914%**
for arbitrary repetition of the 56 admitted days.
[TalTech PV observations](https://data.taltech.ee/records/6hayh-x0h25) ·
[Previous efficiency and standby study](pv-efficiency-standby-findings.md)

| Fraction of closing stock lost at midnight | Efficiency in observed order | Efficiency for arbitrary repetition |
| ---: | ---: | ---: |
| 0% | 86.3924% | 88.3150% |
| 1% | 86.4120% | 88.3496% |
| 2% | 86.4319% | 88.3848% |
| 5% | 86.4944% | 88.4945% |
| 10% | 86.6077% | 88.6914% |

At **90%** conversion efficiency, observed order requires
retaining **34.8740%** of closing stock. Arbitrary repetition
requires **65.7944%**. A worst attainable July 12 ends with
13.2803 Wh even from a full opening. July 13 requires at
least 4.6314 Wh at opening. Arbitrary repetition can instead
follow July 12 with August 28, which needs 8.7377 Wh. Dividing
the two opening reserves by the same closing stock gives the
exact two retention thresholds. Independent settlement
also verifies that all observed runs are feasible at the
July 12–13 ratio. The arbitrary replenishment ratio at
this setting is lower, at **55.5763%**.
[Exact efficiency and opening values](../../../../successors/pv-midnight-retention-v1/results/study.json) ·
[Full-domain inverse](../../../../successors/pv-midnight-retention-v1/full-retention-v1/results/study.json)

The full inverse resolves 56 previously clipped thresholds
below one half. Nineteen cases are infeasible even at full
retention, and none admit complete midnight loss. All 30
feasible indefinite cases are limited by the capacity to
carry stock across the worst handoff.

The guarantees use original contracted delivery, supplied
opening stock and retrospective PV summaries. Midnight
retention is an authored one-time multiplier on the
remaining stock. Actual loss rates, operating efficiency,
prospective summaries and transfer to other installations
remain open.
[Method](../../../../successors/pv-midnight-retention-v1/README.md) ·
[Verification](pv-midnight-retention-verification.json)
