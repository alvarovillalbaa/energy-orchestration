# How compact PV summaries affect service with storage carryover

Keep the [EN-01 exchange](../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md)
and the [EN-03 daily comparison](../pv-compact-cyclic-service-v1/README.md).
The battery retains 0%, 50%, 75%, 90% or 100% of its closing stock
between service windows. Compare the archived runs, which break at
missing dates, and indefinite operation under every ordering of the
83 admitted profiles. In each arm one target fraction applies to every
quarter and date. The initial energy can be chosen once per observed
run, or once before arbitrary repetition.

For each quarter, use the inherited extremal inventories. The
increment as a function of generation is concave. It has slope 1
before meeting demand, 0.81 up to the charge cap and zero beyond it.
Spreading each band's integer values to the feasible endpoints
minimizes the sum of increments and maximizes the sum of deficits.
Arbitrary native order can put the negative increments at either
edge or in one contiguous interval. These are attainable extremes.

For each full service window use maximum prefix deficit `A`,
maximum suffix deficit `B`, maximum contiguous drawdown `D` and
minimum total gain `G`. A store of capacity `C` must meet
`C >= D` and start at or above `A`. Its minimum feasible closing
stock from opening `x` is `min(x+G,C-B)`. Trace independence between
quarters and days makes the successive worst closings attainable.
For a finite run, propagate the next day's required opening
backward. For arbitrary days, `A*` is the largest prefix deficit.
Retention `r` requires `r(C-B) >= A*` and `r(A*+G) >= A*` for
every day. The first condition excludes a direct adverse day pair.
If the second fails and `r>0`, repetitions of that day followed by
a day attaining `A*` eventually exhaust even a full initial stock.

The audit independently enumerates all within-day boundary-quarter
pairs and uses a forward affine lower envelope on the opening
stock for each observed run. Retention covers the unmodeled interval
from the end of one service window to the opening of the next.
Measurement access timing, real battery behavior, site transfer
and calibrated losses remain open. [TalTech dataset](https://data.taltech.ee/records/6hayh-x0h25)

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_carryover.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_carryover.py --freeze-sha256 <pin> --study-sha256 <pin>
```
