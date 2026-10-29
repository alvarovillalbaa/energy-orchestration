"""Bounded gitless export check using the current interpreter, without installs."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]

CHECK = r'''
import contextlib, importlib.util, io, json, pathlib, runpy, socket, sys, unittest
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / "src"))
import energy_orchestration
assert pathlib.Path(energy_orchestration.__file__).is_relative_to(root)
def denied(*args, **kwargs):
    raise RuntimeError("Network disabled in release verification")
socket.socket = denied
socket.create_connection = denied
suite = unittest.defaultTestLoader.discover(str(root / "tests/unit"))
result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
assert result.wasSuccessful(), (result.errors, result.failures)
sys.path.insert(0, str(root / "experiments"))
sys.argv = [str(root / "experiments/study.py"), "replay"]
capture = io.StringIO()
with contextlib.redirect_stdout(capture):
    runpy.run_path(str(root / "experiments/study.py"), run_name="__main__")
replay = json.loads(capture.getvalue())
sys.argv = ["energy-orchestration", "demo", "--policy", "mpc", "--intervals", "8"]
capture = io.StringIO()
with contextlib.redirect_stdout(capture):
    try:
        runpy.run_module("energy_orchestration", run_name="__main__")
    except SystemExit as exc:
        assert exc.code == 0
demo = json.loads(capture.getvalue())
assert demo["failure"] is None
print(json.dumps({"status":"PASS", "tests":result.testsRun, "replay":replay,
                  "package_import":"export/src/energy_orchestration/__init__.py",
                  "demo_decisions":demo["score"]["decisions"], "network":"disabled",
                  "python":sys.version, "executable":sys.executable}, sort_keys=True))
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT).strip():
        raise ValueError("commit tracked source before clean export verification")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    source = subprocess.check_output(["git", "archive", "HEAD"], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="en03-release-") as directory:
        export = Path(directory) / "export"
        export.mkdir()
        archive = Path(directory) / "source.tar"
        archive.write_bytes(source)
        with tarfile.open(archive) as files:
            files.extractall(export, filter="data")
        completed = subprocess.run([sys.executable, "-I", "-c", CHECK, str(export)],
                                   capture_output=True, text=True, check=True)
        receipt = json.loads(completed.stdout)
    receipt.update({"source_revision": revision, "source_tar_sha256": hashlib.sha256(source).hexdigest(),
                    "mode": "gitless isolated source export; standard library only; no install"})
    if args.receipt:
        if args.receipt.exists():
            raise ValueError("retain prior receipt")
        args.receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
