# System boundary and interpretation

EN-03 implements a synthetic site-bus active-power benchmark. All powers are
kW, energy kWh, times canonical UTC, intervals 0.25 h with no interpolation or
DST adjustment. Inputs are load, PV and independently varying synthetic wind,
bounded bidirectional grid exchange and hypothetical buy/sell EUR/kWh prices.
No thermal service, demand charge, carbon series or external actuator exists.

Battery capacity is 2 kWh; state indices 0..8 denote increments of 0.25 kWh.
Initial inventory is 1 kWh. Charge and discharge are separately bounded at 3 kW
and mutually exclusive. Charge and discharge efficiency are each 0.9; no
self-discharge is modeled. State evolution is
`E_next = E + 0.25 * (0.9 * charge - discharge / 0.9)`.
Grid import/export are mutually exclusive and bounded by the current grid
limit. Site balance is generation + import + discharge = served load + charge
+ export + curtailment. Battery conversion losses live inside state evolution;
they are reported separately and are not subtracted from the bus a second time.

The scalar objective is import expense minus export revenue plus 0.02 EUR/kWh
battery-throughput proxy, 0.001 EUR/kWh curtailment and unmet-service penalties:
100 EUR/kWh noncritical, 200 EUR/kWh critical. These are fixed research weights,
not measured economic costs. Critical service is 60% of demand; shed other load
first. Every component and unmet energy is retained separately. The terminal
state must be at least the initial state. Short MPC horizons impose that same
inventory at the planning endpoint, deliberately conservative.

Transition construction is not the validator: the independent validator checks
numeric finiteness, power signs/bounds, mutual exclusivity, inventory dynamics,
curtailment, grid limits, critical priority, charging while shedding, site balance
and terminal inventory. Fallback enumerates and validates feasible actions before
choosing minimum immediate objective. A controlled stop preserves the last state
when none exists. External demand infeasibility appears as unmet service; a
physically balanced action with shedding is not evidence of reliable supply.

Forecasts are issued a day before the synthetic scenario. Nominal generation
and demand use deterministic functions; realized innovations use the scenario
RNG independently. Current actual telemetry is available equally to all causal
arms. Vintage arms use the issued forecast; persistence replaces future load,
PV and wind with current observations, retaining known tariff schedules and
forecast grid limits. Unknown future outages are not revealed. Robust MPC uses
nominal and +/-20% load/opposing-generation stress points with rectangular
uncertainty, fixed battery-state decisions and independent grid/service recourse.
These bands are hypothetical, not estimated confidence coverage.

The oracle alone uses future realized frames. It shares the physical model,
weights, lattice and terminal rule. Its information advantage is explicit.
There is no training, learned forecasting, cross-site feature aggregation,
retrieval or future-data read API. Entire seeded site-day IDs are partitioned
between pilot and main. Synthetic examples do not establish empirical realism.

Each decision has an operation ID, current observation, proposal, rejection
reasons, executed action, before/after state and numerical metrics. A hash of the
issued forecast suffix binds the observation to archived source data. Request ID
and observation equality guard execution. Duplicate IDs with identical contents
return the first execution; changed contents fail. Stale or foreign observations
fail before state mutation. The runner catches declared local infeasibility,
records failure signals and retains incomplete runs. It does not sandbox arbitrary
Python adapters; the supported policies are enumerated local functions.

The local deadline checks policy elapsed time before acceptance. Only the
registered bounded local policies are supported. Injected timeout/late-response
signals exercise the domain fallback; they do not prove termination of a hung
external provider. Actual bounded provider execution belongs to FND-02. Neither
this simulator nor the archived FND-01 exchanges permit physical actuation.

No export is attributed to renewable generation: storage-origin accounting is
absent and all export is plain electricity. No reduction in emissions, grid
operational adequacy, aircraft suitability or production readiness is inferred.

