"""Reproduce the sizing request from the verified TalTech and grid certificates."""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

from verify_solar_hakadi_count_closure import (
    COUNT, COUNT_RECEIPT, SOLAR, SOLAR_RECEIPT, admitted, need, verify,
)


def request():
    closure = verify()
    counted, _ = admitted(COUNT, COUNT_RECEIPT, "074c2eb17594064342eeb0cb7684c4eeec0235ecd7d7d315875fbd52230dbc22")
    solar, _ = admitted(SOLAR, SOLAR_RECEIPT, "e649af3040c4105976e5435fd9f004071f0a646185c91e0b463895a814d4449c")
    low, high = map(Q, solar["minimum_capacity_Wh"])
    need(closure["status"] == "PASS" and list(map(str, (low, high))) == closure["deliverable_stock_interval_Wh"],
         "same solar certificate")
    queries = []
    for rate, record in sorted(closure["rates"].items()):
        n = record["minimum_strings"]
        queries.extend([
            {"rate": rate, "strings": n - 1, "required_AC_Wh": str(low), "stock_role": "necessary", "search_derating": False},
            {"rate": rate, "strings": n, "required_AC_Wh": str(high), "stock_role": "witnessed", "search_derating": True},
        ])
    return {
        "request": "en03/solar-hakadi-continuous-cutoff/1.0.0",
        "source_sha256": closure["files_sha256"],
        "AC_discharge_W": str(Q(counted["AC_discharge_W"])),
        "discharge_efficiency": str(Q(counted["discharge_efficiency"])),
        "units": {"voltage": "V", "work": "AC_deliverable_Wh", "power": "AC_W"},
        "cutoff_domain_V": ["41/20", "149/40"],
        "queries": queries,
    }


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument("--capture", action="store_true")
    args = cli.parse_args()
    payload = encoded(request())
    if args.capture:
        with args.path.open("xb") as writer:
            writer.write(payload)
    else:
        need(args.path.read_bytes() == payload, "byte-identical sizing request")
