# Exact grid import requirements when wind can fail

The smallest common import cap across the nine zero-solar paths
rises from **3.842541 kW with nominal wind** to **4.233836 kW
with 105 minutes of complete wind loss**. The second cap also
covers full wind loss throughout the 48-hour horizon. Both caps
use the inherited 2 kWh battery, 3 kW charge and discharge
limits, 90% efficiency in each direction and 1 kWh opening and
terminal stock requirements.
[Frozen method](../../../../successors/thermal-wind-import-v1/README.md) ·
[Inherited plant parameters](../../../../successors/thermal-pv-grid-cap-v1/protocol.json)

| Complete wind loss | One continuous outage | Any placement of windless quarters |
|---|---:|---:|
| 0 min | 3.842541 kW | 3.842541 kW |
| 30 min | 4.029341 kW | 4.033827 kW |
| 45 min | 4.104489 kW | 4.115615 kW |
| 60 min | 4.190763 kW | 4.190763 kW |
| 90 min | 4.230739 kW | 4.230739 kW |
| 105 min | 4.233836 kW | 4.233836 kW |
| 48 h | 4.233836 kW | 4.233836 kW |

The greatest penalty for allowing arbitrary placement is
**11.126 W** at 45 minutes, across the three cold heating traces.
One binding outage loses wind in the quarters beginning at
06:00, 06:15 and 06:45 in the model horizon. At 60 and 75
minutes the common caps agree, while placement still increases
the mild and warm cap by 2.991 and 3.757 W, respectively.

The original heating command and the two 24-hour recovery
replacements have the same minimum cap within each heating
scenario at every tested budget. All 288 lower certificates
bind on internal battery stock. Even the latest binding
interval ends at hour 14, before the recovery paths diverge
at hour 20. Under complete wind loss, the cold, mild and
warm minima are 4.233836, 3.066632 and 2.562990 kW.
[Exact results and outage witnesses](../../../../successors/thermal-wind-import-v1/results/study.json)

Without solar, the 225 date rows repeat the same authored
wind and electricity demand within each heating scenario
and command path. The nine distinct traces determine the
cap comparison. The repeated date rows retain their inherited
cap settings, and the inverse reproduces all 64,800 fixed-cap
classifications across 675 roles, three caps, 16 budgets and
two outage families.
[Fixed-cap study](thermal-wind-outage-findings.md)

The three-owner source replay reproduced the original bytes.
The independent audit rebuilt the paths and verified 288 sharp
lower certificates, 23,688 contiguous windows and 815,616
backward states for arbitrary outages. The first audit stopped at
a module-name collision. The versioned launcher loaded the
original audit by its pinned path, and the isolated proof passed.
[First audit failure](../../../../successors/thermal-wind-import-v1.0.1/first-audit-failure.json) ·
[Verification](thermal-wind-import-verification.json)

The guarantees apply to fixed demand, authored wind when
available, current supply observations and grid charging.
Outage probabilities, correlation with heating demand and
field performance remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_wind_import_export.py \
  --freeze-sha256 09a549d0f07ee8096a24b637ee7b91a31bb34d8998bde16809311f7aa402ef6b \
  --study-sha256 58ca249e3e52b95bc5a8743a8daf471e29916057e50067f9e04e351ac7d70b6f \
  --audit-freeze-sha256 947ccf7b1d2067a6edd2dee53f22a688d2ab1e864448cf1f65bb982483fc0769 \
  --replay-python python3.11 --audit-python python3.12
```
