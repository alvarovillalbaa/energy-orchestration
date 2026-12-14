# Joint thermal and site dispatch: readiness assessment

Status: dependency-ready scope, not a frozen protocol or an executed study.
Prepared after read-only inspection of the completed three-owner thermal
exchange. No new model, experimental matrix or controller has been run.

Question: on the unchanged declared hardware and useful-service boundary, does
joint thermal-store/site-battery selection improve full-service attainability
or imported electrical energy over a fixed sequential optimization procedure?
The [v1 results](../../../../successors/thermal-dispatch-exchange-v1/README.md)
remain immutable contextual evidence: all 2 kW rows shed load, and the three
eligible 4 kW pairs import more energy under the treatment. Their cost-driven
controllers are not a clean comparator for a new energy objective.

The smallest ready model holds hourly useful heat and zone temperature at the
same 20 degC target. Keep the original thermal-store states 0..6 kWh in 1 kWh
steps, the original nine site-battery states, and the same 48-hour horizon.
The hourly boundary has only 7 x 9 = 63 states. Every thermal transition uses
the original standing loss, charge/discharge efficiency, heat-pump/backup
mapping, COP, flow and auxiliaries. Its constant hourly electrical request feeds
a four-quarter-hour battery transfer kernel. This changes control selection,
not the physical plant model, and invents no subhour thermal response.

Use the identical site-import functional in both arms:

`F = sum(0.25 h * imported_power_kW)` over all 192 bus intervals.

Full load delivery, thermal service and all terminal stocks are hard constraints.
A common finite feasibility pass first selects a feasible seed with a fixed
lexicographic ordering and no energy ranking. The sequential baseline performs
exactly one registered coordinate sweep: optimize the thermal-store path while
holding the seed's battery state path fixed, then optimize the battery while
holding that thermal path fixed. Grid flows are recomputed when load changes;
holding a battery path does not freeze obsolete import/export values. Both
updates minimize F under the same constraints as the joint arm. The joint arm
minimizes F over the full declared joint graph. Minimizing heat-pump electricity
alone would be a different proxy objective and is excluded from this contrast.

Weak joint dominance follows from its larger search space. Strict gaps,
trade-offs and infeasible cases are the informative outcomes. Retain three
forcings x two grid caps x two arms = twelve exploratory rows, including every
infeasible row. If the complete finite search finds no feasible seed, both rows
remain infeasible; no paired energy estimate is fabricated. Compare energy only
when both arms meet full service. Keep tariff cost, event peak, rebound,
renewable self-consumption and conversion losses separate. Reduced imports
would not itself establish improved conversion efficiency.

Separate finite-grid infeasibility from stronger necessary energy bounds. For
any window, an optimistic electrical supply is grid-limit energy plus all PV
and wind energy plus at most 1.8 kWh from a full 2 kWh battery. An optimistic
heating-electricity lower bound is
`max(0, required_heat_kWh_th - 5.7 kWh_th) / COP_max_in_window`, using a full
6 kWh thermal store at 0.95 discharge efficiency, the most favorable COP, and
neglecting auxiliary/conversion/standing losses. If base electricity plus this
lower bound exceeds optimistic supply, the service request cannot be met under
those assumptions. A passing bound proves nothing. Whole-horizon bounds get no
net battery or thermal-store credit because terminal inventories are matched.

EN-04 should export versioned finite thermal transitions; EN-05 should check
their heat, store, COP, auxiliary and exact RC accounting independently; EN-03
should compose them with battery/bus transitions. Independently verify selected
paths, small exhaustive optimization fixtures, all conservation ledgers,
hour/quarter-hour energy, terminal inventories and the uninterrupted midnight
state. No adequate-electricity claim may survive unserved bus power.

Before execution, define the complete allowed action graph, tie rules, arithmetic
tolerances, denominator and stopping rule, then freeze a new version in all
owners. Preserve first results without tuning. All schedules remain invented
and known at the start to both arms. Reused worlds are exploratory, not new
confirmation; finite-graph feasibility is not continuous-plant, uncertain-weather,
measured-performance or deployment proof. No dependency or copied source export
is needed to begin this bounded implementation; storage policy still governs
any later heavy operation or export verification.
