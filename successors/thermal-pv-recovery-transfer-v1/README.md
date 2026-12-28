# Site electrical sizing after thermal recovery reshaping

How do the two exact EN-05 24-hour recovery schedules change EN-03's
minimum grid and battery requirements relative to the archived treatment?
Each variant inherits the original first 20 hours, uses its published
exact recovery commands through hour 43 and follows the hourly
baseline through the end of hour 47.

Cross three authored thermal scenarios with all 75 inherited
adjacent TalTech summer date pairs. Retain the order of 10-second AC
solar samples, the quarter-hour nonthermal net load, the 3 kW battery
converter and the 90% efficiency in each direction. The resulting
site is a modeled pairing with measured solar input.

1. At 2 kWh capacity and 1 kWh opening and terminal floor, minimize
   the constant import limit from a nonnegative floor. Record an exact
   lower certificate and whether its interval ends by recovery start.
2. At the two inherited baseline caps, find the least nameplate with
   at least 1 kWh opening stock and a terminal floor equal to opening.
   Preserve failures of the power and net-energy tests. At the fixed
   scenario cap also find one battery and opening stock for all 75 pairs.
3. Verify every grid cap with a reverse reserve pass and lower bound,
   and reproduce every battery bound with independent reverse sums.

A battery can carry at most its nameplate into any interval. Starting
from any given stock, holding the import cap and using the maximum
surplus allowed by the converter gives the largest reachable end stock
on each step. Feasibility thus needs a full forward pass or an
equivalent reverse pass. A necessary interval whose energy is exactly
tight with positive left slope proves that a smaller cap fails.
For a fixed cap, the largest prefix deficit, worst drawdown and terminal
suffix deficit give the opening and battery constraints.

Seal with `python3 -B run_transfer.py seal` from this directory. Use
`capture --freeze-sha256 PIN` once. Use `replay --freeze-sha256 PIN
--study-sha256 HASH` and `python3 -B audit_transfer.py --freeze-sha256
PIN --study-sha256 HASH` for verification. By default the two
producer repositories are sibling directories of the site repository.

The runs estimate deterministic requirements for the pinned paths.
Measured heat, civil or building operating authority, and installed
grid or battery performance are outside the scope of this pairing.
