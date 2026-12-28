# False positives in delayed cold alerts

Use the same two equally likely forecasts, the same 4 kW plant and
the original physical reveal at hour 24. Let α be the probability
of an alarm given cold and β its probability given warm. Orient
the report labels so 0 ≤ β ≤ α ≤ 1. A shared dispatch prefix leads
to one carried state at the report time. Each report then has its
own continuation with service for every branch it still supports.
[Earlier zero-false-positive frontier](../alert-sensitivity-v1.0.2/README.md)

## Exact lattice value for all likelihoods

At each reachable report state the optimum with both futures
supported is the lower envelope of posterior-affine Bellman costs.
Each line represents a feasible policy with cold and warm imports
`C` and `W`. For joint masses `c,w` the expected continuation is the
minimum of `c C + w W`. An alarm has masses `α/2, β/2` and silence
has masses `(1−α)/2, (1−β)/2`. Sum their independently optimized
continuations and the same prefix cost, then minimize over states.
At a certainty edge, replace the corresponding continuation by the
accepted singleton value. An absent report contributes zero.

In the interior each pair of supported report policies has cost
`b + mα + nβ`. A pair with `m ≥ 0` cannot improve the no-alert
baseline for α ≥ β, because it cannot improve at α = β. A pair
with `m < 0` improves precisely when `α > (b − B + nβ)/(−m)`
for baseline `B`. The lower envelope of these thresholds gives
the entire break-even curve. At equality savings are zero for
the interior support. On α = 1, compute a separate warm-silence
boundary. The previous cold-certifying edge at β = 0 is retained.

## Both battery domains

For β < 1, let `a = (α−β)/(1−β)`. A certifying cold alert with
sensitivity `a` can simulate the two-sided channel by adding an
independent alarm of probability β when the certifying alert is
silent. That certifying experiment's known savings upper-bound
two-sided savings in both domains. In particular, if its threshold
is τ, all channels at or below `α = β + (1−β)τ` have zero value.
The earlier all-posterior optimum also gives the exact hour-zero
value in both domains and an upper bound on savings at later hours.
[Comparison of experiments](https://doi.org/10.1214/aoms/1177729032)

Replay with `run.py replay --freeze-sha256 HASH`. Query a certified
channel with `run.py query --freeze-sha256 HASH --hour 10 --alpha 1/2
--beta 1/5 --domain lattice`. Use `continuous` for that domain's exact
faces and bounds. The pin is in the
[verification receipt](../../docs/results/2026/11-25/alert-false-positive-verification.json).
