# Exact witness-total audit correction

Version: `en03/continuous-import-optimum/1.0.2`.

The [source successor](../continuous-import-optimum-v1.0.1/README.md) captured
all six complete condition certificates. Its first audit stopped because dividing
an integer zero by four introduced floating-point arithmetic into the exact
lattice witness objective sum. Its first failure remains unchanged. Direct
rational readback of both first-condition witnesses attains their stored optima.

The [protocol](protocol.json) changes only the typed witness objective sum.
Integer and rational imported powers are explicitly converted to rational before
quarter-hour integration; floating inputs are rejected. All primary code,
payloads, numerical thresholds and complete polygon/thermal checks remain
unchanged. The [source binding](source-binding.json) and [freeze](freeze.json)
retain both earlier versions, their payloads and failures. Source artifacts are
read in place rather than copied. This is reused evidence, not confirmation.

From the owning repository, using existing Python 3.11+:

```sh
python3 -B -m unittest discover -s successors/continuous-import-optimum-v1.0.2/tests
python3 -B successors/continuous-import-optimum-v1.0.1/study.py replay-study --logical-time 2026-01-01T00:00:00Z
python3 -B successors/continuous-import-optimum-v1.0.2/study.py replay-audit --logical-time 2026-01-01T00:00:00Z
```

`freeze` and `audit` create first records exclusively. The
[corrected audit](results/audit.json) covers every condition and both arms; every
feasible arm retains its exact 192-quarter attaining witness. Source resource
limits and model applicability remain in force. No real plant, continuous thermal
optimum, empirical saving, forecast skill or operating authority follows.
