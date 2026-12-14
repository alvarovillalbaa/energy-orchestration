# Local tracking preserves more peak reductions under delayed telemetry

With the same 1 kW, 2 kWh battery, delaying supervisory reports
one hour reduces the number of 20% peak reductions from **468 to
386 of 623 days** when the battery still follows a locally measured
import ceiling. With the same delay, a fixed command based on the
last report reaches **nine days**. A command based on the previous
day's same hour reaches **67 days**. Both fixed-command variants
have a local clamp that can reduce an incompatible request.
[Public CoSSMic meter data](https://data.open-power-system-data.org/household_data/2020-04-15) ·
[Registered information boundary](../../../../successors/metered-telemetry-delay-v1/protocol.json)

| Supervisory delay | Local behavior | Days meeting the target | Lost / gained vs zero delay | Discharged energy (kWh) | Conversion losses (kWh) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 h | Track ceiling | 468 | 0 / 0 | 336.867 | 82.518 |
| 1 h | Track ceiling | 386 | 83 / 1 | 552.871 | 132.566 |
| 1 h | Clip last-report command | 9 | 459 / 0 | 200.033 | 51.177 |
| 1 h | Clip previous-day command | 67 | 401 / 0 | 362.806 | 88.245 |
| 2 h | Track ceiling | 345 | 124 / 1 | 603.561 | 144.229 |
| 2 h | Clip last-report command | 8 | 460 / 0 | 272.908 | 67.364 |
| 2 h | Clip previous-day command | 79 | 389 / 0 | 420.175 | 101.407 |

Delayed ceiling tracking increases the sum of daily peak reductions
from 107.773 kW at zero delay to 126.356 kW at one hour and
130.530 kW at two hours. Fewer days clear the fixed 20% threshold,
and modeled battery throughput and conversion losses increase.
At one hour, the previous-day forecast has higher net-load MAE than
the last-report forecast, 0.460 versus 0.346 kW, and attains more
target days. The guarded actions and their timing determine the
peak outcome on each day.
[Daily peaks, charge paths and forecast errors](../../../../successors/metered-telemetry-delay-v1/results/study.json)

## What the local interface supplies

Both interfaces get an idealized same-hour net signal at the local
device. The fixed-command clamp can reduce the magnitude of a request,
including to zero. The ceiling tracker can choose its action from the
same-hour signal. At a one-hour delay the clamp reduces requests
in 622 last-report slots and 1,633 previous-day slots. Of these,
235 and 857 respectively request a direction with zero actual
headroom. The source measures hourly averages. It leaves subhour
reversals, meter delay and real-time hardware behavior open.

The comparison retains all 27 contiguous runs, 627 complete days
and 471 unavailable site-days. Four zero-peak days remain in the
inventory paths. At zero delay the previous rule's daily peaks,
stock and target outcomes reproduce exactly. Perfect foresight
has the unchanged 529-day optimum.
[Earlier same-hour rule](../../../../successors/metered-peak-floor-v1/README.md)

An independent reader reconstructs delayed report arrival and verifies
105,336 action slots, including each local clamp and terminal-empty
charge-omission certificate. Both Python runtimes reproduce the
study and audit byte for byte.
[Independent audit](../../../../successors/metered-telemetry-delay-v1/results/audit.json) ·
[Verification](metered-telemetry-delay-verification.json)
