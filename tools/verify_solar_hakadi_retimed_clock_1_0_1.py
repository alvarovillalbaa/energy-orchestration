"""Verify the frozen retiming transfer in a JSON-only source stage."""

import argparse
import json

from verify_solar_hakadi_shared_clock import OWNER, verify


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    a = cli.parse_args()
    report = verify(a.freeze_sha256, a.study_sha256, {"replay": a.replay_python, "audit": a.audit_python},
                    study=OWNER / "successors/solar-hakadi-retimed-clock-v1.0.1", runner="run_retimed_clock_join.py",
                    pin_error="pinned dispatch retimed-clock")
    print(json.dumps(report, sort_keys=True, indent=2))
