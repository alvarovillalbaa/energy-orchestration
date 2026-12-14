# Coupled thermal/site-bus dispatch

Last updated: 2026-11-16

This EN-03 successor completes the computational EN-04 → EN-05 → EN-03 path.
It consumes the exact caller-registered whole EN-05 exchange file, matches
setpoints to their complete independently checked thermal responses, and adds
their electrical demand to a site-bus simulation. No sibling package is imported.

[Protocol](protocol.json) fixes 3 alternative thermal forcings × 2 grid limits
(4 and 2 kW) × 2 matched thermal programs: 12 rows and 2,304 quarter-hour slots.
Both programs use the same base load, PV, wind, tariffs, battery, objective and
planner. All invented inputs are known at start: this is a **scheduled-input/
oracle comparison**, not empirical forecasting or uncertain-weather deployment.
The CLI requires an explicit logical selection time before the offer deadline;
that replay clock is not current-calendar authorization to operate anything.

The backward finite-state planner retains the original 2 kWh/9-state battery,
3 kW power limit, .9 charge/discharge efficiencies and site-bus objective. It
enforces exact final 1 kWh inventory. One 192-step episode carries state across
midnight without a reset. The original independent bus validator checks every
action; the energy/cost ledger retains every unserved load and failed row.

Each producer hourly electrical demand is held over four quarter-hours, so
their energies sum to the exact hourly energy. **No intermediate thermal
temperature or comfort measurement is invented.** Dispatched command IDs and
the applicable hour remain visible. The thermal response is conditional on
receiving its full requested electricity. Any bus shortfall withholds the
thermal-service claim from that point; nominal endpoint temperatures remain
explicitly hypothetical, with no fabricated partial-power response.

Peak reduction is compared only when both paired 48-hour rows meet thermal,
full-load and both terminal-inventory gates. Rebound, full-horizon electrical
energy, cost, service failures and coarse grid-cap feasibility stay separate.
Neither a benefit nor success is guaranteed by the protocol; failed rows stay
in the denominator. The three alternative forcings do not support population
confidence intervals or independent physical-unit counts.

From this repository in an existing compatible environment:

```sh
PYTHONPATH=src:successors/thermal-dispatch-exchange-v1 python3 -m unittest discover -s successors/thermal-dispatch-exchange-v1/tests -q
PYTHONPATH=src:successors/thermal-dispatch-exchange-v1 python3 successors/thermal-dispatch-exchange-v1/dispatch.py --offers OFFERS.json --expected-sha256 RAW_SHA256_FROM_OFFER_ARTIFACT --decision-time 2026-01-01T00:00:00Z --out successors/thermal-dispatch-exchange-v1/results/comparison.json
PYTHONPATH=src:../research-contracts/src:successors/thermal-dispatch-exchange-v1 python3 successors/thermal-dispatch-exchange-v1/assess.py --producer PRODUCER.json --offers OFFERS.json --comparison successors/thermal-dispatch-exchange-v1/results/comparison.json
```

The CLI requires reviewed source/protocol freeze and refuses existing outputs.
It emits an FND-01 0.1 artifact sidecar. `assess.py` verifies raw-byte/parent
bindings, FND envelopes, independent Decimal bus/battery conservation, complete
state/setpoint continuity and deterministic dispatch replay without rewriting
first outputs. `--out NEW.json` may retain a new verification record. No source
export, dependency install, external provider, production action or license
grant occurs.

Current original source bytes and their separate historical archive are pinned;
the original release documents terminal-newline normalization. Loaded successor
source drift is refused. File hashes do not authenticate Python bytecode/import
state, storage owners or physical inputs. Model/parameter discrepancy, actual
forecast error, calibrated storage and real equipment response remain unresolved.
The failed thermal surrogate and all original study outcomes remain unchanged.

The retained [first comparison](results/comparison.json) completes 12/12 rows.
Only 6/12 satisfy full coupled service: both arms at 4 kW in each forcing.
All six 2 kW rows retain unserved electricity and withhold the thermal-service
claim. For the three eligible 4 kW pairs:

| Forcing | Event grid peak reduction, kW | 24h grid rebound change, kWh | 48h grid import change, treatment−baseline kWh |
| --- | ---: | ---: | ---: |
| Mild | 0.184696 | +1.290376 | +0.312627 |
| Cold | 0.000000 | +2.636940 | +0.074073 |
| Warm | 0.519687 | +0.676228 | +0.504886 |

Thermal event relief therefore does not imply a grid peak reduction in every
case or a whole-horizon energy saving. All three valid pairs import more
electricity. These exact finite-case effects have no population confidence
interpretation. The [independent verification](results/verification.json)
checks all 2,304 bus slots and exact replay; the
[network-denied repeat](results/network-denied-verification.json) preserves the
same findings without source copying. The [owner receipt](../../docs/results/2026/11-16/thermal-dispatch-exchange-v1-verification.json)
binds inputs, source and all first results. The broader research goal remains
open, including measured plant dynamics and empirical storage/forecast evidence.
Thermal trajectories are selected before battery dispatch; optimality applies
only to the fixed-profile battery lattice and the declared objective.

The registered cost secondary is mixed. Reductions are baseline minus treatment:

| Forcing | Original site objective reduction | Hypothetical net grid bill reduction, EUR |
| --- | ---: | ---: |
| Mild | +0.139331 | +0.068942 |
| Cold | +0.029712 | +0.160435 |
| Warm | −0.104354 | −0.134521 |

The objective includes throughput, curtailment and unmet-service proxy weights;
the net bill uses the declared invented import/export tariff. Cost, grid imports
and equipment energy remain separate outcomes. The
[secondary arithmetic record](../../docs/results/2026/11-16/thermal-dispatch-exchange-v1-cost-secondary.json)
derives these values from the unchanged first ledger.
