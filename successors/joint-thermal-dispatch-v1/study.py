"""Exclusive source/input seals, first registered selection and exact replay."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
sys.path.insert(0, str(HERE))
import optimizer as model


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    names = ("README.md", "protocol.json", "input-contract.json", "optimizer.py", "study.py",
             "tests/test_optimizer.py", "tests/test_admission_gate.py", "tests/test_study.py", "development-checks.json")
    return {name: sha(HERE / name) for name in names}


def freeze():
    model.input_contract()
    value = {"schema": "en03-joint-thermal-source-freeze/1.0.0", "files": inventory(),
             "native_sources": model.NATIVE_PINS, "input_contract_sha256": model.INPUT_CONTRACT_SHA256,
             "registration": "Local exploratory source/matrix seal after unit fixtures and same-team review, before upstream registered graph capture. No committed/blinded or empirical preregistration.",
             "source_copy_bytes": 0}
    write_new(HERE / "freeze.json", value)


def freeze_check():
    value = model.strict_json((HERE / "freeze.json").read_bytes())
    model.require(value["files"] == inventory() and value["native_sources"] == model.NATIVE_PINS and
                  value["input_contract_sha256"] == model.INPUT_CONTRACT_SHA256, "frozen source/protocol changed")
    model.input_contract()


def write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(model.canonical(value) + b"\n")


def read_admission(path):
    model.require(path.is_file() and path.stat().st_size <= model.MAX_INPUT_BYTES, "bounded admission file required")
    with path.open("rb") as stream:
        raw = stream.read(model.MAX_INPUT_BYTES + 1)
    model.require(len(raw) <= model.MAX_INPUT_BYTES, "admission grew beyond bound")
    return raw


def envelope(path, value):
    return {"schema_version": "0.1.0", "artifact_id": "EN-03:" + value["run_id"], "project_id": "EN-03",
            "artifact_type": "JointThermalDispatchComparison", "producer_version": model.VERSION,
            "payload_path": path.name, "payload_sha256": sha(path), "payload_schema": model.VERSION,
            "evidence_class": "simulated", "units": {"power": "kW", "electrical_energy": "kWh",
                "thermal_energy": "kWh_th", "temperature": "degC", "time": "UTC"},
            "provenance": {"source_refs": ["en03-joint-thermal-dispatch-v1"],
                "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "producer_revision": model.IMPLEMENTATION_SHA256,
                "parent_artifact_ids": ["EN-05:" + value["admission_id"]]},
            "limitations": ["Exact optimization on a declared finite graph with stored binary64 weights; no continuous or measured-plant optimum.",
                "Reused invented schedules known at start; strict model gaps are exploratory, not independent confirmation or operating authority."]}


def validate_envelope(artifact, path, value):
    expected = {"schema_version": "0.1.0", "artifact_id": "EN-03:" + value["run_id"], "project_id": "EN-03",
                "artifact_type": "JointThermalDispatchComparison", "producer_version": model.VERSION,
                "payload_path": path.name, "payload_sha256": sha(path), "payload_schema": model.VERSION,
                "evidence_class": "simulated"}
    model.require(all(artifact.get(key) == item for key, item in expected.items()) and
                  artifact["provenance"]["producer_revision"] == model.IMPLEMENTATION_SHA256 and
                  artifact["provenance"]["parent_artifact_ids"] == ["EN-05:" + value["admission_id"]],
                  "dispatch envelope domain/source/payload identity changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "seal", "run", "replay"))
    parser.add_argument("--admission", type=Path)
    parser.add_argument("--seal", type=Path)
    parser.add_argument("--seal-sha256")
    parser.add_argument("--decision-time", help="Explicit logical simulated UTC selection clock, not calendar authorization")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.operation == "freeze":
        freeze()
        print(json.dumps({"status": "computational_source_frozen", "source_files_copied": 0}))
        return
    freeze_check()
    if args.admission is None or args.out is None:
        parser.error("seal/run/replay require --admission and --out")
    if args.operation in ("seal", "run"):
        model.require(not args.out.exists(), "refusing first evidence overwrite")
    raw = read_admission(args.admission)
    if args.operation == "seal":
        seal = model.register_input(raw)
        write_new(args.out, seal)
        print(json.dumps({"seal_canonical_sha256": model.digest(seal), "seal_file_sha256": sha(args.out)}))
        return
    if args.seal is None or args.seal_sha256 is None or args.decision_time is None:
        parser.error("run/replay require --seal, separately trusted --seal-sha256 and explicit --decision-time")
    sidecar = args.out.with_name(args.out.name + ".artifact.json")
    if args.operation == "run":
        model.require(not sidecar.exists(), "refusing first envelope overwrite")
    seal = model.strict_json(args.seal.read_bytes())
    protocol = model.strict_json((HERE / "protocol.json").read_bytes())
    report = lambda item: print(json.dumps({"progress": item}, sort_keys=True), flush=True)
    value = model.evaluate_registered(raw, seal, args.seal_sha256, args.decision_time, protocol, progress=report)
    if args.operation == "replay":
        model.require(args.out.read_bytes() == model.canonical(value) + b"\n", "first complete dispatch bytes changed")
        artifact = model.strict_json(sidecar.read_bytes())
        validate_envelope(artifact, args.out, value)
    else:
        write_new(args.out, value)
        write_new(sidecar, envelope(args.out, value))
    print(json.dumps({"run_id": value["run_id"], "processed_rows": value["processed_rows"],
                      "full_service_rows": value["full_service_rows"],
                      "finite_graph_infeasible_rows": value["finite_graph_infeasible_rows"],
                      "error_conditions": value["error_conditions"]}, sort_keys=True))
    if value["error_conditions"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
