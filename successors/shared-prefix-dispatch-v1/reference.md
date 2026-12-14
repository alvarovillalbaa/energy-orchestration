# A scenario tree with a genuinely shared prefix

The [protocol](protocol.json) composes the admitted mild hours 0–23 with either
the original cold or warm hours 24–47. This is a new synthetic EN-03 experiment.
Plant, asset, static zone parameters, clock and electric base tape must agree.
The composition has its own forcing digest; original producer provenance is
retained. Only current forcing and carried states enter the information view.
Old perfect-forecast fields and scenario IDs are excluded.

Write `s` for the thermal graph state and `e` for battery inventory at hour 24.
Let `V_c(s,e)` and `V_w(s,e)` be the already audited suffix Bellman functions.
Infeasibility means an absent value, rather than a very large penalty. A causal
prefix must end in the intersection of both feasible domains, because service
and final stocks are required in both branches. Its terminal continuation cost
is `M(s,e) = (V_c(s,e) + V_w(s,e))/2` on that intersection. The weights are an
authored comparison, not estimated weather probabilities.

The prefix recurrence minimizes quarter-hour imported energy plus this terminal
cost over the complete mild thermal graph and admissible battery flows. It
preserves thermal command commitment within an hour and keeps both stocks at
the fork. Averaging affine pieces uses every pairwise closed-domain overlap;
isolated points and gaps must survive. Since both weights are positive, the
minimum over overlapping piece pairs equals the pointwise mean of the two
lower envelopes. A worked example: if cold has value `2e+1` on `[0,1]` and warm
has `4-e` on `[1,2]`, the causal terminal is defined only at `e=1`, with cost 3.
Taking the union of supports would incorrectly admit impossible futures.

The oracle instead solves the same prefix once with terminal `V_c` and once
with `V_w`. Its mean optimum is a lower bound on the causal optimum: any common
prefix is an admissible candidate in each branchwise minimization. When all
terms exist, their difference is the value of perfect information in kWh.
If a branch is infeasible, no finite expected full-service score or information
value is reported. No branches are removed to make a comparison pairable.

The [planner](planner.py) reuses the immutable exact affine kernels, while the
[verifier](verification.py) uses the separately audited direct polygon checker.
It checks all new Bellman transforms, the custom terminal mean, exact battery
and bus balances, branchwise attainment and identical first 96 actions. A
fresh native thermal replay carries floating point store/temperature through
all 48 hours; an independent private Decimal calculation checks every scalar
against the inherited tolerances. This validates numerical consistency of the
stated model and does not validate equipment physics.

Suffix certificates are source-bound accepted evidence. Their full old dynamic
program is not rerun. A known complete support still conveys future structure
after reveal; this study isolates the common-prefix information restriction
and does not establish performance under general forecast uncertainty.
