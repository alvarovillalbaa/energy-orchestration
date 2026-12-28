"""Verify the lossy stock consumer with only the declared producer files."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

STUDY = OWNER/"successors/solar-sodium-lossy-stock-v1"
RECEIPT = OWNER/"docs/results/2026/12-02/solar-sodium-duration-verification.json"


def verify(freeze_pin,study_pin,runtimes):
    freeze = STUDY/"freeze.json"
    need(digest(freeze)==freeze_pin,"pinned lossy stock consumer method")
    method = read(freeze)
    pin = method["ideal_receipt_sha256"]
    need(digest(RECEIPT)==pin,"pinned ideal consumer receipt")
    files = {WORKSPACE/p:h for p,h in read(RECEIPT)["files_sha256"].items()}
    solar = WORKSPACE/"solar-capture"
    producer = method["solar"]
    files.update({solar/producer["study_path"]:producer["study_sha256"],
                  solar/producer["receipt_path"]:producer["receipt_sha256"]})
    first = STUDY/"results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({RECEIPT:pin,freeze:freeze_pin,STUDY/"results/study.json":study_pin,
                  first:digest(first),tool:digest(tool)})
    files.update({STUDY/n:h for n,h in method["files_sha256"].items()})
    owners = {"energy-orchestration","solar-capture","storage-density"}
    for path,expected in files.items():
        relative = path.relative_to(WORKSPACE)
        need(path.resolve()==path and relative.parts[0] in owners and ".git" not in relative.parts
             and digest(path)==expected,"verified confined input")
    size = sum(path.stat().st_size for path in files)
    need(size<=1024**2,"bounded producer and consumer input stage")
    results,controls = {},{}
    with TemporaryDirectory(prefix="en03-solar-sodium-lossy-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,expected in files.items():
            path = stage/src.relative_to(WORKSPACE)
            path.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,path)
            need(digest(path)==expected,"same staged source bytes")
        need({p.name for p in stage.iterdir()}==owners and not any(stage.rglob(".git")),"three Gitless owners")
        entry = str((STUDY/"run_screen.py").relative_to(WORKSPACE))
        for action,runtime in runtimes.items():
            cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(WORKSPACE),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=60)
            need(got.returncode==0,got.stderr)
            output = json.loads(got.stdout)
            need(output["action"]==action and output["status"]=="PASS" and output["study_sha256"]==study_pin,
                 "same verified replay or independent arithmetic")
            results[action] = output
            idx,label = (-1,"study") if action=="audit" else (-3,"freeze")
            cmd[idx] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode!=0 and "pinned" in bad.stderr,"wrong pin rejected")
            controls[action] = f"wrong {label} pin rejected"
    need(not stage.exists() and all(digest(src)==h for src,h in files.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":results["audit"],"replay":results["replay"],"wrong_pin_controls":controls,
            "source_files":len(files),"logical_bytes":size,"payload_bytes_copied":0,"gitless":True,
            "temporary_export_removed":True,"staged_owners":sorted(owners),"denial_probes_per_process":8,
            "files_sha256":{str(src.relative_to(WORKSPACE)):h for src,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
