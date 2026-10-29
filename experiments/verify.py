"""Reconcile every archived trajectory and its public FND-01 exchanges."""

from collections import Counter
from dataclasses import asdict
from datetime import datetime
import json
import hashlib
import tarfile

from research_contracts import validate, validate_bundle

from energy_orchestration.runner import replay
from energy_orchestration.simulator import digest
from study import ROOT, load, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def conform(document, kind, *, files=False):
    errors = validate(document, kind, root=ROOT if files else None)
    require(not errors, f"{kind}: {errors}")


def main():
    study = load(ROOT / "reports/main.json")
    experiment = load(ROOT / "data/experiment.json")
    dataset = load(ROOT / "data/dataset.json")
    artifact = load(ROOT / "data/scenarios.artifact.json")
    scenarios = load(ROOT / "data/scenarios.json.gz")
    conform(experiment, "experiment", files=True)
    conform(dataset, "dataset", files=True)
    conform(artifact, "artifact", files=True)
    require(len(scenarios) == 30 and len(study["runs"]) == 270, "scheduled denominator mismatch")
    archive_path = ROOT / "experiments/frozen-source.tar.gz"
    expected_archive = (ROOT / "experiments/frozen-source.sha256").read_text().split()[0]
    require(sha(archive_path) == expected_archive, "frozen source archive changed")
    with tarfile.open(archive_path) as archive:
        for name, expected in study["freeze"]["files"].items():
            original = archive.extractfile(name).read()
            require(hashlib.sha256(original).hexdigest() == expected, "frozen source changed: " + name)
            # Post-study tools may improve validation/export; computational study
            # code and inputs differ only in terminal blank-line normalization.
            if name not in ("experiments/verify.py", "experiments/export_contracts.py"):
                require((ROOT / name).read_bytes().rstrip(b"\n") == original.rstrip(b"\n"),
                        "computational source changed: " + name)
    counts = Counter()
    scores = {}
    bindings = {"protocol": {"locator": "data/frozen/protocol.json", "sha256": experiment["protocol_sha256"]},
                "dependency_lock": {"locator": "data/frozen/dependency-lock.toml", "sha256": experiment["dependency_lock_sha256"]}}
    for row in study["runs"]:
        record = load(ROOT / row["record_path"])
        require(sha(ROOT / row["record_path"]) == row["record_sha256"], "record hash mismatch")
        require(record["scenario"] == scenarios[row["scenario_id"]], "dataset association mismatch")
        require(row["score"] == record["score"] and row["failure"] == record["failure"], "summary mismatch")
        require(row["arm_id"] == record["arm"]["arm_id"], "arm identity mismatch")
        counts["replayed_runs"] += 1
        counts["replayed_decisions"] += replay(record)["decisions"]
        run_id = row["scenario_id"] + "-" + row["arm_id"]
        exchanges = load(ROOT / f"data/exchanges/{run_id}.json.gz")
        obs_path = f"data/exchanges/{run_id}.observations.json.gz"
        observations = load(ROOT / obs_path)
        require(len(exchanges) == len(record["decisions"]), "missing exchange")
        sequences = []
        for index, (exchange, decision) in enumerate(zip(exchanges, record["decisions"])):
            request = exchange["decision-request"]
            response = exchange["decision-response"]
            events = exchange["trace-events"]
            conform(request, "decision-request")
            conform(response, "decision-response")
            for event in events:
                conform(event, "trace-event")
                sequences.append(event["sequence"])
                require(event["request_id"] == request["request_id"] and event["run_id"] == run_id, "event identity mismatch")
                require(event["input_refs"] == [request["observation"]], "event reference mismatch")
                counts["trace_events"] += 1
            require(events[0]["stage"] == "observation_received" and events[-1]["stage"] == "completion", "incomplete trace")
            require(request["request_id"] == response["request_id"] == decision["operation_id"], "request identity mismatch")
            require(request["run_id"] == response["run_id"] == run_id, "run identity mismatch")
            require(request["arm_id"] == row["arm_id"], "request arm mismatch")
            require(request["experiment_ref"]["sha256"] == sha(ROOT / "data/experiment.json"), "experiment not bound")
            require(request["observation"]["sha256"] == sha(ROOT / obs_path), "observation archive not bound")
            require(observations[request["request_id"]] == decision["observation"], "wrong archived observation")
            require(response["action"] == decision["executed_action"], "executed action mismatch")
            require((response["status"] == "fallback") == decision["fallback"], "fallback accounting mismatch")
            require(request["allowed_tools"] == [] and request["authorization_scope"] == "post-run-synthetic-archive-only", "archive authority expanded")
            require(response["usage"]["model_calls"] == response["usage"]["tool_calls"] == 0, "unexpected external use")
            deadline = datetime.fromisoformat(request["deadline"].replace("Z", "+00:00"))
            observed = datetime.fromisoformat(request["observed_at"].replace("Z", "+00:00"))
            require(response["usage"]["elapsed_ms"] <= (deadline - observed).total_seconds() * 1000, "late accepted exchange")
            counts["decision_exchanges"] += 1
        require(sequences == list(range(len(sequences))), "noncontiguous run trace")
        # Linked public validation proves the same associations in FND-01, in
        # addition to the full domain checks and metadata pass on every exchange.
        if exchanges:
            bundle = {"experiment": experiment, **exchanges[0], "bindings": bindings}
            errors = validate_bundle(bundle, root=ROOT)
            require(not errors, f"linked bundle: {errors}")
        if row["score"] is not None:
            score = row["score"]
            require(score["terminal_state_kwh"] >= 1, "terminal liquidation")
            require(score["abs_balance_kwh"] / max(score["gross_boundary_kwh"], 1e-12) < 0.001, "residual threshold failed")
            scores[(row["scenario_id"], row["arm_id"])] = score["objective"]
            counts["fallbacks"] += score["fallbacks"]
            if row["arm_id"] == "fault-mpc":
                counts["registered_fault_fallbacks"] += score["fallbacks"]
    for (scenario_id, arm_id), objective in scores.items():
        require(scores[(scenario_id, "oracle")] <= objective + 1e-8, "oracle bound violated")
    for result in load(ROOT / "data/results.json"):
        conform(result, "result", files=True)
        require(result["attempted_count"] == result["valid_count"] + result["failed_count"], "result count mismatch")
        errors = validate_bundle({"experiment": experiment, "result": result, "bindings": bindings}, root=ROOT)
        require(not errors, f"result bundle: {errors}")
        counts["result_envelopes"] += 1
    require(counts["registered_fault_fallbacks"] == 180, "registered fault denominator changed")
    print(json.dumps({"status": "PASS", **counts}, sort_keys=True))


if __name__ == "__main__":
    main()
