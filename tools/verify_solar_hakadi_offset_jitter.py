"""Audit the timing comparison with pinned producer JSON in a Gitless stage."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/solar-hakadi-offset-jitter-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned timing comparison")
    method = read(freeze)
    files = {WORKSPACE / n: h for n, h in method["binding_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first, script = STUDY / "results/first-attempt.json", Path(__file__).resolve()
    wrapper = script.with_name("verify_no_preview_export.py")
    files.update({freeze: freeze_pin, result: study_pin, first: digest(first), script: digest(script), wrapper: digest(wrapper)})
    size = sum(path.stat().st_size for path in files)
    need(size < 2*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en03-offset-jitter-", dir="/private/tmp") as temp:
        stage = Path(temp)
        for src, pin in files.items():
            path = src.relative_to(WORKSPACE)
            need(src.resolve() == src and path.parts[0] in {"energy-orchestration", "storage-density"}
                 and ".git" not in path.parts and digest(src) == pin, "confined pinned inputs")
            need(path.parts[0] != "storage-density" or src.suffix == ".json", "only pinned storage JSON")
            dest = stage/path
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dest)
            need(digest(dest) == pin, "same staged bytes")
        need({p.name for p in stage.iterdir()} == {"energy-orchestration", "storage-density"}
             and not any(stage.rglob(".git")), "two Gitless repositories")
        entry = str((STUDY / "run_offset_jitter_join.py").relative_to(WORKSPACE))
        outcomes = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)
            need(got.returncode == 0, got.stderr)
            outcomes[action] = got.stdout.strip()
            cmd[-3 if action == "replay" else -1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            need(bad.returncode != 0 and "pinned dispatch timing" in bad.stderr, "incorrect pin refused")
    audit = json.loads(outcomes["audit"])
    need(outcomes["replay"] == audit["study_sha256"] == study_pin and audit["status"] == "PASS", "exact consumer audit")
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "producer_json_only": True, "gitless": True, "source_files": len(files),
            "logical_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "wrong_pin_controls": {"replay": "freeze", "audit": "study"}, "denial_probes_per_process": 8,
            "files_sha256": {str(p.relative_to(WORKSPACE)): h for p, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    a = cli.parse_args()
    print(json.dumps(verify(a.freeze_sha256, a.study_sha256, {"replay": a.replay_python, "audit": a.audit_python}),
                     sort_keys=True, indent=2))
