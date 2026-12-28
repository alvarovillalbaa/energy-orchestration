# How much capacity can substitute for less PV service?

Reuse the 56 admitted days and the four contiguous runs from the
[standby study](../pv-distributed-standby-v1/README.md). Keep the
same targets, 81% charge-to-deliverable efficiency and both
converter ratings. Compare the two placements of equal daily
standby energy. Instead of fixing capacity, find the smallest
deliverable capacity that serves each registered obligation.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25)

## Capacity bounds

For one day let A be the maximum prefix loss, B the maximum suffix
loss, G the least net gain, and D the greatest within-day drawdown.
The exact summary family attains each worst component, potentially
with different traces. For capacity C ≥ D and opening s ≥ A, the
largest guaranteed closing stock is min(s+G, C−B). Causal maximum
charge and mandatory discharge give this stock map. Power failure
remains a separate impossibility.

For known consecutive dates, work backward from zero closing reserve.
If the next opening requirement is r, this day's least opening is
max(A, r−G). The handoff requires C ≥ B+r, in addition to C ≥ D.
The resulting opening requirement also fits within C because D ≥ A
and B ≥ −G. Take the largest of these exact capacity requirements
over the four runs. Each run chooses its own opening stock, and its
ending stock can be depleted. No carry is assumed across missing days.

For arbitrary order with repetitions over up to H days, the required
opening reserve obeys R₀=0 and Rₖ=max(A*, Rₖ₋₁−Gmin), where A* is
the largest A and Gmin the smallest G among the admitted profiles.
The exact capacity is max(D*, B*+Rₕ₋₁). All ordered sequences can
include any admitted day, so different days can force the two sides
of a handoff. When Gmin is negative the reserve grows linearly
after the first day. It is possible to cover a finite horizon by
supplying more initial stock. Every finite capacity fails some
longer horizon. If all G are nonnegative, [A*, C] is invariant once
C ≥ max(D*, B*+A*). This is the exact indefinite capacity condition.

The study compares these capacity requirements at the original
commitments and on a grid of reductions. It also identifies the
smallest reduction that makes indefinite service possible with any
finite capacity. All earlier fixed-capacity minimum reductions and
their predecessors are checked against the same 346.5 Wh.

## Reproduction and applicability

The input lock binds the actual source read set, including the
EN-01 TalTech projection, the accepted EN-03 results and inherited
stock calculation. The independent audit reconstructs the per-block
increments directly from those observations. It composes them
backward across the known chronology and tests the finite and
indefinite arbitrary-order minima at the boundary and one energy
tick below. Capacity and reserve units remain exact.

    python3 -B -m unittest discover -s tests
    python3 -B run.py seal
    python3 -B run.py capture --freeze-sha256 FREEZE
    python3 -B run.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
    python3 -B audit.py --freeze-sha256 FREEZE --study-sha256 STUDY

Seal and capture apply only to a fresh version. Replay and audit
are read-only. The capacity is stock deliverable on the model's
AC boundary. Field measurements of losses, initial stock,
new days, and plant response remain open.
