# EN-03 — Multi-source energy orchestration and decision-model benchmarking

| Field | Specification |
|---|---|
| Proposed repository | `energy-orchestration` |
| Status | Research specification; proposed, unexecuted |
| Source intent | Orchestrate renewable storage/distribution; compare decision models and harnesses |
| Primary output | Reproducible dispatch benchmark and constrained supervisory-control simulator |
| Required portfolio contract | FND-01 schemas; FND-02 runtime for the optional model/harness experiment arms |
| Independent user | Microgrid, building-energy, or energy-optimization research team |

## 1. Question and interpretation

Under what operating conditions do decision models and their execution harnesses improve a multi-source energy controller relative to well-tuned classical optimization? The comparison must separate forecasting, planning, tool use, explanation, and executed control. A model that writes persuasive dispatch reasoning has not demonstrated a better dispatch policy.

The source names OpenAI, “Jev,” and other decision models. “Jev” is unresolved: no provider, endpoint, or product identity is inferred. Define a generic provider adapter and retain that candidate as pending identification. Exact available models, versions, prices, and access conditions must be verified and pinned when the study runs. No model purchase or production integration is requested by this specification.

The first study is a simulated site with PV, a second independently varying renewable source, battery storage, grid exchange, fixed demand, and optional controllable thermal demand. The second source may use a measured wind-power trace or a clearly labelled synthetic generation trace. Site-level active-power/energy balance is the initial system boundary; voltage stability, frequency control, protection, and detailed network power flow are outside the first model. A favorable scheduling result is not proof of grid-operational adequacy.

REopt's official documentation identifies it as an energy-system optimization tool with a Julia optimization engine. It is a candidate planning/reference implementation, not evidence that a particular real-time controller is optimal. Planning with future realized demand must be reported separately from causal control. [E-S08](https://developer.nlr.gov/docs/energy-optimization/reopt/)

## 2. Hypotheses and fair comparison

- **H1, performance:** a tool-using decision-model controller reduces the registered operating objective by a proposed **3%** relative to the strongest causal classical baseline on held-out scenarios, without worsening the registered service/reliability constraints. This threshold is a proposed practical effect size.
- **H2, harness contribution:** changing the harness while holding the model fixed produces a measurable difference in objective, latency, malformed-action rate, or constraint-repair rate.
- **H3, model contribution:** changing the model while holding the harness, information set, tools, and budget fixed produces a measurable difference. A provider/model ranking is scoped to the tested version and scenario distribution.
- **H4, robustness:** any improvement persists when forecast error, missing telemetry, solver failure, and delayed responses are introduced. Failure is reported even if nominal performance is strong.

The core design is a crossed **model × harness × scenario** comparison. Include a model-free controller using the same optimization tools to identify gains caused by tool availability. Use two registered operating modes: a fixed resource budget and a cost/latency Pareto sweep. A token-only budget is insufficient when candidates have different tool-call or computation costs.

## 3. Controller arms and action boundary

The required baselines are a transparent rule-based policy, deterministic rolling-horizon optimization with causal forecasts, and a robust/scenario MPC variant if uncertainty data support it. Add a perfect-foresight optimizer only as an oracle bound; it is never a deployable competitor. A learning-based baseline is optional and must declare its training data and compute budget.

The model arms are: structured one-shot planning; iterative planning with bounded tool calls; and retrieval-assisted planning using explicitly allowed past context. The harness ablation changes one orchestration mechanism at a time: validation/repair, tool access, memory, or retry policy. Each arm has the same physical simulator and permissible information at every decision time.

A deterministic feasibility layer validates all proposed actions before execution. Record both the proposal and the executed action, including rejection/repair reasons. Repaired performance belongs to the **combined controller**, not to the raw model alone. Timeout, unavailable provider, invalid JSON, stale observation, or optimizer failure triggers a registered fallback policy. Never delete failed runs or silently substitute a stronger controller without counting the intervention.

Decisions concern a finite scheduling interval, with a proposed initial interval of **15 minutes** and look-ahead of **24 hours**. These are study assumptions, not grid requirements. Execution deadlines are configurable and include network and tool latency. This benchmark must not expose real actuators or credentials for live energy infrastructure.

## 4. Physical and economic formulation

For each interval, generation plus grid import plus battery discharge equals served load plus charging plus export plus explicitly modeled losses. Define each term at the same site-bus boundary and assign each loss exactly once; do not count battery conversion losses again if already included inside battery-terminal power. Use nonnegative import/export and charge/discharge variables with mutual exclusivity where required. Battery evolution must include interval duration, efficiency, self-discharge if modeled, and state-dependent limits. The model must prevent unphysical energy creation and respect available generation.

The registered objective separates energy import expense, export revenue, demand charges where modeled, degradation proxy, curtailed renewable energy, and service interruption. Use a vector of outcomes as well as any scalar objective. Objective weights are study inputs and must not be fitted on the held-out set to favor an arm. Prices, carbon intensities, and tariffs are frozen datasets or hypothetical scenarios with units and provenance; no current monetary value is asserted here.

Constrain terminal state of charge or charge an explicit terminal inventory value to prevent apparent savings from emptying storage at the end of an episode. Track rolling demand-charge state if the horizon crosses billing periods. Carbon reporting must name whether the intensity series is average, marginal, or hypothetical; cost reduction cannot automatically be claimed as emissions reduction. Export accounting and renewable attribution must prevent double counting stored grid energy as newly generated renewable supply.

When an outage makes all demand infeasible, prioritize configured critical loads and record unmet energy. The controller should not receive a “zero violations” pass merely because the simulator relaxed a hard constraint. Distinguish external infeasibility, model-proposal infeasibility, feasibility-layer intervention, and executed physical violation.

## 5. Interfaces and replay

| Artifact | Required fields and units |
|---|---|
| `EnergyScenario` | Site/asset IDs; UTC interval bounds; renewable availability kW; load kW; price currency/kWh; grid limit kW; initial state; source/split IDs |
| `EnergyObservation` | As-of timestamp; measured states; uncertainty; missingness; forecasts with issuance time and valid time; permissible action bounds |
| `DispatchProposal` | Interval-indexed charge/discharge/import/export/curtailment kW; load schedule; objective estimate; model confidence if provided; parent observation ID |
| `DispatchExecution` | Accepted/repaired action; validation reasons; fallback flag; state transitions; physical residuals; delivered/unmet energy kWh |
| `ControllerRun` | Model/provider version; harness/config hash; tool versions; token/tool/compute use; latency; seed; complete decision trace; failure taxonomy |

Use FND-02 `decision-request`, `decision-response`, and trace-event envelopes around the domain payloads. Keep human-readable explanation separate from machine actions. The feasible action schema is not an instruction to accept a model's numeric output without physical validation.

The simulator exposes `reset(scenario)`, `observe(as_of)`, `step(validated_action)`, and `score(protocol)`. All forecasts are retrieved by their issuance time; backfilled data cannot become historical controller knowledge. A deterministic replay must be able to evaluate previously recorded proposed/executed actions without invoking a provider again. Store provider response identifiers and timestamps; reproducibility for hosted models means evidence-backed replay, not a promise of bit-identical regeneration.

## 6. Data, splits, uncertainty, and experiments

Use independently sourced generation/load traces or transparent synthetic scenarios when real data are unavailable. EN-01 and EN-02 artifacts can later replace simplified source and storage models; EN-04 and EN-05 can supply feasible thermal and demand envelopes. Initial offline fixtures must work without those repositories.

Partition by site and contiguous time blocks. Hold out entire sites or distinct weather/load regimes where data support it. Use causal train/validation/test chronology within a site, with a gap where feature windows could leak future outcomes. Distinguish typical-weather-year synthesis from a historical time series. Preregister which information an oracle receives beyond each causal controller.

Start with a small pilot to determine numerical stability, run variance, and budget, without inspecting the final test set. Then freeze model/harness candidates and hyperparameters. A proposed main-study floor is **30 independent scenario blocks** and **five repeated provider runs per stochastic arm/block**. This is an operational starting point, not a power guarantee; revise using pilot variance and explicitly chosen minimum detectable effects before the holdout is opened.

Use paired scenario comparisons, block-level uncertainty, and a hierarchical model or cluster bootstrap when multiple repetitions share a scenario. Report seed/provider variation separately from scenario variation. Include effect sizes and intervals, timeout/failure denominators, and per-scenario tails. Predefine treatment of missing responses; do not impute successful decisions. Multiplicity correction or clearly declared exploratory status is required for broad model rankings.

Stress tests cover renewable ramps, demand spikes, negative-price scenarios if included, forecast bias, communication delays, missing telemetry, and infeasible outages. Include terminal-state, charge/discharge sign, and horizon-boundary tests. Test stale/replayed actions and duplicate decision IDs to establish idempotent execution in the simulator.

## 7. Acceptance and completion gates

Proposed implementation gates: every action has traceable provenance; all seeded invalid actions are rejected or repaired according to the registered policy; energy-balance residual is below **0.1% of gross boundary energy** on deterministic fixtures; and stale/duplicate action fixtures cannot cause a second state update. Statistical success additionally requires the preregistered performance effect and constraint noninferiority. Reliability claims must show counts, denominators, and intervals; observing no failures in a finite test does not establish a zero failure probability.

The research is complete when the benchmark, strongest baselines, crossed ablations, all run outcomes, uncertainty analysis, and thesis are reproducible. It remains complete if classical MPC wins or model overhead eliminates the apparent benefit. Publish where models helped—for example incident explanation or constraint translation—without generalizing that to dispatch superiority.

## 8. Reuse, repository, and backlog

The independent product is a local dispatch benchmark with mock provider and reproducible solver baselines. FND-01 defines common evidence; FND-02 provides adapters for model experiments. AI-01 `evaluation-lab` consumes result/trace artifacts; AI-02 audits confidence and factual claims; AI-03 curates feedback; AI-04 `objectives-oversight` studies reward/constraint choices; AI-05 `context-memory` supplies optional, scoped memory retrieval. None of these optional consumers is required to run the classical baseline.

Proposed layout: `src/energy_orchestration/{assets,simulator,controllers,feasibility,metrics}/`, `adapters/`, `configs/`, `data/manifests/`, `tests/scenarios/`, `experiments/`, `reports/`, and `thesis/`.

| Task | Deliverable | Acceptance evidence |
|---|---|---|
| EN-03-T01 | System boundary, identity, and objective record | “Jev” unresolved; no guessed provider; causal information and terminal state defined |
| EN-03-T02 | Simulator and rule-based policy | Balance, limits, horizon, duplicate-action, and fallback fixtures pass |
| EN-03-T03 | Causal optimization and oracle baselines | Matching physical assumptions; oracle information advantage explicit |
| EN-03-T04 | Model/harness adapters and ablations | Crossed design, budgets, immutable versions, raw/executed action separation |
| EN-03-T05 | Frozen main-study protocol | Grouped splits, pilot-based budget, effect sizes, failure handling registered |
| EN-03-T06 | Complete benchmark and thesis | Cost/performance/reliability tradeoffs, null results, and replay verified |

Milestones follow simulator validity, credible baselines, frozen evaluation, and reviewed interpretation. Model availability or budget limitations can narrow the crossed matrix, but the report must list excluded candidates and avoid claims about models it did not evaluate.

## 9. Evidence register

Source intent: [Notion eng-research](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae), accessed 2026-10-28. E-S08 was opened on that date. The source requests comparison; it contains no evidence of dispatch gains, provider identity for “Jev,” model superiority, approved target, or executed experiment.
