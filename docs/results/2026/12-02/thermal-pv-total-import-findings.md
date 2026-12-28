# Minimum total grid import at three thermal PV feeder caps

On the **675 modeled two-day paths**, the midpoint cap reduces
minimum total import on every path compared with its assisted
minimum. The paired reduction is **0.106–0.650 kWh**, with a
median of **0.115 kWh**. Under the earlier grid-first priority
the midpoint had raised total import on 253 paths. Optimizing
total import reduces it on all 253 of those paths as well.
[Grid-first comparison](../11-28/thermal-pv-grid-charge-energy-findings.md) ·
[TalTech solar data](https://data.taltech.ee/records/6hayh-x0h25)

| Cap on each path | Median minimum import (kWh AC) | Median paired reduction from assisted minimum (kWh AC) | Median reduction from grid-first at the same cap (kWh AC) | Paths with a same-cap reduction |
| --- | ---: | ---: | ---: | ---: |
| Assisted minimum | 57.681 | 0 | 2.700 | 593 |
| Midpoint | 57.548 | 0.115 | 3.034 | 604 |
| Inherited local-surplus minimum | 57.450 | 0.211 | 3.201 | 611 |

The attaining dispatch also reproduces the previous minimum
grid charging at every cap. In all **2,025 comparisons** it
finishes at the same 1 kWh with which it starts. Within each
path, the battery captures exactly the same local surplus in
all three cap arms. These are exact ledger comparisons.
[Complete import and battery flows](../../../../successors/thermal-pv-total-import-v1/results/study.json)

With equal opening and closing stock, import is positive net
load minus 81% of local AC energy sent to the battery plus 19% of AC grid
energy used for charging. The 81% is the product of the two
90% conversion efficiencies. Local charge stays constant across
the three caps on each path, so the entire cap-relaxation benefit
equals **19% of the avoided grid charging**. At a fixed cap,
allowing battery discharge to displace direct grid service is a
separate effect. The saved import reaches **7.828 kWh** at the
midpoint, without extra grid charging.

The value calculation and attaining schedule keep the 2 kWh
capacity, 3 kW converter, ten-second limits and thermal service.
The results give a perfect-foresight bound with measured solar
input, authored wind and site loads, and scenario-dependent
thermal demand. Feeder response, tariffs and causal scheduling
remain open.
[Method](../../../../successors/thermal-pv-total-import-v1/README.md) ·
[Verification](thermal-pv-total-import-verification.json)

## Replay from the owner repository

```sh
study=successors/thermal-pv-total-import-v1
freeze=39a17d26c465f8d0bd02588d6a1de35ca83ef419fa8a191668131107b5bc2903
capture=8983c458ebb718b4ca8ae1f9c14859c433265afd38ba93a4a8b1a7754602c4b2
python3.11 -B "$study/run_total_import.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/audit_total_import.py" --freeze-sha256 "$freeze" --study-sha256 "$capture"
```
