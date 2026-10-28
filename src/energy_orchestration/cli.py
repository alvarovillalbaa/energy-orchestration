import argparse
import gzip
import json
from pathlib import Path

from .model import generate
from .runner import replay, run


def main():
    parser = argparse.ArgumentParser(description="Offline EN-03 synthetic dispatch")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo")
    demo.add_argument("--seed", type=int, default=0)
    demo.add_argument("--policy", choices=["rule", "mpc", "robust", "oracle"], default="mpc")
    demo.add_argument("--intervals", type=int, default=96)
    demo.add_argument("--output", type=Path)
    rep = sub.add_parser("replay")
    rep.add_argument("record", type=Path)
    args = parser.parse_args()
    if args.command == "demo":
        if not 1 <= args.intervals <= 96:
            parser.error("intervals must be 1..96")
        record = run(generate(args.seed, args.intervals), {"arm_id": "demo", "policy": args.policy,
                     "forecast": "vintage", "horizon": 96, "deadline_ms": 2000})
        if args.output:
            args.output.write_text(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps({"score": record["score"], "failure": record["failure"],
                          "elapsed_ms": record["elapsed_ms"]}, sort_keys=True))
        return int(record["failure"] is not None)
    content = (gzip.decompress(args.record.read_bytes()) if args.record.suffix == ".gz"
               else args.record.read_bytes())
    print(json.dumps(replay(json.loads(content)), sort_keys=True))
    return 0

