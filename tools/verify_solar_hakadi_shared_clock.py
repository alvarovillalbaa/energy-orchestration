"""Verify the frozen JSON-only timing transfer in a Gitless stage."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/solar-hakadi-shared-clock-v1"


def verify(freeze_pin, study_pin, runtimes, *, study=STUDY, runner="run_shared_clock_join.py",
           pin_error="pinned dispatch shared-clock"):
    freeze, result = study / "freeze.json", study / "results/study.json"
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned timing transfer")
    method = read(freeze)
    files = {WORKSPACE / n: h for n,h in method["binding_sha256"].items()}
    files.update({study / n: h for n,h in method["files_sha256"].items()})
    first = study / "results/first-attempt.json"
    files.update({freeze: freeze_pin, result: study_pin, first: digest(first)})
    size = sum(path.stat().st_size for path in files)
    need(size < 2*1024**2, "bounded stage")
    with TemporaryDirectory(prefix="en03-shared-clock-", dir="/private/tmp") as temp:
        stage = Path(temp)
        for src, pin in files.items():
            path = src.relative_to(WORKSPACE)
            need(src.resolve() == src and path.parts[0] in {"energy-orchestration", "storage-density"}
                 and ".git" not in path.parts and digest(src) == pin, "confined pinned artifacts")
            need(path.parts[0] != "storage-density" or src.suffix == ".json", "only producer JSON")
            dest = stage / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dest)
            need(digest(dest) == pin, "same staged input")
        need({p.name for p in stage.iterdir()} == {"energy-orchestration", "storage-density"}
             and not any(stage.rglob(".git")), "two Gitless repositories")
        entry = str((study / runner).relative_to(WORKSPACE))
        outputs = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)
            need(got.returncode == 0, got.stderr)
            outputs[action] = got.stdout.strip()
            cmd[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            need(bad.returncode != 0 and pin_error in bad.stderr, "incorrect pin refused")
    audit = json.loads(outputs["audit"])
    need(outputs["replay"] == audit["study_sha256"] == study_pin and audit["status"] == "PASS", "same consumer result")
    need(not stage.exists() and all(digest(src) == h for src,h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "producer_json_only": True, "gitless": True, "source_files": len(files),
            "logical_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "wrong_pin_controls": {"replay": "freeze", "audit": "study"}, "denial_probes_per_process": 8,
            "files_sha256": {str(src.relative_to(WORKSPACE)): h for src,h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    a = cli.parse_args()
    print(json.dumps(verify(a.freeze_sha256, a.study_sha256, {"replay": a.replay_python, "audit": a.audit_python}),
                     sort_keys=True, indent=2))
