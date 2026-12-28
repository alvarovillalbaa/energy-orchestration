# Continuous inventory on the finite thermal graph

This is a numerical refinement of the retained finite thermal/battery study,
not a new equipment experiment. Its primary question is whether a complete
trajectory exists for mild 2 kW when battery inventory can vary continuously.
The thermal graph, quarter-hour time grid, input values, capacity, power and
efficiency stay fixed. No energy optimum is sought.

For a quarter-hour frame, let `L` be total load including held thermal demand,
`R = PV + wind`, `G` the import/export cap and `b = discharge - charge`.
Charge and discharge are mutually exclusive and at most `P = 3 kW`, so
`-P <= b <= P`. Full electrical service needs `L - R - b <= G`, giving
`b >= L - R - G`.

For negative net demand, export is capped at `G`; residual curtailment is
`max(R + b - L - G, 0)`. It may not exceed available generation `R`.
This is equivalent to `b <= L + G`. Without this bound, a model could dispose
of battery discharge as fictitious renewable curtailment in an empty outage.
Thus the complete admissible bus-power interval is

`max(-P, L-R-G) <= b <= min(P, L+G)`.

If its lower endpoint exceeds its upper endpoint, the frame is infeasible.
Otherwise every power in that interval has a canonical full-service bus action:
`charge=max(-b,0)`, `discharge=max(b,0)`,
`import=max(L-R-b,0)`, `export=min(max(R+b-L,0),G)` and
`curtail=max(R+b-L-G,0)`. These flows satisfy bus balance, both mutual
exclusivity constraints and the generation-curtailment limit.

For duration `dt=1/4 h` and efficiency `eta`, battery energy increment is
`-dt*b/eta` for discharge and `-dt*eta*b` for charge. This is a continuous,
strictly decreasing function of `b`, so the admissible increments form one
closed interval `[l,u]`. These powers and increments are independent of
inventory; inventory constraints enter through both endpoints lying in `[0,2]`.
Power and inputs are held constant over each quarter. Under this integration
model energy is monotone within that quarter, so endpoint bounds also bound
its interior. This is not a continuous-time thermal-control model.

Given a closed target energy interval `[a,b]`, all predecessors are exactly
`[a-u,b-l] intersect [0,2]`. Necessity follows by subtracting an admissible
increment. Sufficiency follows because any predecessor in that intersection
has a nonempty intersection of `[E+l,E+u]` with `[a,b]`; any point there supplies
an admissible next energy and hence a canonical action. The same argument
applies to each component of a union. Images/preimages of different thermal
branches can be disjoint; merging across a gap would fabricate reachability.

Start the backward recurrence from the singleton terminal state
`thermal=0, battery=1 kWh`. Compose four quarter preimages per thermal edge,
then take the union over all valid edges from each source thermal state.
Induction over the 48 hours proves that each recorded layer is exactly the
energy set with a valid terminal suffix under this model. A complete certificate
excluding initial `thermal=0, battery=1` proves model infeasibility. An incomplete
calculation, component-budget limit or error provides no such proof.

If the initial state belongs to its complete layer, reconstruct a witness by
choosing a suffix-feasible thermal edge and then, in each quarter, an energy in
the current increment interval and next suffix set. The retained 193 energies,
192 actions and 48 thermal edges make the existential claim reviewable.
Their canonical tie rule selects a feasible witness, not an energy/cost optimum.
Thermal service and raw inventories still need the carried thermal/zone replay;
local edges alone do not prove complete site service.

The rational model uses exact values of frozen binary64 inputs and the native
binary64 efficiency `.9`. Total load is the same binary64 addition of frozen
base load and thermal edge electricity before conversion to a Fraction.
Exactness applies to these equations and values; it does not reproduce every
native floating-point operation for arbitrary controls. The native Action has
an integer state index and cannot validate a continuous witness. A separate
checker must recompute exact balances and confirm float residuals within the
inherited support tolerances, without rounding stocks into compliance.

The [registered protocol](../../../../successors/continuous-battery-feasibility-v1/protocol.json)
freezes the matrix, numerical interpretation, witness rule and stopping rule.
The three reused invented forcings provide zero new measurements or independent
confirmatory units. A witness or negative certificate remains conditional on
this finite thermal graph, known schedule and idealized battery; neither
establishes physical-device feasibility, efficiency or operating authority.
