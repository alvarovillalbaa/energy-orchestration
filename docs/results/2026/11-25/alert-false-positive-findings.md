# How false positives change the value of a cold alert

This study retains the two equally likely weather branches, electrical
limits and hard service conditions of the EN-03 benchmark. A binary
report at hour 0 through 24 detects a fraction α of cold futures and
alarms in a fraction β of warm futures. The declared weather first
distinguishes the branches at hour 24. [Previous zero-false-positive study](alert-sensitivity-findings.md)

The new calculation solves both possible messages at a single carried
battery and thermal state. The exact lattice result covers every real
pair of likelihoods after orienting the labels so α ≥ β. It supplies a
threshold for strict savings throughout the positive-support interior and
separate evaluations when a message certifies one branch.
[Method and proof](../../../../successors/alert-false-positive-v1/README.md)

The continuous result retains exact earlier values on the no-false-alarm
edge and at hour zero. At every hour a more informative certifying alert
upper-bounds the savings. Its sensitivity is (α−β)/(1−β). This proves
zero savings throughout the region where the certifying alert was
already worthless. [Comparison of experiments](https://doi.org/10.1214/aoms/1177729032)

## Break-even sensitivity

For the quarter-kWh lattice, savings are strictly positive exactly
when the detection probability exceeds **β + (1−β)τ**, with τ equal
to the earlier zero-false-positive threshold for that hour. The single
affine threshold applies over the full false-positive range, including
the earlier certifying edge. At hour 24 the forcing already identifies
the future before a decision, and all alerts have zero value.

| False positives in warm futures | Detection boundary, hours 0–22 | Detection boundary, hour 23 |
| ---: | ---: | ---: |
| 0% | 10.182831% | 11.121814% |
| 10% | 19.164548% | 20.009633% |
| 20% | 28.146265% | 28.897451% |
| 50% | 55.091415% | 55.560907% |
| 80% | 82.036566% | 82.224363% |
| 90% | 91.018283% | 91.112181% |

Savings are zero at the exact boundary. Displayed percentages are
rounded. The same boundary certifies zero gain for continuous inventory
at or below it at every hour. The continuous interior above it after
hour zero has bounds from the two comparison experiments.

At 50% detection and 20% false positives, the savings are **11.581 Wh**
at hour zero in both domains. The lattice savings are **10.643 Wh** at
hour 22 and **9.362 Wh** at hour 23. The threshold is identical from
hour 0 through 22, and the savings amounts can change. At perfect
detection, lattice imports converge to the perfect report value as
false positives tend to zero at every hour. A perfect report at 2 kW
still leaves the cold service constraint infeasible.

## Verification

The lattice proof carries 10,601 affine posterior segments across 25
report hours. An independent recurrence collapses each four-quarter
transition before checking 5,218,790 suffix inequalities and 112,180
threshold and boundary inequalities. The direct calculation rechecks
150 registered likelihood pairs at their carried report states.

The first development check looked for the older lattice payload among
the study and audit hashes. The retry checked its recorded file hash in
the owner manifest and passed before the new study was frozen. [Development failure](alert-false-positive-development.json) ·
[Corrected check](alert-false-positive-development-retry.json)

The forecast probabilities and plant are synthetic. Empirical forecast
calibration, service qualification and operating dispatch remain open.
[Exact results](../../../../successors/alert-false-positive-v1/results/study.json) ·
[Independent audit](../../../../successors/alert-false-positive-v1/results/audit.json) ·
[Verification](alert-false-positive-verification.json)
