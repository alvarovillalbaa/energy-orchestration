"""Verify wind-floor evidence in a bounded three-repository Gitless export."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, ROOTS, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/thermal-pv-wind-floor-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-no-preview-verification.json"


def files_to_stage(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned wind-floor freeze")
    method = read(freeze)
    need(digest(RECEIPT) == method["no_preview_receipt_sha256"], "pinned no-preview receipt")
    paths = {WORKSPACE / p: h for p, h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    paths.update({RECEIPT: method["no_preview_receipt_sha256"], freeze: freeze_pin,
                  STUDY / "results/study.json": study_pin, first: digest(first)})
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    tool = Path(__file__).resolve()
    paths[tool] = digest(tool)
    return paths


def verify(freeze_pin, study_pin, runtimes):
    files = files_to_stage(freeze_pin, study_pin)
    size = sum(p.stat().st_size for p in files)
    need(size <= 28 * 1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en03-wind-floor-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in files.items():
            relative = src.relative_to(WORKSPACE)
            need(src.resolve() == src and relative.parts[0] in ROOTS and ".git" not in relative.parts
                 and digest(src) == pin, "verified confined source")
            dst = stage / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == ROOTS and all(not (stage / r / ".git").exists() for r in ROOTS),
             "all three Gitless repositories")
        audit, negatives = None, {}
        entry = str((STUDY / "run_wind_floor.py").relative_to(WORKSPACE))
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0" * 64
                negatives[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical wind-floor replay")
                cmd[-3] = "0" * 64
                negatives[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash unexpectedly admitted")
            print(f"Gitless wind-floor {action} passed", file=sys.stderr, flush=True)
    need(not Path(tmp).exists() and all(digest(src) == pin for src, pin in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "wrong_pin_controls": negatives, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(ROOTS),
            "denial_probes_per_process": 8,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256": {str(src.relative_to(WORKSPACE)): h for src, h in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
