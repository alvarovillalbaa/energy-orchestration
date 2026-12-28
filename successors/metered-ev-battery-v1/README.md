# Daily import peaks with EV charging and a PV battery

EN-03 compares the recorded EV profile and the clock policy from
[EN-05](../../../demand-flexibility/successors/causal-ev-shift-v1/README.md),
each with and without a 2 kWh battery. The [protocol](protocol.json) pins the
producer version, result, audit, archive bodies and the EN-03 battery step.
The consumer reads EN-05 JSON and reconstructs each schedule from the meter
registers and declared service rule. Every calendar date retains its original
quality and disposition. The complete no-charge days are matched controls.

With the later-label convention, the value at hour `h` is the cumulative
register difference between labels `h-1` and `h`. Each bin is one hour, so
its kWh and average kW have equal numeric values. The signed uncontrolled
bus balance is measured grid import minus export, adjusted by the difference
between scheduled and recorded EV charging. PV and other load are held fixed.
Negative balances supply potential charging, subject to power and stock limits.
The battery starts empty each UTC day. Residual stock is recorded at close.
The threshold policy observes the exact current interval net and the previous
controlled peak. The charging schedule uses modeled EV service information
supplied at the registered release.

## Exact conditional peak

For a proposed nonnegative peak `p` and fixed uncontrolled net `q[h]`, the
smallest required bus discharge is `d[h] = max(0, q[h] - p)`. Every `d[h]` must
fit within the rate limit. With one-way efficiency `η` and rate `R`, the
available stock increment from surplus is `c[h] = η min(R, max(0, -q[h]))`.
Surplus and required discharge occur in disjoint hours. Charging greedily and
discharging only the required amount maximize the stock at each time.

Unrolling `x[h+1] = min(C, x[h] + c[h] - d[h]/η)` gives one constraint for
every contiguous interval `[a,b]`. Its total required discharge is at most
`η (U[a] + sum(c[a:b+1]))`, with `U[0] = 0` for the initial empty state and
`U[a] = C` for subsequent openings. These interval constraints, the rate
constraints and the nonnegative peak suffice to keep the greedy stock feasible.

Sort the positive raw loads of each interval in descending order. For every
prefix of length `k`, the peak must be at least its sum minus the interval
discharge budget, divided by `k`. The largest of these bounds, zero and the
rate bound is the exact minimum peak. The audit checks the binding inequality
and computes the required initial stock by walking backwards from a free
terminal state. For instance, a 1 kWh battery at unit efficiency on
`[-1,-1,2,2]` can retain only 1 kWh as the final two hours begin. The 1.5 kW
optimum requires 0.5 kWh of support in each of those hours.

The daily interaction in kW is the battery-only peak plus the shift-only peak
minus the recorded peak and the combined peak. A positive value means the
combined reduction exceeds the sum of the individual reductions. The
conditional optimum isolates the effect of each fixed EV schedule on feasible
storage dispatch under perfect foresight.

## Replay

From this directory, pass the externally recorded protocol digest from the
[owner receipt](../../docs/results/2026/11-25/metered-ev-battery-verification.json).

```sh
python3 -B -m unittest discover -s tests
python3 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

The archive is the [Open Power System Data Household Data package for 2020-04-15](https://data.open-power-system-data.org/household_data/2020-04-15),
based on CoSSMic measurements and attributed under CC BY 4.0. The counterfactual
concerns one residence, hourly resolution, modeled EV windows, ideal battery
actuation and daily empty initialization. The [findings](../../docs/results/2026/11-25/metered-ev-battery-findings.md)
report results with those limits.
