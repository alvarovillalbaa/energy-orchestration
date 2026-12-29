# Continuous battery feasibility v1

This exploratory successor asks whether the previous mild 2 kW finite-graph
failure admits a full 48-hour trajectory when only battery inventory quantization
is relaxed. It retains the admitted seven-state hourly thermal graph, quarter-hour
site schedule, capacity, power, efficiency, full useful heat and terminal stocks.
The prior study and every first outcome remain unchanged.

Exact interval-union preimages decide feasibility in the versioned time-discrete
continuous-battery model. Unions preserve gaps. A feasible result carries all 193
energy states, 192 exact bus actions and 48 selected thermal edges. An infeasible
result carries the complete backward interval certificate; budget or numerical
errors remain errors. Reconstructed thermal stocks and temperature are carried
through the original pinned replay helper without midnight resets.

The [domain derivation](../../docs/research/2026/2026-11-17/continuous-battery-domain-v1.md)
shows necessity and sufficiency of the bus-power interval and backward recurrence.
The [protocol](protocol.json) fixes six conditions, one primary question and five
controls. [Site schedules](site-inputs.json) were captured as input data before
any full feasibility calculation. The exact numerical interpretation uses
Fractions of frozen binary64 inputs, including the existing .9 efficiency, after
the same rounded base-load plus thermal-power addition. This is a mathematical
extension of the coefficient values, not native integer-Action execution or a
reproduction of every native floating-point operation.

Both charge/discharge and import/export are mutually exclusive. The derived
battery-bus domain includes the renewable-curtailment cap; battery discharge
cannot be destroyed through fictitious renewable curtailment. Complete interval
certificates and witnesses receive independent checks. Selected trajectories
are deterministic feasible witnesses; imported energy, peak and cost are not
optimization objectives here.

From this repository:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/continuous-battery-feasibility-v1 python3.12 -B -m unittest discover -s successors/continuous-battery-feasibility-v1/tests
python3.12 -B successors/continuous-battery-feasibility-v1/study.py freeze
python3.12 -B successors/continuous-battery-feasibility-v1/study.py run \
  --admission ../demand-flexibility/successors/thermal-transition-admission-v1/results/admission.json \
  --prior-study successors/joint-thermal-dispatch-v1/results/study.json \
  --seal successors/joint-thermal-dispatch-v1/input-seal.json \
  --seal-sha256 3355880868f03baed70cca2d52287540080bd32f7e20eea4d783f3fc85b32898 \
  --decision-time 2026-01-01T00:00:00Z \
  --out successors/continuous-battery-feasibility-v1/results/study.json
```

`run` writes first evidence exclusively. `replay` uses the same arguments and
checks every first scientific JSON byte and envelope identity. The source freeze
binds this pre-capture README; subsequent observed outcomes belong in dated owner
receipts without rewriting this checkpoint.

All three forcings and equipment maps are reused inventions, with no new
independent confirmation units or empirical observations. A positive witness
does not establish continuous thermal feasibility, real-device performance,
energy superiority, forecast skill or authority to control hardware. A negative
certificate concerns this numerical model only. No dependency, source copy or
new environment is needed; copied export/fresh-install proof remains pending
while the storage reserve is unmet.
