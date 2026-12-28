"""Verify exact wind import minima in a bounded three-owner source tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, ROOTS, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/thermal-wind-import-v1"
AUDIT = OWNER / "successors/thermal-wind-import-v1.0.1"
RECEIPT = OWNER / "docs/results/2026/12-02/thermal-wind-outage-verification.json"


def verify(freeze_pin, study_pin, audit_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned wind import freeze")
    method = read(freeze)
    pin = method["parent_outage_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned fixed-cap outage receipt")
    files = {WORKSPACE / p: h for p, h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    wrapper_file = tool.with_name("verify_no_preview_export.py")
    files.update({RECEIPT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(first), tool: digest(tool), wrapper_file: digest(wrapper_file)})
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    audit_freeze = AUDIT / "freeze.json"
    need(digest(audit_freeze) == audit_pin, "pinned corrected audit freeze")
    files[audit_freeze] = audit_pin
    files.update({AUDIT / n: h for n, h in read(audit_freeze)["files_sha256"].items()})
    for path, expected in files.items():
        relative = path.relative_to(WORKSPACE)
        need(path.resolve() == path and relative.parts[0] in ROOTS and ".git" not in relative.parts
             and digest(path) == expected, "verified confined input")
    size = sum(p.stat().st_size for p in files)
    need(size <= 28 * 1024**2, "bounded hardlinked input stage")

    independent, controls = None, {}
    with TemporaryDirectory(prefix="en03-wind-import-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src.relative_to(WORKSPACE)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            need(digest(path) == expected, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == ROOTS and not any(stage.rglob(".git")), "three Gitless owners")
        for action, runtime in runtimes.items():
            path = AUDIT / "launch_audit.py" if action == "audit" else STUDY / "run_import.py"
            entry = str(path.relative_to(WORKSPACE))
            audit_args = ["--audit-freeze-sha256", audit_pin] if action == "audit" else []
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, action,
                   *audit_args, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                independent = json.loads(got.stdout)
                need(independent["status"] == "PASS" and independent["study_sha256"] == study_pin
                     and independent["audit_freeze_sha256"] == audit_pin, "same independent audit")
                bad_launcher = cmd.copy()
                bad_launcher[bad_launcher.index("--audit-freeze-sha256")+1] = "0"*64
                refused = subprocess.run(bad_launcher, cwd=stage, text=True, capture_output=True, timeout=30)
                need(refused.returncode != 0 and "pinned audit launcher" in refused.stderr, "incorrect audit pin unexpectedly admitted")
                controls["audit_launcher"] = "wrong audit pin rejected"
                cmd[-1] = "0"*64
                controls[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical import replay")
                cmd[-3] = "0"*64
                controls[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "wrong study or freeze hash unexpectedly admitted")
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "audit_freeze_sha256": audit_pin, "exact_replay": True,
        "independent_audit": independent, "wrong_pin_controls": controls, "source_files": len(files), "logical_bytes": size,
        "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(ROOTS),
        "denial_probes_per_process": 8, "files_sha256": {str(src.relative_to(WORKSPACE)): h for src, h in files.items()},
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--audit-freeze-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    receipt = verify(args.freeze_sha256, args.study_sha256, args.audit_freeze_sha256,
                     {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(receipt, sort_keys=True, indent=2))
