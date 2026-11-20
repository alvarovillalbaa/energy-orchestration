# energy-orchestration

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

EN-03 v0.1.0: a local, synthetic microgrid dispatch benchmark. It compares a
transparent rule, exact finite-state rolling optimization, rectangular-robust
MPC and a perfect-future research bound. No credentials, service, database or
third-party numerical solver is needed. Python 3.11+ is sufficient.

```sh
PYTHONPATH=src python3 -m energy_orchestration demo --policy mpc --output /tmp/en03-demo.json
PYTHONPATH=src python3 -m energy_orchestration replay /tmp/en03-demo.json
PYTHONPATH=src python3 -m unittest discover -s tests/unit
```

The source [specification](docs/specs/EN-03-energy-orchestration.md) and
[execution plan](docs/specs/03-execution-plan.md) explain the portfolio intent.
The current [system boundary](docs/system-boundary.md) defines units, losses,
information access, constraints and supported extensions. The frozen
[protocol](experiments/protocol.json) owns the comparisons, denominators,
exclusions and stopping rule. The [thesis report](reports/thesis.md) interprets
the complete results and limitations; the [release receipt](docs/release.md)
maps the source gates to executable evidence.

`Simulator.reset(scenario)`, `observe(as_of)`, `step(operation_id, observation,
proposal)` and `score()` implement the public domain interface. Each step
independently checks battery dynamics, site-bus balance, bounds, priority service
and episode terminal inventory. Proposals and executed actions remain separate.
Rejected proposals trigger a registered revalidated local fallback. A duplicate
operation returns its original execution; a changed duplicate or stale
observation fails without advancing time. Infeasible fallback stops explicitly.

Battery energy is restricted to a declared 0.25 kWh lattice. Dynamic programming
is exact on this finite control space. It is not a continuous-plant optimality
claim. Tariffs are hypothetical EUR/kWh values. Service interruption is scored
separately from physical violations; outage load shedding is never called a
zero-violation reliability success. There are no emissions or renewable-origin
export claims.

`demo` accepts `--policy rule|mpc|robust|oracle`, `--seed`, `--intervals 1..96`
and optional `--output`. `replay RECORD` accepts JSON or gzip JSON and checks
scenario/config hashes, every execution and final totals without rerunning a
controller. The oracle deliberately sees future realized inputs and is a bound.

Full study replay:

```sh
PYTHONPATH=src python3 experiments/study.py replay
```

`study.py pilot|main` writes first outcomes once, retaining them rather than
overwriting. A main run requires a committed file freeze. Use a new versioned
protocol and output destination for further experiments. Replays do not enlarge
the independent sample. The main study crosses nominal/robust policies with
vintage/persistence forecasts, includes a horizon sweep and injected-fault arm,
and retains every run including failures. All data are independently seeded
synthetic site-day blocks, not measurements from real sites.

The [pinned FND-01 release](docs/source-checksums.json) owns the portable evidence contracts.
Domain execution uses the standard library; contract export/verification uses
the separately released `research-contracts==0.1.0` package and its pinned
validator dependencies. In this workspace, add `../research-contracts/src` to
`PYTHONPATH` in a compatible existing environment; see docs/release.md. No
producer-internal API is imported. The archive exporter binds requests,
responses and traces to frozen experiment/config/input hashes. Observation
streams in these exports are **post-run archives**, indexed by request ID;
controllers receive only the causal Observation object, never these archives.

Hosted model/harness arms require FND-02 and a separately selected accessible
provider and budget. They are recorded exclusions in this release. “Jev” remains
unidentified. Mocks inject deterministic faults at the proposal boundary; they
do not represent an evaluated hosted model or prove remote cancellation.
Thermal loads, empirical storage models, network dynamics, demand charges and
physical actuation are extensions. No redistribution license is assigned.
