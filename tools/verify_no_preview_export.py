"""Verify the frozen no-preview study in a bounded three-repository export."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

OWNER = Path(__file__).resolve().parents[1]
WORKSPACE = OWNER.parent
STUDY = OWNER / "successors/thermal-pv-no-preview-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-total-import-verification.json"
MANIFEST = "successors/thermal-pv-total-import-v1/results/export-manifest.json"
ROOTS = {"energy-orchestration", "solar-capture", "demand-flexibility"}

WRAPPER = r'''
import os, pathlib, runpy, socket, sys
origin, entry, *args = sys.argv[1:]
workspace = pathlib.Path(origin)
script = pathlib.Path(entry).resolve()
sys.path.insert(0, str(script.parent))
deny = {'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.chmod', 'os.utime',
        'os.link', 'os.symlink', 'os.truncate', 'os.system', 'subprocess.Popen', 'os.posix_spawn', 'os.fork'}

def original(path):
    return isinstance(path, (str, bytes, os.PathLike)) and pathlib.Path(os.fsdecode(path)).resolve().is_relative_to(workspace)

def guard(event, args):
    if event.startswith('socket.') or event in deny:
        raise PermissionError(event)
    if event == 'open':
        path, _, flags = args
        if original(path) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise PermissionError(event)
    if event in ('os.listdir', 'os.scandir') and original(args[0]):
        raise PermissionError(event)

sys.addaudithook(guard)
for probe in (socket.socket, lambda: socket.getaddrinfo('example.invalid', 443),
              lambda: (workspace / 'energy-orchestration' / 'README.md').read_bytes(),
              lambda: (workspace / 'solar-capture' / 'README.md').read_bytes(),
              lambda: (workspace / 'demand-flexibility' / 'README.md').read_bytes(),
              lambda: pathlib.Path('probe').write_bytes(b'x'),
              lambda: pathlib.Path('probe-dir').mkdir(), lambda: os.system(':')):
    try:
        probe()
    except PermissionError:
        continue
    raise RuntimeError('isolation probe allowed')
sys.argv = [str(script), *args]
runpy.run_path(str(script), run_name='__main__')
'''


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def files_to_stage(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned no-preview method")
    method = read(freeze)
    need(digest(RECEIPT) == method["total_import_receipt_sha256"], "pinned preceding evidence")
    prior = read(RECEIPT)["files_sha256"]
    need(digest(OWNER / MANIFEST) == prior[MANIFEST], "pinned preceding cross-repository manifest")
    files = {WORKSPACE / p: h for p, h in read(OWNER / MANIFEST)["files_sha256"].items()}
    for path, pin in prior.items():
        src = OWNER / path
        need(src not in files or files[src] == pin, "matching antecedent digests")
        files[src] = pin
    files[RECEIPT] = method["total_import_receipt_sha256"]
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    files[freeze] = freeze_pin
    files[STUDY / "results/study.json"] = study_pin
    first = STUDY / "results/first-attempt.json"
    files[first] = digest(first)
    files[Path(__file__).resolve()] = digest(Path(__file__))
    return files


def verify(freeze_pin, study_pin, runtimes):
    files = files_to_stage(freeze_pin, study_pin)
    size = sum(p.stat().st_size for p in files)
    need(size <= 28 * 1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en03-no-preview-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in files.items():
            relative = src.relative_to(WORKSPACE)
            need(src.resolve() == src and relative.parts[0] in ROOTS and ".git" not in relative.parts
                 and digest(src) == pin, "confined verified source")
            dst = stage / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == ROOTS and all(not (stage / r / ".git").exists() for r in ROOTS),
             "all three Gitless repositories")
        audit, negatives, tests = None, {}, {}
        entry = str((STUDY / "run_no_preview.py").relative_to(WORKSPACE))
        test = str((STUDY / "tests/test_reserve.py").relative_to(WORKSPACE))
        for action, runtime in runtimes.items():
            command = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE)]
            smoke = subprocess.run([*command, test], cwd=stage, text=True, capture_output=True, timeout=30)
            need(smoke.returncode == 0 and "Ran 3 tests" in smoke.stderr, smoke.stderr)
            tests[action] = 3
            cmd = [*command, entry, action, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0" * 64
                negatives[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical no-preview replay")
                cmd[-3] = "0" * 64
                negatives[action] = "wrong freeze pin rejected"
            refuse = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(refuse.returncode != 0 and "pinned" in refuse.stderr, "wrong pin unexpectedly admitted")
            print(f"Gitless no-preview {action} passed", file=sys.stderr, flush=True)
    need(not Path(tmp).exists() and all(digest(src) == pin for src, pin in files.items()),
         "temporary export removed and original bytes retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "wrong_pin_controls": negatives, "focused_tests": tests,
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 8, "staged_owners": sorted(ROOTS),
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
