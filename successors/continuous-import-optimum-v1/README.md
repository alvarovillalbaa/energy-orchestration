# Continuous battery import-energy optimum

Version: `en03/continuous-import-optimum/1.0.0`.

This successor optimizes imported electrical energy over the complete admitted
finite thermal graph with continuous battery inventory. A matched arm restricts
inventory to the original 0.25 kWh lattice, using the same exact coefficients in
both arms. The [protocol](protocol.json) registers all six prior 48-hour conditions,
and the [derivation](reference.md) states the value-function and independent
polygon-certificate arguments. The earlier feasibility witnesses and native
floating-point optimization outcomes remain unchanged.

The solver retains lower envelopes of closed affine pieces, including gaps and
isolated points. It composes every quarter and valid thermal edge, without
convexifying discrete thermal choices. Every feasible arm needs an attaining
193-state battery/48-edge thermal path and a complete Bellman certificate.
An error or resource limit is never reported as infeasibility.

From this repository with an existing standard-library Python 3.11+ runtime:

```sh
python3 -B -m unittest discover -s successors/continuous-import-optimum-v1/tests
python3 -B successors/continuous-import-optimum-v1/study.py replay-study --logical-time 2026-01-01T00:00:00Z
python3 -B successors/continuous-import-optimum-v1/study.py replay-audit --logical-time 2026-01-01T00:00:00Z
```

`freeze`, `capture` and `audit` create first artifacts exclusively. The explicit
logical timestamp is part of a pinned synthetic research gate, not a current
calendar permission to operate a system. The original admission validator and
separately trusted seal remain in force. Runtime reads versioned producer files;
it does not import sibling packages or change their repositories.

The [freeze](freeze.json) binds new code/tests, native/predecessor dependencies
and the admitted producer artifact. The [manifest](results/manifest.json)
binds six compressed condition payloads. Each contains all hourly functions,
per-edge quarter proofs, both finite tables and complete optimal witnesses.
The [audit](results/audit.json) verifies polygon projections, whole-domain lower
bounds/attainment, lattice recurrences and inherited exact/Decimal witness checks.
It does not import the primary value-function or optimization modules.

Exactness concerns the registered real extension of coefficient values, not
every native floating-point action calculation. The original native Simulator
is not coerced into accepting continuous actions. No global continuous-thermal
optimum, physical battery model, forecasting skill, empirical energy saving,
carbon result or authority to actuate hardware follows. Inputs are reused
inventions with no new observation or untouched holdout. Source export and fresh
installation stay behind Storage Guard; no dependency or source copy is needed.
