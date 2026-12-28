# The continuous-battery break-even threshold

Use the [accepted two-sided alert model](../alert-false-positive-v1/README.md).
Let α and β be the cold detection and warm false-positive probabilities.
For β < 1 write `a = (α−β)/(1−β)`. All policies start with one common
prefix. After a report they preserve service for every future that still
has positive probability under that report.

## A stronger bound on savings

Take any feasible two-report policy with prefix cost `F`. Let `i` be its
alarm plan and `j` its silent plan. Write their cold and warm import
costs as `Ci,Wi,Cj,Wj`. For a mixed alarm, plan `i` can also be used
after an uninformative report. The same prefix, cold part of `i`, and
plan `j` can be used with a certifying cold report of sensitivity `a`.
When `a=1`, silence certifies warm in both experiments.

The two-sided cost exactly equals the sum of
`β [F + (Ci+Wi)/2]` and
`(1−β) [F + (a Ci + (1−a) Cj + Wj)/2]`.
The first bracket is at least the no-report optimum and the second is
at least the certifying-report optimum. Subtracting from the no-report
optimum shows that savings are at most `(1−β)` times the certifying
alert's savings at sensitivity `a`. At β=0 the earlier certifying
case applies directly. At β=1 the oriented channel is uninformative.

## From one exact contact to the whole first interval

If the optimum reaches this bound at an interior pair `(a,β)`, both
brackets in an attaining policy equal their respective optima. Keep
that policy and vary β in the open unit interval. Its supports remain
admissible and its gain still attains the bound. Vary `a` within the
same certified affine segment of the certifying-alert curve. The
cost of that fixed certifying-alert policy is affine and lies above
the optimum. Equality at a strict interior point forces equality
over the whole segment. The state-domain optima here are attained on
closed support intersections of the exact piecewise-affine functions.

The registered probe has 30% cold detection and 20% false positives.
Its effective sensitivity is 1/8, strictly inside the first positive
segment at all informative report hours. An exact contact therefore
certifies positive savings arbitrarily close to the zero-gain boundary
for every β < 1. At larger detection probabilities, a stronger alert
can simulate a weaker one by sometimes replacing its report with an
independent Bernoulli(β) decision. Savings remain positive. The right
endpoint of the verified first segment gives an attainable lower
bound on savings at every higher sensitivity with that β.
[Comparison of experiments](https://doi.org/10.1214/aoms/1177729032)

The calculation performs two conditional continuous Bellman solves
and independently checks their polygon certificates and the common
report-state optima. Replay `run.py replay --freeze-sha256 HASH` with
the pin in the [verification receipt](../../docs/results/2026/11-25/continuous-alert-threshold-verification.json).
