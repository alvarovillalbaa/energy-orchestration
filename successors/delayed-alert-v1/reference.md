# A cold alert arriving before the physical branch separates

Keep the [accepted two-future tree](../lead-time-v1/reference.md) with
equal cold and warm priors, identical forcing until hour 24, and hard
terminal inventory and service requirements. An exogenous alert at
hour `r` is either a certain cold report or silence. It never reports
cold in the warm branch. Silence has cold posterior `q`. Bayes
plausibility gives a cold report probability
`w = (1/2 - q)/(1 - q)` and sensitivity `2w` conditional on cold.
This yields a nested family of experiments. An earlier alert can be
ignored until later, and an alert with higher sensitivity can be
independently suppressed to emulate a lower one. These are instances
of Blackwell's comparison of experiments. [Blackwell](https://doi.org/10.1214/aoms/1177729032)

Select the silent posteriors from the exact accepted prefix tapes,
including the uninformative and perfect endpoints. This makes both
hours and forecasts explicit without introducing new plant models.
The timing comparison holds exactly on the registered channels and
every integer hour from zero to 24.

## Compose the optimum at the alert's carried inventory

At hour `r`, let `F_r(s,x)` be minimum import needed to reach thermal
stock `s` and battery inventory `x` before any report. Let `V_r(q,s,x)`
be the optimum after silence, with both futures still supported until
their forcing separates. Let `C_r(s,x)` denote the accepted optimum
when cold is known. For an interior channel the exact expectation is

```text
min over (s,x) of F_r(s,x) + (1-w) V_r(q,s,x) + w C_r(s,x).
```

The first term carries one common prefix and the same state into both
reports. Positive-weight continuations must be feasible at that state.
At `q=1/2` there is no cold report and its continuation is omitted.
At `q=0` silence means warm with certainty and uses the singleton
warm continuation. At hour 24 the source forcing identifies the
future before dispatch, so the earlier forecasting channel contributes
no further value. At 2 kW the cold branch is infeasible even with
perfect disclosure. All channels therefore fail unconditional
support in that grid case.

The new computation pushes the accepted quarter-hour import law
forward from the initial stock atom. The existing backward inventory
transform can be used with its change variable reversed: a forward
move from `x` to `y) costs `g(y-x)`, while the transform evaluates the
prior at `x=y+(x-y)`. Replace each interval of battery change with
its negative and negate the associated slope. Move forward over
thermal edges, keeping the lower envelope at each target state. The
lattice uses the transposed transition costs. The continuous arm
compares all closed support intersections, including isolated
inventory points. On an affine intersection a minimum is attained
at an endpoint. These steps prove the optimum by Bellman induction
and give an attaining fork inventory.

The audit rebuilds every forward layer using polygon vertices and an
independent lattice recurrence. It enumerates support endpoints for
the final minimization and checks the perfect/no-alert boundaries
against the earlier certificates. The suffix proofs are reused in
place. The reported witness is the carried fork inventory, with
attainment supplied by the recurrences and the accepted tails.
The study concerns exact expected imports on the exposed synthetic
tree. Forecast calibration, continuous thermal dynamics and operating
authority remain separate.
