# Direct polygon certificate verification

Version: `en03/continuous-import-optimum/1.0.4`.

This successor verifies all six immutable
[source certificates](../continuous-import-optimum-v1.0.1/results/manifest.json).
The earlier resource refusal, exact-objective readback error and verifier timeouts
remain preserved. The new [protocol](protocol.json) changes the independent
polygon implementation, without changing any primary optimizer or scientific
payload. Its [source binding](source-binding.json) and [freeze](freeze.json)
also bind every earlier version and first failure.

For a rectangle intersected by two parallel strip boundaries, every vertex lies
on one of the rectangle's four sides. The checker enumerates both feasible
endpoints on each side, including degenerate lines/points, then uses the same
projected lower hull and whole-domain lower-bound/attainment proof. Canonical
integer-pair keys replace rational hash keys, and all quarter transforms are
computed without memoization. The 240-second independent condition allowance,
900-second audit phase and all numerical thresholds remain unchanged.

Before freeze, 160 authored geometry controls compare both earlier independent
vertex constructions and all six complete exposed certificates are checked.
These reused cases are development evidence, not new confirmation. The accepted
[independent audit](results/audit.json) runs separately without importing primary
optimizer/value-function modules and checks every feasible witness with exact
bus and Decimal thermal arithmetic.

From the owning repository with existing Python 3.11+:

```sh
python3 -B -m unittest discover -s successors/continuous-import-optimum-v1.0.4/tests
python3 -B successors/continuous-import-optimum-v1.0.1/study.py replay-study --logical-time 2026-01-01T00:00:00Z
python3 -B successors/continuous-import-optimum-v1.0.4/study.py replay-audit --logical-time 2026-01-01T00:00:00Z
```

`freeze` and `audit` exclusively create first records. No source tree,
environment or scientific certificate is copied. This remains an optimum only
of the declared finite thermal graph and quarter-hour exact-coefficient battery
with known invented forcing. Physical validation, continuous thermal control,
realistic batteries, forecast quality and operating authority remain open.
Source export and fresh installation remain storage-gated.
