# Continuous battery savings with false-positive cold alerts

The earlier half-prior study gives the exact gain threshold for a
quarter-kWh battery lattice and a zero-gain region for continuous
inventory. This successor checks whether the continuous battery can
achieve positive savings arbitrarily close to that boundary. It retains
the 4 kW grid limit, both weather branches, their common observations
through hour 23, and the hard service and terminal inventories.
[Earlier thresholds](alert-false-positive-findings.md)

The anchor uses 30% cold detection and 20% false positives. Its
effective sensitivity, 1/8, lies strictly inside the first certified
positive segment of the certifying-alert curve at each informative
hour. The alarm and silence posteriors are 3/5 and 7/15. Both reports
retain both futures. The two conditional policies begin with exactly
the same thermal stock and battery inventory at the report time.

For any false-positive probability β, the new upper bound on the
two-sided gain is `(1−β)` times the certifying-alert gain at the
effective sensitivity. An attaining interior anchor proves this
formula on the whole first positive segment for every β. A stronger
alert at the same β can reproduce a weaker one, so the first segment
also gives a positive lower bound at higher sensitivities.
[Derivation](../../../../successors/continuous-alert-threshold-v1.0.1/README.md) ·
[Comparison of experiments](https://doi.org/10.1214/aoms/1177729032)

## Exact continuous thresholds and the first savings interval

The anchor attains the scaled bound at all **24 informative report
hours**. Consequently both battery domains have exactly the same
strict gain threshold for every false-positive rate below one.
Write τ for the zero-false-positive threshold. The two-sided alert
has positive value exactly when **α > β + (1−β)τ**. Savings are zero
at the boundary. At hour 24 the observed forcing makes the report
redundant. The always-alarm experiment at β=1 has zero value.

At a 20% false-positive rate the first intervals are as follows. The
displayed limits are rounded. Exact rational boundaries and slopes
are in the study artifact.

| Report hour | Zero-gain boundary | Right endpoint of the first exact gain interval | Anchor gain at 30% detection (Wh) |
| --- | ---: | ---: | ---: |
| 0–21 | 28.146265% | 37.800256% | 0.530715 |
| 22 | 28.146265% | 38.028904% | 0.530715 |
| 23 | 28.897451% | 41.945842% | 0.317223 |

On that interval, savings equal the zero-false-positive curve's first
gain slope times `α−β−(1−β)τ`. For larger detection probabilities,
the exact gain at the right endpoint supplies a lower bound. At 50%
detection and 20% false positives the continuous bounds are
**2.829–10.643 Wh** at hour 22 and **3.754–9.362 Wh** at hour 23.
The independent hour-zero result remains exact on the whole triangle.

The successor's `run.py query` accepts rational probabilities and returns
the certified gain interval in kWh. For the hour-22 example use
`query --hour 22 --alpha 1/2 --beta 1/5 --freeze-sha256 HASH`, with
the pin from the verification receipt.

## Verification and scope

The independent audit reconstructs all 25 common report-state minima,
7,184 quarter-hour transforms, 374,607 conditional polygon checks,
153,920 forward polygon checks and 126 terminal polygon checks.

The first frozen capture passed a generator to an envelope function
whose candidate-budget check takes a length. Version 1.0.1 supplies
the same finite candidates as a list. The first run stopped before
either conditional solve. The original freeze and failure are retained.
[First run](continuous-alert-threshold-first.json) ·
[Corrected protocol](../../../../successors/continuous-alert-threshold-v1.0.1/protocol.json)

The calculation concerns authored alert probabilities and a synthetic
plant. Field calibration, physical service and operating qualification
remain open.
[Exact study](../../../../successors/continuous-alert-threshold-v1.0.1/results/study.json) ·
[Independent audit](../../../../successors/continuous-alert-threshold-v1.0.1/results/audit.json) ·
[Verification](continuous-alert-threshold-verification.json)
