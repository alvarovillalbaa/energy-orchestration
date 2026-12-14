# Preparing the battery at the same grid cap

The [battery sizing study](../thermal-pv-battery-sizing-v1/README.md)
supplies the minimum opening stock and capacity for each treatment at
its matched baseline cap. It also supplies a common design under each
fixed heating-scenario cap. Use those exact designs. Prepend the prior
complete TalTech solar date where available. That day repeats the first
day's authored baseline demand and wind. Only battery stock carries
between the preparation and service periods.
[TalTech PV record](https://data.taltech.ee/records/6hayh-x0h25)

At each of the 97 quarter boundaries on the preparation day, start with
1 kWh and serve the remaining preparation quarters. Midnight is a valid
start if the target is already 1 kWh. Retain each start separately, since
a longer lead may also add demand that exceeds the initial inventory.

For a given import cap, a deficit in a quarter must fit the inherited
discharge rating. All other quarters admit charging up to the inherited
rating and energy increment. Beginning with the required opening stock
at midnight, work backward from its minimum reserve. Before each slot
the minimum stock is `max(0, next_reserve - max_increment)`. A suffix
can start with 1 kWh only if its first minimum reserve is at most 1 kWh.
The largest minimum reserve within that suffix is the least preparation
capacity, subject to holding the initial 1 kWh. Take the maximum of that
value and the inherited service capacity. Record inclusive start ranges
with constant least capacity and mark infeasible ranges explicitly.

The midnight target is attainable exactly whenever the maximal terminal
stock reaches it. Initial stock is at most the target. One feasible
policy charges only enough to avoid exhausting the battery in each
deficit block, and its final stock is at most the initial stock. Convex
interpolation with maximal charging preserves the power and stock bounds
and attains the exact target. The two-day service then restores at least
that target as in the sizing study.

The audit reconstructs every prefix, drawdown and terminal inequality
forward on each preparation suffix and checks service separately. A
date pair with incomplete or unavailable preceding solar stays in the
roster. These are calculations at quarter-average resolution and the
authored preparation loads do not establish operational readiness.
