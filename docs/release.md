# EN-03 release evidence

The implementation and selected synthetic study cover EN-03 only. FND-01 was an
existing, clean prerequisite; it remains unchanged. The source execution plan
recommends this classical energy slice before optional hosted decision arms.
The [thesis](../reports/thesis.md) and [full analysis](../reports/main.json) are
the canonical interpretation and ledger. Every raw run is retained by digest.

| Source item | Implemented evidence |
|---|---|
| T01: system boundary and identity | docs/system-boundary.md; source-linked provenance; fixed objective, causal forecasts and terminal inventory; Jev unresolved |
| T02: simulator/rule | Simulator reset/observe/step/score; independent physics checks; duplicate/stale/foreign action and fallback tests |
| T03: causal/oracle baselines | Finite-state nominal and rectangular-robust MPC; independent exhaustive/minimax test cases; separate oracle information bound |
| T04: adapters and crossed ablations | Nominal/robust x vintage/persistence; horizon sweep; deterministic mock fault arm; complete FND-01 archived request/response/trace exchanges; optional hosted FND-02 arms explicitly excluded |
| T05: frozen study | Pilot 54 episodes, final 30 synthetic blocks/270 episodes; protocol and exact original source frozen before final execution; no outcome-based stopping or tuning |
| T06: benchmark/thesis | All outcomes and objective components, failures/interventions, paired uncertainty, per-block tails, resource accounting and limitations in reports/ |
| Acceptance: physical accounting | Independent validation of each execution, <0.001 aggregate residual fraction, charge/discharge and grid exclusivity, bounded inventory and terminal-state checks |
| Acceptance: provenance/replay | Every run/config/scenario hash; proposal/execution separation; post-run FND-01 exports; full deterministic replay and oracle lower-bound verification |
| Acceptance: failure handling | 180 registered injected fallbacks plus 13 naturally infeasible persistence plans retained; explicit no-feasible-fallback stop; external unmet service counted separately |

Verification commands:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests/unit -v
PYTHONPATH=src python3 experiments/study.py replay
PYTHONPATH=src:../research-contracts/src python experiments/verify.py
python3 scripts/verify_release.py --receipt docs/clean-export.json
git diff --check main
```

The contract verification command requires the already released FND-01 package
and its pinned dependencies. This session used an existing compatible Python
3.12.14 environment read-only; exact dependency versions are recorded in the
[verification receipt](verification.json). Domain tests, CLI and clean export use Python 3.14.7 and
the standard library. No environment or dependency was installed or changed.
The clean-export check runs in Python isolated mode with networking disabled,
imports this package from the exported tree, runs tests/CLI and replays all
main decisions without Git or a provider. It is not a fresh wheel installation.
The retained [clean-export receipt](clean-export.json) records all 13 passing
tests, 270 replayed episodes and 25,920 replayed decisions with network disabled.

Storage Guard measured 17.7 GiB free against the 30.1 GiB reserve-plus-estimate
preflight. No large worktree, dependency environment, build, database or physical
test was created. Evidence is bounded compressed source/data, not copied
histories or dependency trees. Temporary release exports are task-owned and
automatically removed. The source archive preserves the small exact frozen
computational input set, not a second repository history.

Post-study maintenance normalized terminal blank lines and repaired only the
export/verification tools. The original verifier initially bound the current
protocol path, which correctly rejected its changed whitespace bytes. Original
protocol and dependency bytes are now preserved and explicitly bound in
data/frozen/. The corrected verifier also counts the registered 180 fault
fallbacks separately from 13 observed optimizer-infeasibility fallbacks. The
original source/analysis tools and file digests are retained in the small
frozen-source archive. Current computational source/input content is checked
against it, permitting only terminal newline normalization. All original
outcomes remain unchanged; no new independent sample or fresh holdout is claimed.

Hosted-model access, provider budgets, five stochastic provider repetitions,
the FND-02 runtime, physical validation, empirical data and deployment are not
verified. They are documented exclusions/dependencies, not simulation results.
No licensing or public redistribution right is inferred. The release repository
is private and does not change any production or automation configuration.
