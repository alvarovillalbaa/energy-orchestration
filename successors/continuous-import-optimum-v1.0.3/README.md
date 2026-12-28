# Complete certificate verification resource successor

Version: `en03/continuous-import-optimum/1.0.3`.

This version reads all six complete certificates from the immutable
[v1.0.1 capture](../continuous-import-optimum-v1.0.1/results/manifest.json).
The [typed objective correction](../continuous-import-optimum-v1.0.2/README.md)
passed its first complete condition, then its second certificate reached the
120-second verifier cap. That first failure remains preserved. This
[protocol](protocol.json) allocates 240 seconds per independent condition check;
the 900-second phase limit, every numerical threshold and every proof obligation
remain unchanged. Primary optimization retains its original 120-second limit.

The [source binding](source-binding.json) and [freeze](freeze.json) bind the
earlier versions, exact source coefficients, six payloads and all first failures.
The new condition-check function differs only in timeout constant and error text;
pre-freeze AST equivalence is recorded. The exact integer/rational witness total
from v1.0.2 is reused. No primary solver or scientific result changes or copies.

Using existing Python 3.11+ from the owning repository:

```sh
python3 -B successors/continuous-import-optimum-v1.0.1/study.py replay-study --logical-time 2026-01-01T00:00:00Z
python3 -B successors/continuous-import-optimum-v1.0.3/study.py replay-audit --logical-time 2026-01-01T00:00:00Z
```

`freeze` and `audit` exclusively create first records. The
[complete audit](results/audit.json) checks domain coverage, every Bellman
lower bound and attainment condition, complete lattice recurrence and all
192-quarter witnesses with inherited exact bus and Decimal thermal checks.
Logical proof applications are not physical samples or independent replications.

This remains an optimum only in the declared finite thermal graph and
quarter-hour exact-coefficient battery model with known invented forcing.
Continuous thermal control, realistic batteries, empirical saving, forecast
quality, operating authority, source export and fresh installation remain open.
