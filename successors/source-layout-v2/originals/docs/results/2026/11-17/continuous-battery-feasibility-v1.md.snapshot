# Continuous battery refinement: first findings

The previously infeasible mild 2 kW condition has a complete feasible trajectory
in the versioned continuous-inventory battery model. The thermal graph, equipment
coefficients, 48-hour forcing, 192 site intervals, power/capacity limits and
terminal stocks remain fixed. Only the battery's 0.25 kWh quantization is relaxed.
The retained witness uses 85 off-lattice quarter-boundary states out of 193.
The original finite-graph failure remains unchanged and valid for its own domain.

| Forcing | Grid cap, kW | Prior battery lattice | Continuous inventory | Off-lattice witness states |
|---|---:|---|---|---:|
| Mild | 4 | Feasible | Feasible | 3 |
| Mild | 2 | Infeasible | Feasible | 85 |
| Cold | 4 | Feasible | Feasible | 5 |
| Cold | 2 | Infeasible | Infeasible | Unavailable |
| Warm | 4 | Feasible | Feasible | 2 |
| Warm | 2 | Feasible | Feasible | 10 |

All six registered conditions were processed once, with five feasible witnesses,
one complete negative certificate and no errors. For mild 2 kW, the complete
initial thermal-zero reachability set is `[0,2] kWh`, containing the required
1 kWh. Its witness begins approximately `1, 0.166667, 0, 0.001611, 0.148144 kWh`.
Every retained energy has an exact rational representation. No rounding creates
or repairs the terminal stock; initial and final battery inventory are exactly
1 kWh, with thermal store 0 kWh and zone temperature 20°C within inherited
thermal arithmetic support. States carry across midnight without a reset.

The cold 2 kW initial state is excluded by its complete interval certificate,
consistent with the prior optimistic energy-window contradictions. This proves
infeasibility of the declared time-discrete continuous-battery/finite-thermal
model. It does not prove that a real building or a continuous thermal controller
cannot deliver service.

The [domain derivation](../../../research/2026/2026-11-17/continuous-battery-domain-v1.md)
eliminates full-service site-bus constraints into an exact battery-power interval.
Its curtailment bound prevents disposing of battery discharge as fictitious
renewable curtailment. Backward preimages preserve interval unions, including
gaps and singleton endpoints. The source and [protocol](../../../../successors/continuous-battery-feasibility-v1/protocol.json)
were frozen before this first six-condition diagnostic. Site schedules were
captured as inputs before any full feasibility solve.

Exactness concerns Fractions of frozen binary64 coefficient/input values and
the same rounded base-load plus thermal-power addition. This is a mathematical
extension of the coefficient values, not identical floating-point operation
order for arbitrary controls. The native Simulator requires integer state
indices; it was not used to execute these continuous witnesses.

Independent checks passed without importing the new analyzer:

- 2,016 layer/state recurrence equalities and 43,168 quarter preimages, including
  the complete negative certificate, not merely absence of a witness.
- 960 exact battery/site-bus quarters and 240 carried thermal hours across all
  five feasible witnesses. The thermal check independently reconstructs the
  selected RC/storage/COP/auxiliary response in a private Decimal context.
- Separate binary64 evaluation support for all 960 witness quarters: maximum
  battery residual `1.2491e-16 kWh` and bus residual `4.4409e-16 kW`, below the
  inherited `1e-9` supports. Stocks were not snapped to the old lattice.
- A forward complete-path oracle on small manufactured horizons: 84 layers,
  50 suffix paths, 850 membership probes and 24 witness quarters on both runtimes.
- 16 focused tests on Python 3.11/3.12 and 13 original native unit tests.
- Complete first scientific JSON bytes replayed exactly on Python 3.12.14 and
  3.11.16. The frozen site-data generation reference remains Python 3.12 only.
- FND 0.1.0 structure, semantics, actual payload and both parent identities,
  using the existing validator read-only, plus four tamper rejections.

The [owner verification](continuous-battery-feasibility-v1-verification.json)
binds source, inputs, first capture, independent checkers and replay. The first
[payload](../../../../successors/continuous-battery-feasibility-v1/results/study.json)
has SHA256 `6e1334bf5024004815a627594fd276ab7049aae70be74454a0cf47ff23f965ee`
and run ID `59aa80c481800b214cf8db9ede1566b2488f0203e6be9008710df58894262446`.
Development fixture failures, the partial-error-cause correction and the
pre-freeze review remain recorded. No sealed code, protocol, prior outcome or
first result was rewritten.

This resolves the narrow mild-case battery-lattice question within an idealized
model. Witness selection does not minimize imports, cost or peak, and provides
no improvement estimate for those outcomes. All three forcings and equipment
maps are reused inventions, with zero new physical observations or independent
confirmation units. Empirical identification, uncertainty, continuous thermal
control, realistic battery dynamics and provenance authentication remain open.
No source copies, installations, environments, commits, publication or actuation
occurred. The storage reserve remains unmet; copied source-export and fresh
installation remain unverified. The broader research goal remains active.
