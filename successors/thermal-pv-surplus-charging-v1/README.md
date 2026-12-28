# Site import and battery sizing with surplus-only charging

Reuse the three verified thermal paths and all 75 adjacent two-day
windows crossed with three authored heating scenarios. Retain the
10-second order of the TalTech AC solar samples and the modeled
nonthermal net load. Grid service is available up to a constant cap.
Battery charging draws only from wind and PV surplus left after
local loads. A modeled 3 kW converter and 90% efficiency each way
apply throughout. [TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

For net load n and grid cap g, the available battery increment
is charge efficiency times the smaller of converter limit and
local surplus when n is negative. For nonnegative n the increment
is minus mandatory discharge, divided by discharge efficiency.
The discharge quantity is max(0, n − g). Both branches multiply
by the 10-second step in hours. A mandatory discharge above 3 kW
fails. Unused surplus can be curtailed. Each feasible greedy step
maximizes stock, which proves full service and the terminal floor
whenever the whole pass succeeds.

For the exact minimum import, use a 2 kWh battery and opening stock
and terminal floor both equal to 1 kWh. The origin of this opening
stock is outside the window. Starting at the nonnegative power floor,
solve the continuous import bound across breakpoints where a positive
net load reaches the cap. A tight stock interval with strictly
positive left slope excludes lower caps. The auditor recomputes
backward reserve and checks the lower certificate.

At the two inherited baseline-derived caps, grow the battery
and opening stock as necessary while requiring the terminal floor
to equal opening. With a negative total increment, any opening
stock loses energy even without capacity clipping. With a positive
total and adequate converter power, the largest starting deficit,
drawdown and terminal suffix deficit determine the least capacity.
For the fixed scenario cap, combine these bounds across all dates.

The historic PV enters a modeled site with authored wind and loads.
The comparison assumes a local charging rule and fixed initial stock.
Actual grid agreements, installed converter behavior and field
validation are outside this model.

Use `python3.12 -B run_surplus.py seal`, then `capture
--freeze-sha256 PIN` once. Use `replay --freeze-sha256 PIN
--study-sha256 HASH` and `audit_surplus.py` with both pins.
