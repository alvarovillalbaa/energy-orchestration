# Information value with an identical first day

Version: `en03/shared-prefix-dispatch/1.0.0`.

Two invented 48-hour futures share mild hours 0–23, then continue with the
original cold or warm hours 24–47. The branch becomes observable at hour 24.
Both have an authored weight of one half; these are not weather probabilities.
The [protocol](../../../../successors/shared-prefix-dispatch-v1/protocol.json)
and [local freeze](../../../../successors/shared-prefix-dispatch-v1/freeze.json)
precede the first calculation. All old inputs, outcomes and failures remain.

The causal policy must choose one common first-day plan and serve both futures
while returning battery and thermal stocks to their declared terminal values.
The oracle knows the branch at hour zero and can choose different first-day
plans. The [derivation](../../../../successors/shared-prefix-dispatch-v1/reference.md)
uses the intersection of suffix feasible domains and their pointwise mean.

| Grid | Battery inventory | Causal expected import, kWh | Oracle expected import, kWh | Perfect information value, kWh |
| --- | --- | ---: | ---: | ---: |
| 4 kW | Continuous | 56.915598 | 56.793150 | 0.122449 |
| 4 kW | 0.25 kWh lattice | 57.240576 | 57.118127 | 0.122449 |
| 2 kW | Continuous | Infeasible support | Infeasible support | Unavailable |
| 2 kW | 0.25 kWh lattice | Infeasible support | Infeasible support | Unavailable |

Values are rounded for presentation; the [four-row CSV](shared-prefix-summary.csv)
and [analysis](shared-prefix-analysis.json) retain exact rational costs. The two
positive information values are exactly equal under the source coefficients.
The selected causal 4 kW plans carry 6 kWh of thermal storage at the fork in
both branches. The warm oracle instead selects zero thermal inventory there.
The cold branch ties its oracle cost; the warm branch incurs 0.244898 kWh more
import under the common-prefix policy. The weighted difference is 0.122449 kWh.
This is a consequence of this finite graph and two-branch support, not a general
value of forecasting or a measured weather benefit.

The cold 2 kW suffix has no feasible continuation from any admitted thermal
state or battery inventory at hour 24. Accordingly both causal branch rows
remain infeasible in each battery domain, and no expected full-service score is
reported. The warm 2 kW oracle is feasible with continuous inventory but is
infeasible on the lattice after the mild prefix. It does not make the whole
support feasible. All nine attaining and seven infeasible rows remain in the
[16-row trajectory CSV](shared-prefix-trajectories.csv).

The [independent audit](../../../../successors/shared-prefix-dispatch-v1/results/independent.json)
checks six new prefix certificates, 21,552 quarter transforms, 894,486 grouped
exact applications and 70 terminal-mean checks. Nine complete trajectories
pass 1,728 exact electric balances, 432 carried thermal hours and 6,498 thermal
scalar comparisons. Both causal branch pairs have identical first 96 actions,
97 battery states and 25 thermal graph states. The maximum independent thermal
scalar discrepancy is about 3.22e-14 in the source units. No stock or temperature
is reset at the fork. A separate process imports neither the new planner nor
the original continuous optimizer.

The [verification receipt](shared-prefix-verification.json) records 20 authored
controls per runtime, exact main/audit replays on Python 3.11 and 3.12, native
regression checks, artifact validation and workspace preservation. The new
compressed proofs occupy 3,250,320 bytes. Accepted source suffix proofs are
reused in place and were not globally recomputed; original native 270-episode
results remain bound prior evidence.

Storage Guard failed (about 14 GiB free versus 34 GiB required), so source-copy
export and fresh installation were not executed. There are no new measurements,
untouched holdouts, equipment qualification, empirical forecast-vintage checks,
actuator authority, infrastructure changes or recovered-laptop integration.

The next useful question is whether a richer revealed-information schedule or
an independently authored uncertainty support preserves this small information
value. Its protocol must be fixed before calculation; changing branches or
reveal time in response to these results would be a new exploratory study.
