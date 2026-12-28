# Minimum useful sensitivity of a delayed cold alert

The EN-03 model assigns equal probabilities to the cold and warm
futures. The two futures carry the same observable forcing before
hour 24. The report detects a fraction of cold futures and issues
zero false positives. A smaller report hour gives the controller
more time to use the information. Every supported future must
meet the same service and terminal inventory constraints.

The calculation uses the matched 4 kW model with continuous and
quarter-kWh battery inventory. For sensitivity below one, silence
still admits both forcing branches. At one, a silent report rules
out cold forcing. The study calculates the limiting cost with both
branches enforced and the cost at perfect detection separately.
Each of the two inventory domains retains the 2 kW infeasibility
even with cold forcing known in advance.

## Thresholds in both battery domains

The continuous and quarter-kWh battery domains yield the same
import savings for every sensitivity and each of the 25 report
hours. The table gives the infimum sensitivity at which savings
begin. Savings are zero at the listed boundary and positive
above it.

| Report hour | Exact boundary | Cold detection |
| --- | --- | ---: |
| 0–22 | `105034453292009/1031485795109062` | 10.182831% |
| 23 | `38430083327019/345537897817862` | 11.121814% |
| 24 | No gain at any sensitivity | — |

The entire savings curve is identical from hour 0 through hour
17. Perfect detection gives the same import as the limit from
imperfect detection at every hour in both domains. The maximum
expected gains are 122.449 Wh through hour 17, 121.138 Wh at
hour 22 and 74.259 Wh at hour 23. Absolute import with the
lattice exceeds continuous-battery import by 324.978 Wh
throughout the frontier, including the no-alert baseline.

## Evidence for the full continuous curve

The lattice recurrence resolves 169 affine intervals. In the
continuous battery, 139 match an immediate-alert lower bound
and have an exact interior contact. The other 30 have exact
contacts at both ends and at a strict interior point. Concavity
extends those contacts to the full intervals. The study uses
21 new exact continuous sensitivity probes, each evaluated
at all 25 report hours. It reopens all 700 matched 4 kW
values and retains the 700 infeasible 2 kW roles from the
sampled predecessor.

The audit checks both ends and the midpoint of each lattice
interval with a separate scalar recurrence. It makes 507
comparisons using 54 unique sensitivities. It also verifies
153,920 forward polygon conditions and 3,910,480 conditions
in the continuous probe certificates. Python 3.11 and 3.12
reproduce the complete frontier, study and audit byte for byte.

## Protocol history

Version 1.0.0 stopped on a Python module name collision. Version
1.0.1 resolved the collision and then stopped because the older
audit lacked a field used by a later verifier. Version 1.0.2
validated the older schema and checked the hashes originally
registered for both source files. The first two attempts generated
zero sensitivity observations. The study keeps their frozen
implementations and failure records.
[First attempt](alert-sensitivity-first.json) ·
[Second attempt](alert-sensitivity-v1.0.1-first.json) ·
[Corrected protocol](../../../../successors/alert-sensitivity-v1.0.2/protocol.json)

The study gives exact results for a synthetic alert family and
fixed weather tree under authored probabilities. It adds zero
site measurements and leaves empirical alert calibration and
operating dispatch qualification open.

[Method](../../../../successors/alert-sensitivity-v1.0.2/README.md) ·
[Exact results](../../../../successors/alert-sensitivity-v1.0.2/results/study.json) ·
[Audit](../../../../successors/alert-sensitivity-v1.0.2/results/audit.json) ·
[Verification](alert-sensitivity-verification.json)
