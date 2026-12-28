# Joint EV charging and PV battery peak minimization

Use the [EN-05 charging records](../../../demand-flexibility/successors/causal-ev-shift-v1/README.md)
and the [EN-03 fixed-schedule comparison](../metered-ev-battery-v1/README.md)
with the same metered hour labels, eligible days, inferred EV windows
and delivered AC energy. A battery starts empty each day and charges
from surplus after EV demand. The earlier exact bounds for recorded and
clock-shifted charging provide feasible comparators.
[Open Power System Data household release](https://data.open-power-system-data.org/household_data/2020-04-15)

For fixed peak `p`, non-EV net demand `b` and chosen EV energy `e`
in a one-hour bin, reject `b+e-p>R` for the battery power limit `R`.
The greatest possible stock increment is
`d(e) = η min(R, max(0,-b-e)) - max(0,b+e-p)/η`.
Clipping to capacity preserves dominance by larger incoming stock.
The increment is affine between the points at net demand `-R`, zero,
and `p`. Charging and required discharge occupy disjoint regions.

Within a session, let `F(v)` be the largest stock attainable after
serving EV energy `v`. At the next hour, use `F(v)+d(e)` subject to
`v+e=w`, keep nonnegative results and cap at battery capacity. On each
pair of affine pieces this maximum occurs at an edge, because the
intersection with `v+e=w` is a line segment with affine objective.
The upper envelope of the resulting finite set of edge branches is
exact. At a session's deadline, evaluate the frontier at its energy
obligation. The next disjoint session needs only the largest feasible
arriving stock. Back-substitution yields a feasible schedule.

As a check, start backwards with required end stock zero. At a given
EV choice the least preceding stock is `max(0, need_after - d(e))`,
and a requirement above capacity is impossible. The complement of
this requirement relative to capacity follows the same clipped-increment
recursion in reverse hour order. The reverse result must admit
initial stock zero exactly when the forward method is feasible.
The final bracket contains the continuous optimum. Power is continuous
inside each modeled hour and the search tolerance is one watt.

See the [frozen protocol](protocol.json) and
[verification receipt](../../docs/results/2026/11-25/metered-joint-ev-storage-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 SHA256
```
