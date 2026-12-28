"""Reproduce the integer sizing screen from isolated, pinned artifacts."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER/"successors/solar-hakadi-string-count-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY/"freeze.json"
    need(digest(freeze) == freeze_pin, "pinned string-count method")
    method = read(freeze)
    files = {STUDY/n: h for n, h in method["files_sha256"].items()}
    for data in method["inputs"].values():
        files.update({WORKSPACE/data["owner"]/data[k]: data[k+"_sha256"] for k in ("receipt", "study")})
    reader = method["reader"]
    first = STUDY/"results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({freeze: freeze_pin, first: digest(first), STUDY/"results/study.json": study_pin,
                  OWNER/reader["path"]: reader["sha256"], tool: digest(tool)})
    owners = {"energy-orchestration", "solar-capture", "storage-density"}
    for path, h in files.items():
        need(path.resolve() == path and path.is_relative_to(WORKSPACE) and path.relative_to(WORKSPACE).parts[0] in owners
             and ".git" not in path.relative_to(WORKSPACE).parts and digest(path) == h, "confined verified input")
    size = sum(path.stat().st_size for path in files)
    need(size <= 1024**2, "bounded artifact-only source stage")
    with TemporaryDirectory(prefix="en03-solar-hakadi-count-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, h in files.items():
            path = stage/src.relative_to(WORKSPACE)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            need(digest(path) == h, "pinned staged input")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")), "three Gitless owners")
        entry = str((STUDY/"run_count.py").relative_to(WORKSPACE))
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "independent count and frontier audit")
                index = -3
            else:
                need(got.stdout.strip() == study_pin, "byte-identical integer screen")
                index = -1
            cmd[index] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect input pin refused")
    need(not stage.exists() and all(digest(path) == h for path, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "wrong_pin_controls": {"replay": "study", "audit": "freeze"},
            "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(owners),
            "denial_probes_per_process": 8, "files_sha256": {str(p.relative_to(WORKSPACE)): h for p, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
