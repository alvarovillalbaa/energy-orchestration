# Midnight stock under calendar-local day substitutions

[Version record](deviation.json) ·
[First attempt failure](../pv-calendar-handoff-v1/results/first-attempt-failure.json)

Keep the [original TalTech PV profiles and delivery commitments](../pv-midnight-retention-v1/README.md).
The scenario uses the original 2.1 kW converter, 346.5 Wh
deliverable capacity, five-minute means and extrema and 1 W
continuous standby. [TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

Use each admitted day as a profile that can be replayed. Permit a
transition only when the profile dates are within the chosen
calendar radius, including repeats of the same profile. Each
transition takes one operating midnight regardless of the date
difference. Radius zero allows indefinitely repeating any
single day. The maximum radius admits arbitrary order. The
observed chronological runs provide a separate reference.

For a day with minimum opening `a`, gain `g` and worst closing
from full `c`, the inherited worst-outcome closing map at an
admissible opening `x` is `min(c, x + g)`. At retention `r`, a
stock invariant has `x[e] >= a[e]` and
`x[e] <= r * min(c[d], x[d] + g[d])` on every edge `d -> e`.
The largest invariant can be found by selecting one active
predecessor bound per day. Re-evaluate after any strict reduction.
A predecessor cycle at `r < 1` has a unique discounted sum.
At unit retention, an allowed self repeat with negative net
gain eventually fails. With nonnegative gains no strict policy
reduction can introduce a unit-retention cycle.

For each date radius, first test the necessary direct handoff and
same-day replenishment ratios. When that bound has a feasible
invariant it is exact. Otherwise enclose the threshold by rational
bisection and retain a failed predecessor trace below it. A
trace may end at a saturated closing bound or repeat a discounted
cycle. Starting full and propagating the worst-day map cannot
maintain all opening requirements if that trace proves a lower
stock ceiling than the next day's required reserve.

The audit rebuilds the daily quantities from the existing raw
supports, verifies each upper invariant on every allowed edge, and
checks the lower certificates without running the policy solver.
The date radius is a modeled uncertainty set for the archived
profiles rather than a forecast of weather persistence.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_calendar.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_calendar.py --freeze-sha256 <pin> --study-sha256 <pin>
```
