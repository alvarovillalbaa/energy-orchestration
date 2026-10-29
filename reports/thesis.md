# EN-03: causal dispatch on a synthetic site bus

The release provides a reproducible classical dispatch benchmark and a negative
comparison result. On 30 independently seeded synthetic site-day blocks, the
transparent rule had mean objective 15.572890 hypothetical EUR per episode;
nominal vintage-forecast MPC had 18.081637. The paired MPC-minus-rule difference
was +2.508748 EUR, with descriptive 95% block-bootstrap interval
[-0.776746, 6.106830]. This does not establish an MPC improvement. It says nothing
about hosted decision models, real buildings or actual electricity costs.

The [source spec](../docs/specs/EN-03-energy-orchestration.md) asks whether model
and harness choices improve dispatch beyond classical optimization. Its first
gate is a physically accounted, causal classical benchmark. This release
implements that gate and the complete selected offline comparison. Hosted
model/harness cells are excluded before the study because no provider/access
and purchase budget were selected, and their FND-02 runtime is separate.
The source permits that matrix limitation; H1's proposed 3% model improvement,
H2/H3's model/harness interactions and stochastic provider robustness remain
untested. “Jev” is not assigned an identity.

## Method

The [boundary record](../docs/system-boundary.md) fixes all assumptions. Each
96-step episode uses 15-minute intervals, synthetic PV and independently varying
wind, fixed demand, bounded grid exchange and a 2 kWh battery with 0.9/0.9
charge/discharge efficiencies. Dynamic programming searches the declared
0.25 kWh state lattice under the same physics, objective and terminal inventory
as the rule. Its exactness is restricted to that finite space. The robust arm
uses hypothetical rectangular +/-20% future demand/generation uncertainty and
grid/service recourse, not empirically calibrated uncertainty.

Current telemetry is shared by every causal arm. Vintage forecasts are issued
before the episode and contain no future realized noise. Persistence uses only
current generation/demand with the same known future tariffs. The oracle alone
receives future realized frames; it is an explicit research bound. Nominal and
robust policies are crossed with the two forecast modes. The 4/16/96-interval
horizon sweep tests the conservative planning-end inventory rule. The fault arm
injects six observable local failure signals per scenario. It is a deterministic
mock at the proposal boundary, not a hosted-model arm.

Six pilot blocks (seeds 0..5) completed 54 episodes. Original outcomes are in
[pilot.json](pilot.json), with every compressed trajectory retained. The pilot
interval crossed zero; no power or effect threshold was inferred. The main
floor of 30 blocks was retained as a bounded synthetic comparison. Main seeds
100..129 are distinct site IDs, five in each of six fixed regimes: nominal,
renewable ramps, demand spike, negative tariff, forecast bias and outage.
There is no learning, fitted forecast or data acquisition from real people/sites.

Source and protocol were frozen at Git commit
`e92d8c49591258efc29ea10edf0acac9a42b8ed8` before the main run began at
2026-10-28T22:29:57.642904Z. The final run ended at
2026-10-28T22:32:12.502838Z. [freeze.json](../experiments/freeze.json) records
exact file hashes. [frozen-source.tar.gz](../experiments/frozen-source.tar.gz)
retains those original bytes, including the original analysis and verification
tools. This is local versioned preregistration evidence, not external registration
or independent human review.

After the study, terminal blank lines were normalized without changing any
computational source or input content. Export/verification tooling was corrected
to bind preserved original protocol/dependency bytes and distinguish registered
fault fallbacks from naturally occurring optimizer failures. The verifier checks
the original archive hashes and confirms current computational files differ
only in terminal newlines. No episode was rerun, removed or retuned. Original
protocol and dependency-lock bytes remain in data/frozen/.

## Results and complete accounting

All 270 scheduled episodes were attempted and completed: 30 per arm, no
unattempted episodes, no failed episodes and 25,920 executed decisions. This
completion denominator includes episodes with rejected proposals and unmet
service; completion is not a reliability-success label. The [full ledger and
analysis](main.json) link every compressed run by digest.

| Arm | Mean objective, hypothetical EUR | Mean critical unmet kWh | Mean other unmet kWh | Fallback decisions |
|---|---:|---:|---:|---:|
| Rule | 15.572890 | 0.005203 | 0.122255 | 0 |
| Nominal / vintage / 96 | 18.081637 | 0.018903 | 0.121732 | 0 |
| Nominal / persistence / 96 | 31.172991 | 0.046745 | 0.195457 | 12 |
| Robust / vintage / 96 | 17.784666 | 0.018903 | 0.118449 | 0 |
| Robust / persistence / 96 | 20.211972 | 0.018903 | 0.141575 | 1 |
| Nominal / vintage / 16 | 18.107522 | 0.018903 | 0.121732 | 0 |
| Nominal / vintage / 4 | 17.963570 | 0.020499 | 0.115055 | 0 |
| Oracle, future realized inputs | 6.244478 | 0 | 0.040997 | 0 |
| Nominal / vintage with injected faults | 18.275075 | 0.018903 | 0.121732 | 180 |

There were 193 fallback decisions: the registered 180 plus 12 naturally
infeasible nominal-persistence plans and one robust-persistence plan. A future
forecast can make the terminal-inventory plan infeasible even when a feasible
current physical action exists. The revalidated local fallback completed those
episodes; its intervention is part of the combined controller's result. Failure
signals, original proposals and executed actions are preserved separately.

The primary paired critical-unmet difference was +0.013700 kWh, descriptive 95%
interval [0, 0.031563]. Other-unmet difference was -0.000523 kWh, interval
[-0.030597, 0.030996]. These outcomes do not establish service noninferiority.
Outage shedding is explicitly scored and reported; balance alone cannot erase
its cost. The oracle retained noncritical unmet demand in some outages despite
its information advantage, exposing the system boundary's finite supply limits.

The exploratory policy-by-forecast difference of differences averaged +10.664047
hypothetical EUR. Individual contrasts remain in the ledger. This demonstrates
that information/policy interactions matter in these selected cases; it does not
rank models or establish a general robust-control benefit. Horizon effects are
also descriptive and include the registered terminal-inventory convention.

Maximum aggregate absolute balance residual divided by gross boundary energy
was below 5.2e-17, compared with the registered 0.001 threshold. Every executed
action is independently checked, terminal inventory is at least the initial
1 kWh and the oracle is no worse than every causal arm on every paired block.
Duplicate requests cannot advance the simulator twice; changed duplicates and
stale/foreign observations reject before mutation. Tests also cover a no-feasible-
fallback controlled stop, nonfinite actions and negative prices.

## Uncertainty, resources and applicability

The protocol specifies paired block resampling, 2,000 bootstrap samples and
seed 731. The independent N is 30 synthetic blocks, not 270 episodes or 25,920
decisions. Deterministic arms have one repetition; duplicating them five times
would not create independent observations. The six regimes are fixed design
strata. Intervals are descriptive sensitivity summaries for this convenience
design, not calibrated empirical confidence about a real-site population.
No multiplicity-adjusted superiority claim is made for exploratory comparisons.

The main local loop took 135.36 seconds on the recorded Python 3.14.7 environment.
All runs record policy-only and whole-decision latency separately. For nominal
vintage MPC the recorded whole-decision p50/p95 were 1.02/5.73 ms; for nominal
persistence they were 6.42/26.42 ms. Fixed arm order and shared bounded caches
prevent controlled speed comparisons. No remote real-time or hung-provider
cancellation guarantee follows. Calls, tokens, tools and purchased provider
spend were all zero. CPU energy, labeling/review time and human integration
effort were not measured; wall-clock duration is not an energy or money estimate.

The original pilot lacks an immutable working-tree commit and is treated as
development evidence; its archived trajectories replay. The main has exact
frozen source, inputs, protocol, environment and complete outcomes. FND-01
exports prove interchange and lineage, while domain replay independently checks
physics and execution. Neither validation proves synthetic representativeness.

This release can be used independently to test causal supervisory dispatch,
invalid-action handling, finite-state optimization, faults and archived replay.
It has no claim about voltage/frequency stability, protection, thermal service,
empirical batteries, demand charges, renewable export attribution, carbon,
production grid operation, aviation or product readiness. A stronger synthetic
forecast/uncertainty model or a permitted real dataset can motivate a new frozen
study; existing outcomes must remain intact. FND-02 and selected provider access
are the next dependency for optional paid model/harness experiments.
