"""Export post-run FND-01 evidence; uses only the public validator API."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess

from energy_orchestration.simulator import digest
from study import ROOT, dump, load, sha

CREATED = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
LIMITS = ["Synthetic site-bus benchmark only; no empirical, hosted-model or physical control claim."]


def ref(path, artifact_id, scope="payload"):
    return {"artifact_id": artifact_id, "sha256": sha(ROOT / path),
            "hash_scope": scope, "locator": path}


def artifact(path, artifact_id, units, revision):
    return {"schema_version": "0.1.0", "artifact_id": artifact_id, "project_id": "EN-03",
            "artifact_type": "synthetic-dispatch-evidence", "producer_version": "0.1.0",
            "payload_path": path, "payload_sha256": sha(ROOT / path),
            "payload_schema": "en03-domain-v0.1.0", "evidence_class": "synthetic_fixture",
            "units": units, "provenance": {"source_refs": ["local-synthetic-generator"],
            "created_at": CREATED, "producer_revision": revision, "parent_artifact_ids": []},
            "limitations": LIMITS}


def budget(wall=2000):
    return {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0,
            "max_output_tokens": 0, "max_wall_time_ms": wall,
            "max_spend": {"amount": 0, "currency": "EUR"}}


def export():
    if (ROOT / "data/experiment.json").exists():
        raise ValueError("retain original exported evidence; use a new release destination")
    study = load(ROOT / "reports/main.json")
    protocol = load(ROOT / "data/frozen/protocol.json")
    revision = study["code_revision"]
    scenarios = {}
    for row in study["runs"]:
        record = load(ROOT / row["record_path"])
        scenarios[row["scenario_id"]] = record["scenario"]
    dump(ROOT / "data/scenarios.json.gz", scenarios)
    dump(ROOT / "data/scenarios.artifact.json", artifact("data/scenarios.json.gz", "en03-scenarios",
         {"power": "kW", "energy": "kWh", "price": "EUR/kWh", "interval": "h"}, revision))
    ids = sorted(scenarios)
    dataset = {"schema_version": "0.1.0", "dataset_id": "en03-synthetic-main-001", "project_id": "EN-03",
               "payload": ref("data/scenarios.json.gz", "en03-scenarios"),
               "source_url": "urn:en03:local-synthetic-generator:0.1.0", "source_version": revision,
               "accessed_on": "2026-10-28", "evidence_class": "synthetic_fixture",
               "rights": {"status": "permission_confirmed", "basis": "Task-created synthetic data; internal benchmark/replay only; redistribution license unassigned.",
                          "allowed_uses": ["internal-benchmark", "replay"], "redistribution": "requires_review"},
               "sensitivity": "synthetic_only", "row_count": len(ids),
               "splits": [{"name": "held-out-synthetic-main", "record_ids": ids}],
               "split_policy": {"grouping_key": "synthetic-site-id",
               "time_policy": "Whole 96-interval UTC day per site; main seeds 100..129 distinct from pilot 0..5.",
               "deduplication_policy": "Unique site ID and scenario digest; no training data.",
               "holdout_access_policy": "Main first executed after committed source/protocol freeze."},
               "parent_dataset_ids": [], "limitations": LIMITS}
    dump(ROOT / "data/dataset.json", dataset)
    arms = []
    for arm in protocol["arms"]:
        path = f"configs/{arm['arm_id']}.json"
        dump(ROOT / path, arm)
        arms.append({"arm_id": arm["arm_id"], "kind": "classical",
                     "configuration_ref": path, "configuration_sha256": sha(ROOT / path), "budget": budget(192000)})
    experiment = {"schema_version": "0.1.0", "experiment_id": protocol["protocol_id"], "project_id": "EN-03",
                  "study_stage": "confirmatory", "protocol_id": protocol["protocol_id"],
                  "protocol_sha256": sha(ROOT / "data/frozen/protocol.json"), "code_revision": revision,
                  "dependency_lock_sha256": sha(ROOT / "data/frozen/dependency-lock.toml"),
                  "input_artifacts": [ref("data/scenarios.json.gz", "en03-scenarios")],
                  "input_manifests": [ref("data/scenarios.artifact.json", "en03-scenarios-envelope", "manifest"),
                                      ref("data/dataset.json", "en03-dataset-envelope", "manifest")],
                  "arms": arms, "scenario_ids": ids, "seed_policy": "Fixed independently seeded synthetic blocks 100..129; no stochastic providers.",
                  "repetitions_per_scenario": 1, "independent_unit": protocol["independent_unit"],
                  "split_policy": protocol["split_policy"],
                  "metrics": [{"metric_id": "episode-objective", "definition": "Complete episode import minus export plus degradation, curtailment and unmet-service penalties.",
                              "unit": "EUR", "direction": "minimize", "denominator": "All scheduled episodes; incomplete episode has no fabricated score.",
                              "aggregation": "Arithmetic mean for completed episodes, reported with all failure denominators; primary paired estimate unavailable if any primary pair fails."}],
                  "primary_metric_id": "episode-objective", "failure_policy": protocol["failure_policy"],
                  "analysis_plan": protocol["primary"], "stopping_rule": protocol["stopping_rule"],
                  "limitations": protocol["limitations"]}
    dump(ROOT / "data/experiment.json", experiment)
    experiment_ref = ref("data/experiment.json", protocol["protocol_id"], "manifest")
    results = []
    for arm_id, summary in study["analysis"]["arms"].items():
        results.append({"schema_version": "0.1.0", "result_id": "result-" + arm_id,
                        "project_id": "EN-03", "experiment_id": protocol["protocol_id"], "arm_id": arm_id,
                        "metric_id": "episode-objective", "evidence_class": "simulated",
                        "scheduled_count": summary["scheduled"], "unattempted_count": 0,
                        "unattempted_reasons": [], "attempted_count": summary["attempted"],
                        "valid_count": summary["valid"], "failed_count": summary["failed"],
                        "independent_unit_count": len(ids), "estimate": {
                        "status": "reported" if summary["valid"] else "not_estimated", "value": summary["mean_objective"],
                        "unit": "EUR", "method": "Mean complete episode objective; failures counted explicitly."},
                        "failures": [{"type": "incomplete-episode", "count": summary["failed"]}] if summary["failed"] else [],
                        "analysis_artifact": ref("reports/main.json", "en03-main-analysis"), "limitations": LIMITS})
    dump(ROOT / "data/results.json", results)
    # All observation streams are post-run archives. Each request resolves its
    # snapshot by request_id; they are never inputs to the causal controllers.
    for row in study["runs"]:
        record = load(ROOT / row["record_path"])
        run_id = row["scenario_id"] + "-" + row["arm_id"]
        observations = {e["operation_id"]: e["observation"] for e in record["decisions"]}
        obs_path = f"data/exchanges/{run_id}.observations.json.gz"
        dump(ROOT / obs_path, observations)
        observation_ref = ref(obs_path, "observations-" + run_id)
        exchanges = []
        sequence = 0
        for index, decision in enumerate(record["decisions"]):
            request_id = decision["operation_id"]
            observed_at = decision["observation"]["observed_at"]
            deadline = (datetime.fromisoformat(observed_at.replace("Z", "+00:00")) +
                        timedelta(seconds=2)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            request = {"schema_version": "0.1.0", "request_id": request_id, "run_id": run_id, "project_id": "EN-03",
                       "experiment_ref": experiment_ref, "arm_id": row["arm_id"], "observed_at": observed_at,
                       "deadline": deadline, "observation": observation_ref, "action_space_id": "en03-lattice-v1",
                       "constraints": [{"constraint_id": "battery-capacity", "operator": "le", "threshold": 2, "unit": "kWh"}],
                       "allowed_tools": [], "budget": budget(), "harness_version": "en03-local-0.1.0",
                       "validator_version": "en03-physics-0.1.0", "authorization_scope": "post-run-synthetic-archive-only",
                       "execution_mode": "offline_simulation"}
            timing = record["timings"][index]
            response = {"schema_version": "0.1.0", "response_id": request_id + "-response", "request_id": request_id,
                        "run_id": run_id, "status": "fallback" if decision["fallback"] else "proposed",
                        "action": decision["executed_action"], "constraint_verdict": "pass", "validator_version": "en03-physics-0.1.0",
                        "uncertainty_statement": "Deterministic synthetic policy action, not a calibrated probability.",
                        "evidence_refs": [ref(row["record_path"], "record-" + run_id)],
                        "usage": {"model_calls": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0,
                                  "elapsed_ms": timing["policy_ms"], "spend": {"amount": 0, "currency": "EUR"}},
                        "reason": "; ".join(decision["rejection_reasons"]) or "Independent domain constraints passed."}
            events = []
            for stage in (["observation_received", "validation", "fallback", "completion"] if decision["fallback"]
                          else ["observation_received", "validation", "completion"]):
                events.append({"schema_version": "0.1.0", "event_id": f"{run_id}-event-{sequence}",
                               "run_id": run_id, "request_id": request_id, "sequence": sequence,
                               "timestamp": observed_at, "stage": stage,
                               "status": "rejected" if stage == "validation" and decision["fallback"] else "ok",
                               "input_refs": [observation_ref], "output_refs": [],
                               "redaction": "synthetic_no_redaction_needed", "message": response["reason"]})
                sequence += 1
            exchanges.append({"decision-request": request, "decision-response": response, "trace-events": events})
        dump(ROOT / f"data/exchanges/{run_id}.json.gz", exchanges)
    print(json.dumps({"exported_runs": len(study["runs"]), "results": len(results)}))


if __name__ == "__main__":
    export()
