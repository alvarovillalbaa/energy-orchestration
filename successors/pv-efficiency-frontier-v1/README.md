# PV schedule comparison across continuous storage efficiency

Keep the preceding-block mean and the loss-balanced schedule from
the accepted [equal-energy study](../pv-matched-service-v1/README.md).
Use the exact retrospective energy match on each of its 57 complete
days. Keep the 2,100 W and 4,620 W AC limits per direction and the
original 346.5 Wh of deliverable capacity, from 385 Wh of internal
capacity at the original 90% discharge efficiency. Start empty and
value each delivered Wh equally. The schedules, capacity available
to the AC bus and generation tape stay fixed as the AC round-trip
factor varies continuously from 0.81 to 0.96. The upper endpoint
covers the numeric range of the recent three-cell LG M50 terminal
measurements. This defines a sensitivity axis. A measured converter
and pack efficiency would require a separate study.
[Measured PV inputs](https://data.taltech.ee/records/6hayh-x0h25) ·
[LG M50 terminal measurements](../../../storage-density/successors/m50-energy-recovery-v1/README.md)

## Continuous certificate

Direct delivery in a bin is the lesser of generation and the request.
Its sum is fixed. Let `U` be cumulative delivery from stock and
`V=U+S` include the deliverable stock. A chargeable surplus `q` gives
`U'=U` and `V'=min(U+C, V+rho*q)`. A serviceable deficit `d` gives
`U'=min(U+d,V)` and `V'=V`. Here `q` and `d` already include the
respective converter limits. These recurrences are attained by the
parent's local dispatch rule. Empty initial stock gives `U=V=0`.

Both functions remain concave and piecewise affine in `rho`: adding
an affine term and taking minima preserve concavity. Propagate an
attaining supporting slope with each exact evaluated value. A
separate implementation of the stock rule checks the evaluated
service. Each curve lies above its chord and below both endpoint
tangents on a segment. Subtract opposite-arm bounds, and evaluate
the ends and the tangent intersection to enclose the difference for
the entire segment. Day sums use directed rounding to billionths of
one Wh. Bisect only unresolved segments, within the frozen limits.

A positive difference favors the frozen loss-balanced shape.
Retain segments of both signs and any unresolved strips. Both arms
keep the same daily scheduled energy. Results concern fixed schedules
from previously exposed inverter measurements and a modeled store.
They leave online equal-energy scheduling, night carry, converter
behavior and field response open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
