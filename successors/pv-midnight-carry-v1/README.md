# PV inventory at observed midnight boundaries

Extend the earlier [efficiency frontier](../pv-efficiency-frontier-v1/README.md)
by recovering the 00:00 five-minute request and generation where the
source contains all 30 ten-second means before and after midnight.
Use 30 June only as possible history. Take all accepted windows on the
62 July and August dates. Keep the preceding-mean and loss-balanced
equal-energy levels on every old block, including the existing
partial-day chains. On each added block both schedules request the
preceding mean. The two compared schedules still ask for equal energy
on each date. [TalTech archive](https://data.taltech.ee/records/6hayh-x0h25)

Give both policies this same expanded tape. The daily-reset policy
starts empty at each segment. The carry policy passes actual end
inventory to the next segment only when its first block begins
exactly when the preceding segment ends. Both begin empty at the
start of the archive and after an unsupported window. Stock is
deliverable AC energy. Preserve 346.5 Wh of usable capacity and
the 2,100 W and 4,620 W converter limits in each direction.

Starting with more inventory can improve service by at most that
extra opening stock within a segment. Over the full tape, the
total gain is bounded above by the sum of inventory discarded by the
daily-reset policy at the continuous boundaries. To see this, track
cumulative service and cumulative service plus stock. Both differences
between carry and reset lie between zero and the discarded-stock
budget. Their dispatch updates are monotone and commute with adding
the same constant to both states. At midnight, preserving carry
stock adds at most the reset policy's discarded stock to the bound.
When both policies reset, the potential difference becomes the
cumulative service difference.

Sweep the same five efficiency anchors and certify schedule ordering
between them by the earlier chord and tangent method. Reset maps
service-plus-stock to service, so the absolute state functions remain
concave in efficiency. For piecewise calculations, pass the end stock
and the difference between the two supporting slopes through the
admitted midnight links. Verify each point with the separate direct
stock recursion. Retain date-level service and boundary inventory.

This is a modeled comparison on one inverter archive. The equal-energy
loss-balanced shape uses a retrospective multiplier. The dispatch
assumes ideal local availability of the ten-second means and no
standing loss. Actual overnight parasitic loads and battery behavior
are separate measurements.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
