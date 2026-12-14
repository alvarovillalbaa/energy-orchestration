# Joint thermal-store and site-battery dispatch

This additive EN-03 controller consumes the independently admitted finite
thermal graph from EN-05 as explicitly pinned data. It imports no EN-04/05
package. The physical plant, forcing and all previous outcomes remain unchanged.
Only control selection and its registered comparison change.

The question is the strict grid-import energy gap between a joint optimizer and
one block-coordinate sweep under identical complete service and terminal stocks.
Both use `F=sum(imported_power_kw/4)`, without tariff, degradation or unmet-load
penalties in selection. Native interval formulas still supply physical validation
and separate hypothetical cost metrics. Exact Fraction costs order the stored
binary64 edge weights; this is not a continuous-plant or measurement-precision
claim. Secondary totals use explicit `math.fsum`, checked against native scoring
within arithmetic support, leaving original source and studies untouched.

At each hourly boundary the thermal store has seven integer-kWh states and the
battery has nine quarter-kWh states, giving 63 joint states. Every thermal edge
composes four validated quarter-hour battery moves. Temperature is fixed at 20 C;
there is no temperature lattice, setback, extra commitment state or invented
subhour thermal response. Whole paths carry raw zone/store and every battery
state through both days. Initial and terminal inventories match exactly on the
declared lattices; numerical drift is retained and checked rather than reset.

A complete joint reachability pass selects the common feasible seed using fixed
lexicographic keys, with no energy ranking. A separate lex-feasible quarter route
is retained in each kernel. The coordinate baseline first optimizes thermal
storage holding **all 193 battery states** fixed, then battery dispatch holding
that thermal path fixed. The joint arm optimizes both. Thus attainability is
shared by construction, and weak joint dominance follows from search inclusion.
Strict gaps, their energy decomposition and common infeasibility are the
exploratory outcomes; weak dominance is not an empirical discovery.

Every one of the three reused invented forcings and two grid caps emits both
arms, retaining infeasibility and errors. A finite-lattice failure is not physical
impossibility: an independent fixture has a valid continuous-state witness but
no lattice path. Separate optimistic energy-window bounds use pinned physical
coefficients and correctly signed electrical/thermal inventory credits. Initial
and terminal requirements tighten prefix/suffix credits; matched whole-horizon
stocks grant no net energy credit. A passing bound proves nothing. Any violated
bound remains conditional on the declared fixed-service model and arithmetic
support, not qualified equipment behavior.

The [protocol](protocol.json) fixes the full matrix, local tie keys, objective,
denominator, failure policy and stopping rule. All computational sources are
sealed before the registered producer graph is generated; exact input bytes are
then sealed before downstream admission/selection. Already exposed unit fixtures,
same-team reviews and reused worlds are not independent confirmation. Later
scientific changes require a successor version preserving first outcomes.

From this repository with an existing Python interpreter, no installation:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/joint-thermal-dispatch-v1 python3.12 -m unittest discover -s successors/joint-thermal-dispatch-v1/tests
python3.12 -B successors/joint-thermal-dispatch-v1/study.py --help
```

`study.py freeze` and `seal` are exclusive one-time registration actions, not
setup needed by the API. After the coordinated freeze and upstream capture:

```sh
python3.12 -B successors/joint-thermal-dispatch-v1/study.py seal --admission ../demand-flexibility/successors/thermal-transition-admission-v1/results/admission.json --out successors/joint-thermal-dispatch-v1/input-seal.json
python3.12 -B successors/joint-thermal-dispatch-v1/study.py run --admission ../demand-flexibility/successors/thermal-transition-admission-v1/results/admission.json --seal successors/joint-thermal-dispatch-v1/input-seal.json --seal-sha256 TRUSTED_CANONICAL_SEAL_SHA --decision-time 2026-01-01T00:00:00Z --out successors/joint-thermal-dispatch-v1/results/study.json
```

Use `replay` with the same explicit arguments to compare complete first bytes.
The selection clock is a logical simulation input, not current-calendar operating
authorization. A seal must come from the reviewed handoff; hashes do not
authenticate authorship or prove that a fabricated admission claim ran EN-05.
The gate checks fixed versions, complete structure and exact registered bytes;
local physics reconstruction remains EN-05's responsibility. Internal short-horizon/representation-only fixtures
cannot satisfy the real pinned source contract or become registered outcomes.

Both arms know the same invented schedules at the start. No real forecast
accuracy, population probability, renewable-origin export, carbon reduction,
continuous optimum or physical actuation follows. Event peaks, descriptive
post-event differences, hypothetical cost and conversion losses remain separate
from the primary import-energy result. Source export and fresh installation are
separate proofs; copying source remains gated by the storage reserve.
