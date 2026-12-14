"""Verify the archive dispatch join with only pinned producer JSON."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER / "successors/solar-hakadi-offset-power-v1"


def verify(freeze_pin, study_pin, replay_python, audit_python):
    freeze = STUDY / "freeze.json"
    result = STUDY / "results/study.json"
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned source join")
    method = read(freeze)
    files = {WORKSPACE / name: pin for name,pin in method["binding_sha256"].items()}
    files.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    script = Path(__file__).resolve()
    files.update({freeze:freeze_pin, result:study_pin, first:digest(first), script:digest(script)})
    roots = {"energy-orchestration","storage-density"}
    size = sum(path.stat().st_size for path in files)
    need(size < 2*1024**2, "bounded hardlinked verification stage")
    with TemporaryDirectory(prefix="en03-offset-power-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,expected in files.items():
            path = src.relative_to(WORKSPACE)
            need(src.resolve() == src and path.parts[0] in roots and ".git" not in path.parts
                 and digest(src) == expected, "confined verified inputs")
            need(path.parts[0] == "energy-orchestration" or src.suffix == ".json", "only producer JSON imported")
            dst = stage/path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            need(digest(dst) == expected,"identical staged input")
        need({p.name for p in stage.iterdir()} == roots and not any(stage.rglob(".git")), "two Gitless repositories")
        entry = str((STUDY/"run_join.py").relative_to(WORKSPACE))
        outputs = {}
        for action,runtime,index in (("replay",replay_python,-3),("audit",audit_python,-1)):
            args = [runtime,"-I","-S","-B","-c",WRAPPER,str(WORKSPACE),entry,action,
                    "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(args,cwd=stage,text=True,capture_output=True,timeout=60)
            need(got.returncode == 0,got.stderr)
            outputs[action] = got.stdout.strip()
            args[index] = "0"*64
            bad = subprocess.run(args,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr,"incorrect pin refused")
    audit = json.loads(outputs["audit"])
    need(outputs["replay"] == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "exact replay and independently checked witness comparisons")
    need(not stage.exists() and all(digest(src) == expected for src,expected in files.items()), "stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":audit,"producer_json_only":True,"gitless":True,"source_files":len(files),
            "logical_bytes":size,"payload_bytes_copied":0,"temporary_export_removed":True,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"},"denial_probes_per_process":8,
            "files_sha256":{str(p.relative_to(WORKSPACE)):h for p,h in files.items()},
            "runtimes":{key:subprocess.check_output([p,"--version"],text=True).strip()
                        for key,p in (("replay",replay_python),("audit",audit_python))}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256",required=True)
    parser.add_argument("--study-sha256",required=True)
    parser.add_argument("--replay-python",required=True)
    parser.add_argument("--audit-python",required=True)
    args = parser.parse_args()
    proof = verify(args.freeze_sha256,args.study_sha256,args.replay_python,args.audit_python)
    print(json.dumps(proof,indent=2,sort_keys=True))
