"""Load the immutable wind import audit by path after binding its first result."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.with_name("thermal-wind-import-v1")
sys.path.insert(0, str(ORIGINAL))
import run_import as study

FREEZE = HERE / "freeze.json"
FILES = ("README.md", "first-audit-failure.json", "launch_audit.py")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    study.arguments(cli)
    cli.add_argument("action", choices=("seal", "audit"))
    cli.add_argument("--audit-freeze-sha256")
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, context, anchors, inherited, method = study.bind(args.thermal_root, args.solar_root)
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    saved = study.OUT / "study.json"
    study.need(study.digest(study.FREEZE) == args.freeze_sha256 and study.read(study.FREEZE) == method,
               "pinned first wind import method")
    study.need(study.read(study.OUT / "first-attempt.json") == marker and study.digest(saved) == args.study_sha256,
               "pinned first wind import outcome")
    launcher = {
        "audit_version": "1.0.1", "parent_freeze_sha256": args.freeze_sha256, "parent_study_sha256": args.study_sha256,
        "audit_sha256": method["files_sha256"]["audit_import.py"], "files_sha256": {p: study.digest(HERE / p) for p in FILES},
    }
    if args.action == "seal":
        study.claim(FREEZE, launcher)
        print(study.digest(FREEZE))
        return
    study.need(study.read(FREEZE) == launcher and study.digest(FREEZE) == args.audit_freeze_sha256, "pinned audit launcher")
    audit_path = ORIGINAL / "audit_import.py"
    study.need(study.digest(audit_path) == launcher["audit_sha256"], "pinned original audit module")
    spec = spec_from_file_location("en03_wind_import_v1_audit", audit_path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    checks = module.audit(plan, context, anchors, inherited, study.read(saved), marker, args.thermal_root)
    sys.stdout.buffer.write(study.encode(checks | marker | {
        "study_sha256": args.study_sha256, "audit_freeze_sha256": args.audit_freeze_sha256, "audit_version": "1.0.1",
    }))


if __name__ == "__main__":
    main()
