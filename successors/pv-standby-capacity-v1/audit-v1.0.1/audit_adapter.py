"""Load the pinned v1 audit without shadowing the inherited run module."""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
FILES = ("README.md", "protocol.json", "first-audit-refusal.json", "audit_adapter.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "first-attempt.json"
RESULT = HERE / "result.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def sources(plan):
    parent_freeze = SOURCE / "freeze.json"
    need(digest(parent_freeze) == plan["source_freeze_sha256"], "source freeze pin")
    need(digest(SOURCE / "results/study.json") == plan["source_study_sha256"], "source study pin")
    snapshot = json.loads(parent_freeze.read_bytes())
    need(snapshot["study"] == plan["source_study"], "source study")
    for name, pin in snapshot["files_sha256"].items():
        need(digest(SOURCE / name) == pin, f"source method pin {name}")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SOURCE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def audit(plan, freeze_pin):
    need("run" not in sys.modules, "use the standalone audit entry point")
    sys.path.insert(0, str(SOURCE))
    try:
        runner = load("standby_capacity_v1_runner", "run.py")
        sys.modules["run"] = runner
        try:
            original = load("standby_capacity_v1_independent", "audit.py")
        finally:
            del sys.modules["run"]
    finally:
        sys.path.pop(0)
    plan_v1 = runner.read(SOURCE / "protocol.json")
    source_pin = plan["source_freeze_sha256"]
    data = runner.replay_input(plan_v1, source_pin, plan["source_study_sha256"])
    checked = original.audit(plan_v1, data, source_pin)
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "source_study_sha256": plan["source_study_sha256"],
            "status": "PASS", "checks": checked}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = json.loads((HERE / "protocol.json").read_bytes())
    sources(plan)
    record = {"study": plan["study"], "before_corrected_audit": True,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "seal":
        need(not ATTEMPT.exists() and not RESULT.exists(), "audit version already attempted")
        claim(FREEZE, record)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and FREEZE.read_bytes() == encode(record), "audit freeze pin and method")
    marker = {"study": plan["study"], "freeze_sha256": pin, "state": "exclusive_first_audit"}
    if args.action == "capture":
        need(not RESULT.exists(), "audit version already captured")
        claim(ATTEMPT, marker)
        claim(RESULT, audit(plan, pin))
    else:
        need(ATTEMPT.read_bytes() == encode(marker), "audit first attempt")
        need(RESULT.read_bytes() == encode(audit(plan, pin)), "byte-identical audit replay")
    print(RESULT.read_text().strip())
    print(digest(RESULT))


if __name__ == "__main__":
    main()
