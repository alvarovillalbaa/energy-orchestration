# Firming PV schedules from an empty battery

Reconstruct the same 17,781 complete five-minute windows and 67 contiguous
chains used by the carried-inventory study. Start with zero inventory per
chain and carry it across every supported window. Allow curtailment and
record unmet delivery without grid energy or a terminal inventory target.
Use a modeled 385 Wh internal store, AC power limits of 2,100 and 4,620 W
in each direction and 90% one-way efficiency. In each ten-second bin,
treat the observed nonnegative AC generation mean as constant and
available locally. [TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[EN-01 producer](../../../solar-capture/successors/pv-causal-bands-v1/README.md) ·
[Carried-inventory parent](../pv-stock-carry-v1/README.md)

Compare the preceding-five-minute mean and the loss-balanced level
from the same completed bins. Also scale the loss-balanced level in
two ways. Fit one multiplier by matching total schedule energy on the
15 June calibration days, then apply it unchanged in July and August.
Match schedule energy exactly per held-out chain in a retrospective
diagnostic to isolate the effect of the target's time profile. This
last arm uses the complete chain to set its multiplier. Report it
separately from the three schedules available at each origin.

Serve the local target directly from generation, charge with as much
usable surplus as possible, and discharge to meet each deficit within
stock and power bounds. Value each delivered Wh equally. With no
terminal value, this policy maximizes total service for each fixed
target sequence even against a policy with future information.

In equal-length bin energy units, let `A` be delivered AC energy to date,
`V=A+S` with `S` the deliverable AC stock, and `G, D, P, C` be current
generation, request, directional converter limit and deliverable
capacity. The maximum next `A` is bounded above by
`min(A+D, A+G+P, V+G)`. The next `V` is bounded above by
`min(A+D+C, V+min(G,D)+0.81 min(P,max(G-D,0)))`. In surplus, any
extra charge obtained by shedding part of the request is worth at
most 0.81 times the shed AC energy. In deficit, delivered AC energy
plus net deliverable stock cannot grow faster than generation.
Both bounds are monotone in `A,V`, and the local rule attains both
at each step. Check the rule with those two recurrences and an exact
bus and stock ledger. The last available stock is reported as stored
energy and carries no credit in the service objective.

Complete days here cover 00:05 through midnight. On partial days, an
unscored interval ends a chain. The model uses one historical inverter
and ideal within-bin generation visibility. Converter response, storage
through unobserved gaps, energy tariffs and battery wear require
separate evidence.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
