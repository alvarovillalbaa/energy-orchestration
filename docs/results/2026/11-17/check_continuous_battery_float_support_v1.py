"""Check binary64 evaluation support for the retained exact rational witness.

This verifies continuous battery/bus equations within inherited 1e-9 support.
It does not call the native integer-state validator or round stocks to a lattice.
"""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path


RESULT_SHA = "6e1334bf5024004815a627594fd276ab7049aae70be74454a0cf47ff23f965ee"
OWNER = Path(__file__).resolve().parents[4]
TOL = 1e-9


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rational(value):
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def check(value):
    count = 0
    maximum = {"battery_balance_kwh": 0., "site_balance_kw": 0., "full_delivery_kw": 0.}
    for row in value["rows"]:
        if row["status"] != "continuous_battery_feasible":
            continue
        witness = row["witness"]
        energies = [float(rational(e)) for e in witness["battery_energy_kwh"]]
        require(len(energies) == 193 and len(witness["quarters"]) == 192 and energies[0] == energies[-1] == 1.,
                "complete witness and strict stocks required")
        for index, quarter in enumerate(witness["quarters"]):
            f = quarter["frame"]
            a = {k: float(rational(v)) for k, v in quarter["action"].items()}
            c, d, i, x, q = (a[k] for k in ("charge_kw", "discharge_kw", "imported_kw", "exported_kw", "curtailed_kw"))
            before, after = energies[index:index + 2]
            require(all(math.isfinite(v) for v in [before, after, *f.values(), *a.values()]), "nonfinite float conversion")
            require(-TOL <= min(before, after) and max(before, after) <= 2 + TOL, "battery capacity")
            require(min(a.values()) >= -TOL and max(c, d) <= 3 + TOL, "nonnegative power/power cap")
            require(c * d <= TOL and i * x <= TOL, "mutual exclusivity")
            require(max(i, x) <= f["grid"] + TOL and q <= f["pv"] + f["wind"] + TOL, "grid/curtailment limits")
            battery = abs(after - before - .25 * (.9 * c - d / .9))
            bus = abs(f["pv"] + f["wind"] + i + d - f["load"] - c - x - q)
            critical = f["load"] * .6
            other = f["load"] - critical
            delivery = abs(f["load"] - critical - other)
            require(max(battery, bus, delivery) <= TOL, "float conservation/service support exceeded")
            maximum["battery_balance_kwh"] = max(maximum["battery_balance_kwh"], battery)
            maximum["site_balance_kw"] = max(maximum["site_balance_kw"], bus)
            maximum["full_delivery_kw"] = max(maximum["full_delivery_kw"], delivery)
            count += 1
    require(count == 960, "all five complete witnesses required")
    return {"status": "PASS_BINARY64_CONTINUOUS_EQUATION_SUPPORT", "quarters": count,
            "support_tolerance": TOL, "maximum_residuals": maximum,
            "native_integer_validator_called": False, "lattice_rounding": False,
            "scope": "Floating evaluation of retained rational continuous witnesses only; no native Simulator execution, new trajectory or physical validation."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    for rel, expected in {"src/energy_orchestration/model.py": "4e7edadea0cbaefff18b01c7a97e8bce7cdba6ede8f45aaf620222ca2a060eac",
                          "src/energy_orchestration/physics.py": "749a7a87df9afcbb527e3acfe78c2004c0dd4169e60c91d609a9ac5bccd1b0be"}.items():
        require(hashlib.sha256((OWNER / rel).read_bytes()).hexdigest() == expected, "native convention source changed")
    raw = args.result.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == RESULT_SHA, "first result bytes changed")
    value = check(json.loads(raw))
    value.update(result_sha256=RESULT_SHA, checker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.receipt.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    main()
