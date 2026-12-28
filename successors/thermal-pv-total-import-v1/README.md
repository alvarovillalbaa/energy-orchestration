# Exact minimum total grid import over the two-day thermal PV paths

The [previous comparison](../thermal-pv-grid-charge-energy-v1/README.md)
minimized grid charging and used direct grid service first whenever
net load was positive. Reuse its caps and the ordered 10-second
generation input. Allow discharge to displace grid service at
positive net load and minimize all AC import with perfect foresight.
The cap called `surplus_minimum` is the cap value inherited from the
local-surplus-only study. Grid charging remains feasible here at
that cap, subject to the same converter and feeder limits.
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

For each slot, let `f` be the maximum renewable charge in stored
units or the negative mandatory discharge after direct grid service
up to the cap. The battery may buy up to `u` additional stored units
or discharge up to `d` stored units to reduce direct import. At net
generation `d=0`. At net consumption, the total discharge still
respects the converter and cannot exceed load. Maximum local charging
can always be used up to capacity because future minimum import is
nonincreasing in stock. Any simultaneous purchase and discharge at
positive net load can be reduced equally in stored units, decreasing
AC import and leaving stock unchanged.

The exact backward continuation on feasible stock `s >= r` has the
form `K + (c-v) max(0,A-s) + v max(0,B-s)` with
`r <= A <= B <= capacity`. Here `c=1/eta_charge` is the AC
purchase cost per stored unit and `v=eta_discharge` is the value
of discharging a stored unit to avoid direct grid service.
The terminal floor starts with `r=A=B`. Evaluate the slot by taking
the free increment first, clipping at capacity. For stock below
the next reserve, the minimum purchase is the deficit to that
reserve. Buying more cannot improve the objective because future
marginal savings are at most `c`. With stock above the reserve,
discharge only the amount above `B`, within the slot's bound.
Above `B` the next value is constant. Below `B` its marginal
stock value is at least `v`, so keeping the stock is optimal.

Before clipping, translate `A` by `-f`, translate `B` by
`d-f` and subtract `v*d` from `K`. Add direct import to
the value. Clip both hinges to the storage domain and add the
excess of any upper hinge to the constant with its own weight.
The feasible opening reserve is `max(0,r_next-f-u)`.
The end-floor extension below `r_next` has slope `-c`, which
gives the correct charge cost at every newly feasible state.
The forward witness checks the physical limits and exact AC and
stock accounting. The audit independently propagates the cost
at full stock using scalar continuation values.

```sh
python3.12 -B run_total_import.py seal
python3.12 -B run_total_import.py capture --freeze-sha256 FREEZE
python3.11 -B run_total_import.py replay --freeze-sha256 FREEZE --study-sha256 CAPTURE
python3.12 -B audit_total_import.py --freeze-sha256 FREEZE --study-sha256 CAPTURE
```

Producer paths can be set with `--solar-root` and `--thermal-root`
when reproducing apart from the sibling research repositories.
