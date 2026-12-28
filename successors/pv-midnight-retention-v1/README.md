# Fractional midnight loss in the TalTech PV storage model

Retain the [efficiency and standby study](../pv-efficiency-standby-v1/README.md)
and its 56 admitted days, both five-minute summary arms,
both converter ratings, original daily commitments and
346.5 Wh of deliverable capacity. Keep standby within the
ten-second settlement. At midnight multiply the closing
stock by a declared retention factor. This sensitivity
models a proportional loss at handoff. It provides no
calibration of between-slot self-discharge.

For a day, let `A` be the maximum prefix loss, `B` the
maximum suffix loss, `G` the minimum total gain and `D`
the greatest drawdown. Use the same attainable extreme
multisets and block permutations as the parent.
Capacity `C` must be at least `D`, and an opening at
least `A` guarantees a minimum closing stock
`min(opening + G, C - B)`.

For an observed run work backward from zero closing
reserve. If the next day needs opening `R`, the preceding
day needs at least `max(A, R / retention - G)` and capacity
at least `B + R / retention`. Supply one initial stock per
observed run and break the chains at the six omitted dates.

For arbitrary repetition let `A*`, `B*` and `D*` be the
largest respective losses and `Gmin` the least daily gain.
The minimum invariant opening is `A*`. It exists exactly
when `C >= D*`, `retention * (C - B*) >= A*` and
`retention * (A* + Gmin) >= A*`. Increasing the opening
cannot repair the last inequality. When it fails the
necessary reserve grows beyond every finite capacity under
repetition of the binding daily gain followed by a day
requiring the largest prefix reserve.

For fixed retention the bounds yield attainable affine
inequalities in charge conversion efficiency. Move to the
zero of a violated inequality until all are met or the
allowed range is excluded. For fixed efficiency use the
closed-form invariant retention threshold and an exact
rational bracket for the observed recurrence. Report
minimum initial stocks at the feasible efficiency boundaries.

The [TalTech archive](https://data.taltech.ee/records/6hayh-x0h25)
supplies the PV observations. Initial stock, the loss
assumptions, the storage plant and the contracted delivery
are modeled. Measured storage losses, prospective summaries
and transfer beyond the source catalogue remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_retention.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_retention.py --freeze-sha256 <pin> --study-sha256 <pin>
```
