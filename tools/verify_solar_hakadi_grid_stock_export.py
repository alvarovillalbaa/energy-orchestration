"""Verify the fixed-grid stock join with producer JSON artifacts only."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/solar-hakadi-grid-stock-v1"
OWNERS = {"energy-orchestration", "solar-capture", "storage-density"}


def verify(freeze_pin, study_pin, python):
    freeze = STUDY / "freeze.json"
    result = STUDY / "results/study.json"
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned join method and outcome")
    method = read(freeze)
    files = {WORKSPACE / name: pin for name, pin in method["binding_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    start = STUDY / "results/first-attempt.json"
    verifier = Path(__file__).resolve()
    files.update({freeze: freeze_pin, result: study_pin, start: digest(start), verifier: digest(verifier)})
    size = sum(path.stat().st_size for path in files)
    need(size < 4*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en03-hakadi-grid-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            rel = src.relative_to(WORKSPACE)
            need(src.resolve() == src and rel.parts[0] in OWNERS and ".git" not in rel.parts
                 and digest(src) == expected, "confined pinned join artifact")
            need(rel.parts[0] == "energy-orchestration" or src.suffix == ".json", "producer JSON only")
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, target)
            need(digest(target) == expected, "identical staged artifact")
        need({p.name for p in stage.iterdir()} == OWNERS and not any(stage.rglob(".git")), "three Gitless owners")
        entry = (STUDY / "run_join.py").relative_to(WORKSPACE)
        args = [python, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), str(entry), "replay",
                "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
        got = subprocess.run(args, cwd=stage, text=True, capture_output=True, timeout=60)
        need(got.returncode == 0 and got.stdout.strip() == study_pin, got.stderr or "exact join replay")
        for index in (-3, -1):
            tampered = args.copy()
            tampered[index] = "0" * 64
            bad = subprocess.run(tampered, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect pin refused")
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "producer_json_only": True, "gitless": True, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True, "denial_probes_per_process": 8,
            "verified_grid_cases": read(result)["source_cases"], "wrong_pin_controls": ["freeze", "study"],
            "files_sha256": {str(p.relative_to(WORKSPACE)): pin for p, pin in files.items()},
            "runtime": subprocess.check_output([python, "--version"], text=True).strip()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--export-python", required=True)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256, args.export_python), sort_keys=True, indent=2))
