# Wind-outage length and placement at fixed grid caps

With zero solar, the higher local-surplus grid cap guarantees all
**675 thermal site paths** through **90 minutes without wind** at
any placement of the six affected quarters. At 105 minutes, 672
paths remain guaranteed. The cap supports 619 paths for the full
48 hours without wind. The comparison allows grid charging in
every arm and retains the original load paths.
[Frozen method](../../../../successors/thermal-wind-outage-v1/README.md) ·
[Inherited cap and wind-floor comparison](thermal-pv-wind-floor-findings.md)

| Total time without wind | Midpoint, one block | Midpoint, any placement | Local-surplus cap, either family |
|---|---:|---:|---:|
| 0 min | 675 | 675 | 675 |
| 15 min | 663 | 663 | 675 |
| 30 min | 579 | 577 | 675 |
| 45 min | 354 | 342 | 675 |
| 60 min | 208 | 208 | 675 |
| 90 min | 83 | 83 | 675 |
| 105 min | 75 | 75 | 672 |
| 120 min | 72 | 72 | 672 |
| 48 h | 72 | 72 | 619 |

At the midpoint cap, allowing each outage quarter to occur anywhere
reduces the exact guarantee by 15 minutes on 14 paths, all under the
cold heating profile. The 30- and 45-minute rows show the effect.
For example, one cold path at about 4.1113 kW tolerates any
45-minute contiguous outage. It fails when the quarters beginning
6 h, 6 h 15 min and 6 h 45 min into the horizon lose wind.
At the local-surplus cap, each path has the same exact budget in
the two families. The assisted-minimum cap fails all 675 paths
even at nominal wind when solar is absent.
[Exact path budgets and failure masks](../../../../successors/thermal-wind-outage-v1/results/study.json)

The battery has 2 kWh of usable stock, 3 kW charge and discharge
limits, and 90% efficiency in either direction. It begins at
1 kWh and must finish at or above 1 kWh. At each quarter the
current-supply dispatch serves demand and preserves the maximum
permitted battery stock. Equal outage budgets count the same number
of quarters. The wind energy removed depends on which quarters fail.
[Inherited plant parameters](../../../../successors/thermal-pv-grid-cap-v1/protocol.json)

The independent backward-reserve audit checked 2,025 cap and path
combinations, 124,252 contiguous boundary windows and 1,318 explicit
counterexamples. A read-only Gitless tree preserved the EN-01,
EN-03 and EN-05 inputs and replayed the capture byte for byte.
Thirteen native unit tests and 120 small exhaustive checks passed.
[Verification](thermal-wind-outage-verification.json)

These are deterministic guarantees on fixed loads and authored
wind. Actual outage frequency, joint weather and load uncertainty,
and field dispatch remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_wind_outage_export.py \
  --freeze-sha256 5e21c8509ba4183fcc91a3cff954941d87a2193556320297078c5fa9ae375b1b \
  --study-sha256 d80b0f0db2b033b661e1b43d1fedbfb0812b7c59dc67d3470e67bb95875268cd \
  --replay-python python3.11 --audit-python python3.12
```
