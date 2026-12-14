# How many TalTech delivery days remain guaranteed at fixed retention?

At **90% conversion efficiency and 55% midnight retention**,
calendar radii up to eight days preserve indefinite delivery.
At radii of nine through 37 days every run lasts at least nine
operating days, and the shortest failing run lasts ten. At radius
38 the first failure is possible on day two. The converter stays
at 2.1 kW, with 346.5 Wh deliverable stock and 1 W standby.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Indefinite-retention study](pv-calendar-handoff-findings.md)

| Conversion | Midnight retention | Calendar radius | Earliest possible failure |
| ---: | ---: | --- | --- |
| 87% | 100% | 0–1 days | Day 83 |
| 87% | 100% | 2–3 days | Day 31 |
| 87% | 100% | 4–19 days | Day 15 |
| 87% | 100% | 20–61 days | Day 2 |
| 88% | 100% | 0–37 days | Indefinite guarantee |
| 88% | 100% | 38–46 days | Day 3 |
| 88% | 100% | 47–61 days | Day 2 |
| 90% | 55% | 0–8 days | Indefinite guarantee |
| 90% | 55% | 9–37 days | Day 10 |
| 90% | 55% | 38–61 days | Day 2 |
| 90% | 60% | 0–46 days | Indefinite guarantee |
| 90% | 60% | 47–61 days | Day 2 |

At 87% conversion, with full retention and no substitutions
between distinct profiles, the August 19 profile runs 82 times
before the next opening drops to **7.1393 Wh** against a
**7.6986 Wh** requirement. At 88% conversion and full retention,
the shortest failing run at radius 38 is July 12 → August 19 →
August 28. Its final opening is **8.6179 Wh** against **9.3433 Wh**
required. At 90% conversion and 55% retention, the ten-day
witness at radius nine starts with August 15, uses August 19
eight times and ends on August 28.

The exact study covers 1,488 combinations of conversion,
retention and calendar radius. It finds 798 finite first
failures and proves 690 indefinite guarantees. Each finite
case has an attaining path from full stock. An independent
backward calculation verifies service on all shorter paths.
The audit also checks every transition in the 690 invariant
certificates and the first failing radius at each of the
registered planning horizons.
[Exact results](../../../../successors/pv-calendar-horizon-v1/results/study.json) ·
[Audit](../../../../successors/pv-calendar-horizon-v1/results/audit.json)

The guarantee covers the 56 admitted day profiles and their
modeled stock maps. Each edge advances one operating midnight.
Calendar radius compares profile labels, so neither the number
of calendar days between observations nor the resulting
sequence frequency estimates how often a real outage would occur.
[Method](../../../../successors/pv-calendar-horizon-v1/README.md) ·
[Verification](pv-calendar-horizon-verification.json)
