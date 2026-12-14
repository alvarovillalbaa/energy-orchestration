# Timing margin for the fixed TalTech recharge comparison

At **4.0600 V per cell**, the modeled 83-string recharge admits independent
start shifts of **±1.1 ms per trace**, throughout allowances of 148–150 mAh
and terminal targets from the base requirement through the full 1 W reserve.
The next 0.1 ms grid radius, ±1.2 ms, is excluded at every point in that range.

At **4.0760 V per cell**, the stricter corner of 148 mAh with reserve admits
±1.8 ms. The looser corner of 150 mAh with base power admits ±15.7 ms and
excludes ±15.8 ms. The ±15.7 ms witness also clears the reserve at 922.2671 W
or more at the pack terminal. Its fixed correction qualifies throughout
**148.752743–150 mAh** at all tested power requirements. The lower endpoint is
rounded up from the witness and marks a sufficient allowance.

The comparison binds the same TalTech power, 83 two-cell strings and 54.302 Wh
AC-deliverable stock requirement. The consumer read four producer witnesses
from pinned JSON and recomputed each voltage cap, quarter-current mismatch,
minimum-power enclosure and fixed correction interval. The continuous ranges
follow from feasibility at a tighter corner and exclusion at a looser corner.

The numerical radii use archived recharge traces and one fixed correction
per selected nominal pair. Clock uncertainty, true charge alignment, and
simultaneous pack recharge on the TalTech duty cycle remain unmeasured.

[Storage archive bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-offset-jitter-findings.md) ·
[Consumer method](../../../../successors/solar-hakadi-offset-jitter-v1/README.md) ·
[Results](../../../../successors/solar-hakadi-offset-jitter-v1/results/study.json) ·
[Verification](solar-hakadi-offset-jitter-verification.json)
