# Shortest failing runs in the TalTech calendar graph

The [previous study](../pv-calendar-handoff-v1.0.1/README.md)
proved the retention required for indefinite service. This study
asks how soon a modeled delivery can first fail at fixed retention.
It uses the same 56 day profiles, four conversion efficiencies,
62 calendar radii, 2.1 kW converter, 346.5 Wh deliverable capacity
and 1 W continuous standby. The original delivery commitments and
admissible arcs are unchanged. [TalTech data](https://data.taltech.ee/records/6hayh-x0h25)

Start full at any profile. At each modeled midnight retain
the registered fraction of stock and move to any profile within
the calendar radius, allowing repeats. A day with minimum
opening `a`, net gain `g` and full-stock worst closing `c`
can serve with opening `x >= a`. Its worst closing is
`min(c, x + g)`. The catalogue is reused from the independently
audited calendar study and checked against the producer digest.

Propagate the least attainable stock for every ending profile by
taking the minimum retained closing stock among its predecessors.
The stock map is nondecreasing, so this recurrence is exact until
the first opening fails. Recover an attaining path through the
chosen predecessors. Preserve all previous successful days along
that path and record the first opening shortage. A reported failure
on day three therefore guarantees service for any two-day run
in that graph and exhibits a failing three-day run.

Where the published upper retention endpoint supplies a valid
invariant, retain an indefinite certificate. Otherwise check at
most 366 operating days and distinguish a finite cutoff from an
indefinite guarantee. The comparison also gives the smallest
calendar radius admitting a failure on or before each registered
planning horizon. The audit reruns the finite guarantee backward
from the last day's requirement and verifies every failure path.

This is a retrospective sensitivity on a graph of archived
profiles and modeled thresholds. Calendar radius is a bound on
the distance between profile labels. It has no interpretation as
elapsed operating days or a weather probability. No equipment
retention or prospective service is measured.
