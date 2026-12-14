# Continuous battery import-energy optimum

Version: `en03/continuous-import-optimum/1.0.4`. Source capture: `1.0.1`.
The wider research goal remains active.

The complete independent audit accepts five continuous-battery optima and four
matched lattice optima among the same six 48-hour conditions. The largest
paired reduction is **0.633233 kWh, or 1.230380% of the matched lattice optimum**.
Mild weather at a 2 kW grid limit is feasible only in the continuous arm; cold
weather at 2 kW remains infeasible in both arms. These are exact model results
on reused invented inputs, not measured energy savings or new confirmation.

| Scenario | Grid limit, kW | Continuous minimum, kWh | Matched lattice minimum, kWh | Lattice minus continuous, kWh |
| --- | ---: | ---: | ---: | ---: |
| heating-mild | 4 | 50.833216 | 51.466449 | 0.633233 |
| heating-mild | 2 | 50.833216 | Infeasible | Not pairable |
| heating-cold | 4 | 92.906171 | 93.011471 | 0.105300 |
| heating-cold | 2 | Infeasible | Infeasible | Not pairable |
| heating-warm | 4 | 33.433407 | 33.442033 | 0.008627 |
| heating-warm | 2 | 33.433407 | 33.442033 | 0.008627 |

Display values are rounded to six decimals. The
[analysis](continuous-import-optimum-analysis.json) and
[six-row CSV](continuous-import-optimum-conditions.csv) retain full rational
values as well as descriptive decimals. All four pairable conditions have
strictly lower continuous model import energy. The exact mild and warm optima
are each equal between their 4 kW and 2 kW conditions; this is a property of
these particular known-input graph problems, not a general peak-shaving result.

## What the optimum covers

Both new arms use the same complete admitted finite thermal graph, full service,
site forcing, equipment coefficients and terminal stocks. There are seven
thermal states, 48 hourly graph decisions and 192 quarter-hour battery actions.
Battery capacity is 2 kWh, power is bounded by 3 kW, and initial/final battery
inventory is 1 kWh. Thermal state begins and ends at zero, with no midnight
reset. Each arm minimizes the exact sum of imported power times one quarter
hour. Tariff, export credit, carbon and event peak are not objectives.

The continuous arm permits real battery inventory; the matched arm restricts
inventory to `0, 0.25, ..., 2` kWh. Both use the same exact real extension of
the frozen binary64 coefficients, including efficiency and the native rounded
base-plus-thermal load addition. Historical native floating-point objectives
remain separate results and have not been relabeled as these new optima.

Backward Bellman functions retain closed affine segments, isolated points and
gaps over battery inventory. The complete graph takes a pointwise minimum over
thermal branches. It never convexifies distinct thermal choices. Convex lower
hulls are used only to project individual affine-piece feasible polygons.

## Evidence and lineage

The [source manifest](../../../../successors/continuous-import-optimum-v1.0.1/results/manifest.json)
binds all six compressed, pooled and decoded scientific payloads. Their total
compressed size is 9,611,240 bytes, within the explicitly versioned 16 MiB
allocation. The [current freeze](../../../../successors/continuous-import-optimum-v1.0.4/freeze.json)
binds 66 owning files and the EN-05 admission payload, preserving all prior
versions and first failures. Original kernel bytes and scientific values do
not change in the verifier successors.

The [accepted audit](../../../../successors/continuous-import-optimum-v1.0.4/results/audit.json)
checks 43,168 quarter transforms across every admitted hourly branch in the six
conditions, complete exact lattice recurrences and whole-domain Bellman lower
bounds/attainment. Every feasible arm has an attaining witness: nine witnesses,
1,728 exact bus quarters, 432 carried thermal hours and 6,498 thermal scalar
comparisons using the inherited separate Decimal checker. The audit never imports
the primary optimizer/value-function modules. Its 5,043,007 grouped applications
are computational checks, not distinct physical samples or independent studies.
This is an executable rational certificate, not a formal theorem prover.

The first versions remain unchanged:

- [v1](../../../../successors/continuous-import-optimum-v1/README.md) stored two
  condition certificates, then reached its original 8 MiB cap while storing the
  computed third condition. No complete manifest or audit was created there.
- [v1.0.1](../../../../successors/continuous-import-optimum-v1.0.1/README.md)
  captured all six certificates losslessly. Its first audit accidentally promoted
  an exact lattice witness sum to floating point when dividing integer zeros by
  four. All nine stored rational objective totals agree with their optima.
- [v1.0.2](../../../../successors/continuous-import-optimum-v1.0.2/README.md)
  corrects that typed sum but reached the second-condition 120-second verifier cap.
- [v1.0.3](../../../../successors/continuous-import-optimum-v1.0.3/README.md)
  retained every proof obligation and increased only the independent condition
  allowance to 240 seconds; it also reached that limit in the second condition.
- [v1.0.4](../../../../successors/continuous-import-optimum-v1.0.4/README.md)
  enumerates all polygon vertices directly on the rectangle boundary and removes
  rational-key memoization overhead. It retains the 240-second condition and
  900-second phase allowances. Geometry controls compare both earlier independent
  constructions on 160 authored cases; all six exposed certificates pass before
  freeze. The separate frozen full audit then passes in about 208 seconds.

These corrections and controls use already exposed cases. None is a fresh
confirmation. Earlier input-loading/receipt errors and verifier development
timeouts also remain in their original evidence files. Historical README links
to manifests/audits that were never created are retained as failed-version history.

There are 34 new focused controls per existing Python 3.11/3.12 runtime, plus
13 native and 16 prior reachability controls. The
[FND receipt](continuous-import-optimum-fnd.json) records four envelope/raw-payload
checks and twelve in-memory tamper rejections; this establishes integrity rather
than physics. The source study and corrected audit each reproduce their scientific
bytes on both existing Python 3.11.16 and 3.12.14 runtimes: four complete phase
replays. The [final verification](continuous-import-optimum-verification.json)
records portfolio preservation and presentation checks. The unchanged original 270-episode native study is not
replayed for this targeted successor change.

## Limits and next question

The global optimum applies only to this finite thermal graph, quarter-hour
real-coefficient battery and perfect invented future forcing. It establishes no
continuous thermal optimum, realistic battery losses/degradation, empirical
efficiency/service, forecast skill, bill/peak improvement or operating authority.
Continuous witnesses are not coerced into the native integer-state Simulator;
no public continuous-controller runtime execution is established.
Admission uses the fixed logical research timestamp `2026-01-01T00:00:00Z`,
not a current operating permission.
No new measurement or untouched holdout is introduced. Physical validation,
source-export execution and fresh installation remain pending; Storage Guard
still refuses large operations. No actuation, publication, infrastructure change
or recovered-laptop data merge occurs.

The next concrete question is how much of this oracle import-energy advantage
survives a matched causal information contract with hard thermal service and
terminal stocks. The existing EN-05 adaptive thermal contract still needs explicit
whole-site EN-03 admission; it cannot be substituted silently for this old graph.
