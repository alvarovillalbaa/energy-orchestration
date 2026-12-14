# Import capacity for whole thermal offers with recorded solar profiles

For every adjacent pair of complete [TalTech solar dates](https://data.taltech.ee/records/6hayh-x0h25),
combine the quarter means from the [EN-01 exchange](../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md)
with the complete [EN-05 thermal offers](../../../demand-flexibility/successors/thermal-offer-exchange-v1/README.md).
The [original site comparison](../thermal-dispatch-exchange-v1/README.md)
supplies the matched total demand and synthetic wind paths. Each
thermal forcing remains a separate scenario over the same solar
dates. The final quarter in each source day has zero guaranteed PV.
Supply every quarter's mean demand and retain at least 1 kWh in
the 2 kWh battery at the end. The no-battery case uses the same
net load. The original lattice and matched thermal offers remain
frozen.

For a candidate cap G and net demand n, running on as much
available grid and renewable supply as needed maximizes the
reachable battery stock. A deficit n−G requires battery discharge
and must fit the discharge-power limit. A surplus G−n can charge
the battery subject to its rate and remaining capacity. The
controller may curtail unused supply. The resulting energy
increment is continuous, nondecreasing and piecewise affine
as a function of G. Its breakpoints are n and n plus the
charge-power limit.

At each step the maximal reachable stock is the lesser of the
initial stock plus the cumulative increments and the battery
capacity plus any suffix of those increments after a saturation
point. Each of these supplies a necessary affine inequality on a
power interval between consecutive breakpoints. Find the containing
interval by monotone search. At a failing cap raise it to the zero
of the active failing inequality until it passes. The last active
inequality proves that every smaller cap fails.

The audit works backward from the final stock floor. It reconstructs
the minimum stock required before each quarter and verifies the
active certificate independently. These are exact caps for the
quarter-average model. Physical site limits, true thermal demand,
sub-quarter power and operation remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_grid_cap.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_grid_cap.py --freeze-sha256 <pin> --study-sha256 <pin>
```
