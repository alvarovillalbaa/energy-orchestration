# The sensitivity threshold of a delayed cold alert

The alert has no warm-branch false positives and detects a fraction
α of cold futures. The controller receives it at the declared integer
hour. Without the alert the two forcing branches are physically
indistinguishable through hour 23. Service and terminal inventory
constraints remain hard in all supported futures.
[Previous sampled experiment](../delayed-alert-v1/reference.md)

## A parametric recurrence

Under equal priors the alert has unconditional mass α/2. Silence
contains warm mass 1/2 and cold mass (1−α)/2. Keep both cold and warm
constraints on the silent path throughout the closed parameter
interval. At α = 0 that also supplies feasibility for the unused
certain-cold path, so the original no-alert optimum can be used.
At α = 1 this computes the limit from imperfect sensitivity.
Evaluate perfect sensitivity separately because the silent cold
constraint is then removed.

In the lattice, the silent terminal contribution at hour 24 is
the sum of the two branch-tail optima multiplied by their
unconditional masses, provided both are feasible. Each preceding
quarter increments the silent cost by (1−α/2) times its import.
The Bellman minimum therefore has a lower envelope of affine forms
at each state. Discarding an inactive line preserves the minimum
for the whole interval. At the report hour, add the fixed forward
cost and α/2 times the certain-cold continuation at the same
carried state. Minimize across all supported states. The slopes and
their intersections give exact sensitivity intervals and first
positive gains.

## Independently certified continuous portions

With the hard support fixed, the continuous-domain optimum is
the pointwise infimum of affine expected policy costs. It is
concave. Each exact query solves the accepted piecewise-affine
battery Bellman recurrence and checks the same carried-state
intersections. The audit verifies the transient certificate by
independent polygon enumeration.

Concavity proves equality on a proposed affine interval whenever
the exact value agrees at both endpoints and one strict interior
point. The endpoint chord is a lower bound throughout. If a
positive gap existed anywhere, combining that point with the
opposite endpoint would force a positive gap at the interior
contact. The same argument works with any established affine
lower bound and a single interior contact. We use the accepted
immediate-alert curve as a lower bound because an early observer
can ignore a report until the later disclosure time.
[Comparison of experiments](https://doi.org/10.1214/aoms/1177729032)

A certified first decreasing segment also proves the threshold.
Ignoring alerts guarantees that all earlier optima are at most
the no-alert cost. Thinning a higher-sensitivity alert emulates
a lower-sensitivity alert. Together those comparisons make
earlier gains zero if the first decreasing segment starts at
the no-alert cost. Other continuous regions keep their exact
probe records and a typed proof status. Perfect-alert values
retain the original singleton-silence treatment.

The calculations use the known synthetic thermal tree, fixed
priors and explicit signal family. They do not identify empirical
alert sensitivity, dispatch performance at a real site or
standalone thermal feasibility.

Replay `run.py replay --freeze-sha256 HASH` using the freeze
hash from the [verification receipt](../../docs/results/2026/11-25/alert-sensitivity-verification.json).
