# Battery capacity and opening stock under a fixed grid cap

The [preceding study](../thermal-pv-grid-cap-v1/README.md) fixed battery
capacity and solved for the grid limit. Here the thermal treatments
run under two limits from the baseline. The first is the exact baseline
limit for the same date pair and heating scenario. The second is the
maximum baseline limit over all 75 date pairs within a scenario. Keep
the same demand, solar availability, converter power and efficiencies.
Maintain at least 1 kWh at opening and finish with at least the chosen
opening stock. The closing condition prevents a larger opening stock
from supplying a net energy deficit over the window.
[TalTech solar record](https://data.taltech.ee/records/6hayh-x0h25)

Let `P[j]` be the cumulative maximum battery increment through `j`
quarters, with `P[0] = 0`. A quarter that exceeds grid plus discharge
power is infeasible at every energy capacity. If `P[N] < 0`, there is
insufficient energy to restore the opening inventory even with unlimited
storage. Otherwise the feasible pairs of opening stock `S` and nameplate
capacity `C` satisfy all three inequalities below.

```text
S >= max(1 kWh, -min_j P[j])
C >= max_(0 <= i <= j <= N) (P[i] - P[j])
C >= S + max_i(P[i] - P[N])
```

These inequalities follow from the maximal reachable stock given by
`min(S + P[j], C + min_(1 <= i <= j)(P[j] - P[i]))`. Taking `i = 0`
in the capacity bounds adds a redundant constraint because `C >= S`.
The two capacity bounds are monotone in opening stock, so their value
at the smallest possible opening gives the least capacity. The same
maximum construction over the window constraints produces a common
design at the fixed scenario cap. These are energy limits with fixed
converter ratings, not equipment selections.

The audit reconstructs the constraints by working backward, checks
the exact active intervals and verifies feasible stock paths. Results
remain conditional on quarter-average solar and the authored demand
and wind. The solar and thermal sources describe separate sites and
clocks. The model assumes the declared opening stock is available.
