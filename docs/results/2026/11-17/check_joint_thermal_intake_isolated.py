"""Post-capture in-place data-intake isolation, not optimization or source export.

Run with python3.12 -I -B and explicit reviewed data/seal pins. Only this
consumer and its own native src directory are added to Python's path. Ordinary
socket/DNS APIs refuse use. This trusted-code API check is not a kernel sandbox,
a copied executable closure, a fresh environment or a new scientific run.
"""

import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys


SOURCE_SHA256 = "567a325d9f558781795fa1d33488adad2b4d5d7f6d2702e8a63b65aca7923e7a"


def deny(*args, **kwargs):
    raise RuntimeError("socket/DNS APIs denied during isolated intake")


def main():
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("Use -I -B without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--expected-admission-sha256", required=True)
    parser.add_argument("--seal", type=Path, required=True)
    parser.add_argument("--seal-sha256", required=True)
    parser.add_argument("--decision-time", required=True)
    args = parser.parse_args()
    owner = Path(__file__).resolve().parents[4]
    stage = owner / "successors/joint-thermal-dispatch-v1"
    assert hashlib.sha256((stage / "optimizer.py").read_bytes()).hexdigest() == SOURCE_SHA256
    for name in ("socket", "create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
        setattr(socket, name, deny)
    sys.path.insert(0, str(owner / "src"))
    sys.path.insert(0, str(stage))
    import optimizer
    raw = args.admission.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == args.expected_admission_sha256
    value = optimizer.load_input(raw, optimizer.strict_json(args.seal.read_bytes()), args.seal_sha256, args.decision_time)
    forbidden = ("thermal_graph", "thermal_admission", "thermal_efficiency", "demand_flexibility")
    assert not any(part in name for name in sys.modules for part in forbidden)
    assert value["admitted"] is True and value["counts"]["verified_edges"] == 7056
    print(json.dumps({"status": "PASS_IN_PLACE_INTAKE_ONLY", "verified_input_edges": 7056,
                      "EN04_EN05_modules_imported": False, "socket_DNS_APIs_denied": True,
                      "optimization_rerun": False, "copied_source": False, "new_environment": False}, sort_keys=True))


if __name__ == "__main__":
    main()
