# Calendar-local TalTech profiles and the midnight retention requirement

At **90% conversion efficiency**, limiting transitions to profile
dates at most **eight days apart** requires **52.3627%** midnight stock
retention. The four observed runs require **34.8740%** and arbitrary
order requires **65.7944%**. The arbitrary-order value is first
reached at a **47-day** radius. These results keep the original 2.1 kW
converter, 346.5 Wh capacity, 1 W standby and delivery obligations.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Previous retention comparison](pv-midnight-retention-findings.md)

## Minimum retention by support

Each graph starts with up to full stock on any admitted profile.
Each transition carries one operating midnight. The calendar radius
limits the absolute date difference between profiles, permits jumps
in either direction and always permits repeating the same profile.
The observed reference processes only the four original runs.

| Day-profile support | 87% conversion | 88% conversion | 90% conversion | 95% conversion |
| --- | ---: | ---: | ---: | ---: |
| Observed order | 76.1240% | 54.6266% | 34.8740% | 18.2588% |
| Radius 0–8 days | Infeasible | 98.4175% | 52.3627% | 24.0466% |
| Radius 9–19 days | Infeasible | 98.6936% | 55.5763% | 24.0466% |
| Radius 20–37 days | Infeasible | 98.6936% | 55.5763% | 26.6548% |
| Radius 38–46 days | Infeasible | Infeasible | 58.9739% | 30.2681% |
| Radius 47–61 days | Infeasible | Infeasible | 65.7944% | 30.2681% |

Values are rounded. Grouped radii have threshold bounds that
round to the displayed value. Infeasible graphs fail even at full
retention. All 62 integer radii and exact rational witnesses are
in the study. [Full graph results](../../../../successors/pv-calendar-handoff-v1.0.1/results/study.json)

## Why the calendar radius matters

- At **87% conversion**, August 19 loses 3.3066 Wh of stock per
  repeat before any midnight loss. Repeating it indefinitely
  eventually exhausts the battery, even though the observed
  chronology is feasible.
- At **88% conversion**, the 38-day graph admits July 12 → August 19
  → August 28. Starting full on July 12 can leave only 8.4942 Wh.
  Adding August 19's 0.1237 Wh net gain leaves 8.6179 Wh to open
  August 28, which requires 9.3433 Wh. This path fails at unit
  retention and the direct July 12 → August 28 edge first enters
  the graph at 47 days.
- At **90% conversion**, repeatedly visiting the low-gain August 19
  profile first limits the guarantee. The 9-day graph can follow
  those repeats with the higher opening requirement of August 28.
  The July 12 → August 19 → August 28 path tightens the bound at
  38 days. The direct July 12 → August 28 handoff is exact at 47.

The independent audit rebuilds the daily stock maps, checks the
upper invariant on each allowed transition and verifies lower trace
or ratio certificates. The first frozen runner stopped at an
incorrect import for the chronological comparison. Version 1.0.1
corrects the call and retains the original failure.
[Version record](../../../../successors/pv-calendar-handoff-v1.0.1/deviation.json) ·
[Verification](pv-calendar-handoff-verification.json)

The calendar-distance graph is an authored uncertainty support for
the same 56 admitted TalTech days. Actual weather transitions,
battery retention and prospective delivery performance remain open.
