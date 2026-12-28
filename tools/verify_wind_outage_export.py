"""Verify exact wind-outage budgets in a bounded three-owner source tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, ROOTS, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/thermal-wind-outage-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-wind-floor-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned wind outage freeze")
    method = read(freeze)
    pin = method["wind_floor_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned wind-floor receipt")
    files = {WORKSPACE / p:h for p,h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({RECEIPT:pin, freeze:freeze_pin, STUDY / "results/study.json":study_pin,
                  first:digest(first), tool:digest(tool)})
    files.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    for path, expected in files.items():
        relative = path.relative_to(WORKSPACE)
        need(path.resolve() == path and relative.parts[0] in ROOTS and ".git" not in relative.parts
             and digest(path) == expected, "verified confined input")
    size = sum(p.stat().st_size for p in files)
    need(size <= 28 * 1024**2, "bounded hardlinked input stage")

    independent, controls = None, {}
    with TemporaryDirectory(prefix="en03-wind-outage-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src.relative_to(WORKSPACE)
            path.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,path)
            need(digest(path) == expected, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == ROOTS and not any(stage.rglob(".git")), "all three Gitless repositories")
        entry = str((STUDY / "run_outage.py").relative_to(WORKSPACE))
        for action,runtime in runtimes.items():
            cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(WORKSPACE),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=300)
            need(got.returncode == 0,got.stderr)
            if action == "audit":
                independent = json.loads(got.stdout)
                need(independent["status"] == "PASS" and independent["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                controls[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical outage replay")
                cmd[-3] = "0"*64
                controls[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr,"wrong study or freeze hash unexpectedly admitted")
            print(f"Gitless wind outage {action} passed",file=sys.stderr,flush=True)
    need(not stage.exists() and all(digest(src) == h for src,h in files.items()), "stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":independent,"wrong_pin_controls":controls,"source_files":len(files),"logical_bytes":size,
            "payload_bytes_copied":0,"gitless":True,"temporary_export_removed":True,"staged_owners":sorted(ROOTS),
            "denial_probes_per_process":8,"files_sha256":{str(src.relative_to(WORKSPACE)):h for src,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
