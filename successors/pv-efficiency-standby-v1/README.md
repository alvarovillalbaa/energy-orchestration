# Conversion efficiency and standby at fixed deliverable stock

Hold the 56 admitted TalTech days, original commitments,
346.5 Wh of deliverable stock and both converter ratings fixed.
Find the continuous combinations of conversion efficiency and
standby power that meet service. Compare the four observed
contiguous runs with the requirement to serve any number and order
of repetitions of the admitted days. Keep the inherited five-minute
mean-only and mean-with-extrema information sets.
[Parent storage proof](../pv-standby-capacity-v1/README.md) ·
[TalTech generation observations](https://data.taltech.ee/records/6hayh-x0h25)

At each ten-second slot, maximum permitted AC charge is `a` and
required AC discharge is `d`. Deliverable stock changes by
`eta*a - d - s` in power units, where `eta` is conversion
efficiency and `s` is constant standby. Each candidate violating
stock or net replenishment produces an attainable interval with
totals `A,D,T` and a linear requirement
`eta*A - D - s*T + C >= 0`. Here `T` counts slots and `C`
is capacity in matching power-slot units, or zero for daily
net replenishment. With insufficient converter discharge, the
commitment has no feasible point.

The inherited extreme multiset minimizes concave sums of
increments within each summary block. Its negative increments
can sit at either edge of the block. A drawdown spans either
these negative increments in one block or a suffix, whole blocks
and a prefix. Concatenating whole observed runs gives the exact
chronological constraints. Repeated arbitrary order also
requires nonnegative daily gains and enough capacity for the
largest suffix loss followed by the largest prefix loss. In
this latter witness the two partial days can belong to distinct
copies of the same profile.

Start with a closed efficiency-and-standby rectangle. Clip it
by an exact constraint whenever a vertex fails. Each constraint
is necessary over the entire rectangle because the selected
windows remain attainable. Once every remaining vertex passes,
the entire polygon is feasible by convexity. The independent
audit reconstructs each witness from the measured block
summaries and checks all surviving vertices by forward stock
settlement and backward reserves.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_frontier.py replay --freeze-sha256 <pin>
python3.12 -B audit_frontier.py --freeze-sha256 <pin>
```

The model holds deliverable stock capacity fixed as efficiency
changes. The admitted summary values are retrospective. The
analysis supplies initial stock, breaks at omitted dates and
leaves measured converter losses, operating control, aging and
generalization beyond this installation open.
