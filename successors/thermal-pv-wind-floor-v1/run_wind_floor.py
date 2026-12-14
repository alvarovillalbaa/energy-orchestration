"""Certify a minimum retained wind fraction on the inherited thermal paths."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-no-preview-v1")
sys.path.insert(0, str(PARENT))
import run_no_preview as parent
from grid_cap import change, first_failure, minimum_cap
from run_grid_cap import SITE_COMPARISON
from run_no_preview import ARMS, CAPS, arguments, claim, digest, encode, need, read, span

RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-no-preview-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_wind_floor.py", "audit_wind_floor.py")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["no_preview_receipt_sha256"], "pinned no-preview receipt")
    proof = read(RECEIPT)
    roots = {"energy-orchestration": OWNER, "solar-capture": solar_root, "demand-flexibility": thermal_root}
    for path, pin in proof["files_sha256"].items():
        name, *rest = Path(path).parts
        root = roots[name]
        child = root.joinpath(*rest)
        need(child.resolve().is_relative_to(root.resolve()) and digest(child) == pin, "verified source across owners")
    prior_plan, context, _, method = parent.bind(thermal_root, solar_root)
    outcome = PARENT / "results/study.json"
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and digest(PARENT / "freeze.json") == proof["freeze_sha256"]
         and read(PARENT / "freeze.json") == method and digest(outcome) == proof["study_sha256"]
         and plan["site_paths"] == prior_plan["site_paths"], "pinned no-preview result")
    freeze = {"study": plan["study"], "no_preview_receipt_sha256": plan["no_preview_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, context, read(outcome), freeze


def series(context, plan):
    _, (inputs, _, _), _ = context
    plant, _, _, _, _, loads = inputs
    need(plant.hours*plan["quarters_per_path"] == 48, "same 48-hour service horizon")
    site = read(OWNER / SITE_COMPARISON)
    result = {}
    for row in site["rows"]:
        if not (row["grid_limit_kw"] == 4 and row["thermal_arm"] == "treatment"):
            continue
        tag = row["scenario_id"]
        records = row["ledger"]
        wind = tuple(Q(item["frame"]["wind"]) for item in records)
        need(min(wind) > 0 and len(wind) == plan["quarters_per_path"]
             and tuple(Q(item["frame"]["load"])-w for item, w in zip(records, wind, strict=True))
             == loads[tag]["original"], "same authored load and wind ledger")
        for arm, net in loads[tag].items():
            result[tag, arm] = tuple(zip((n+w for n, w in zip(net, wind, strict=True)), wind, strict=True))
    need(result.keys() == {(tag, arm) for tag in loads for arm in ARMS}, "complete non-solar path roster")
    return plant, result


def net_at(path, retained):
    return tuple(load-retained*wind for load, wind in path)


def stock_cut(obstruction):
    a, b, origin, required = obstruction
    return {"kind": "stock", "interval": [a, b], "origin_kWh": origin, "required_kWh": required}


def minimum_floor(path, cap, plant):
    power, index = max(((load-cap-plant.discharge)/wind, i) for i, (load, wind) in enumerate(path))
    cut = {"kind": "discharge_power", "slot": index}
    if power > 1:
        return {"minimum_fraction": None, "certificate": cut}

    def failure(r):
        return first_failure(net_at(path, r), cap, plant)

    if (obstruction := failure(Q(1))) is not None:
        return {"minimum_fraction": None, "certificate": stock_cut(obstruction)}
    lower = max(Q(0), power)
    if failure(lower) is None:
        return {"minimum_fraction": lower, "certificate": cut if lower else {"kind": "zero_floor"}}

    knots = sorted({lower, Q(1)} | {r for load, wind in path for r in ((load-cap)/wind, (load-cap+plant.charge)/wind)
                                  if lower < r < 1})
    a, b = 0, len(knots)-1
    while b-a > 1:
        i = (a+b)//2
        if failure(knots[i]) is None:
            b = i
        else:
            a = i
    point, upper = knots[a], knots[b]
    while (obstruction := failure(point)) is not None:
        cut = stock_cut(obstruction)
        start, stop, origin, required = obstruction

        def margin(r):
            return origin-required+sum(change(load-r*wind, cap, plant) for load, wind in path[start:stop])

        lo, hi = margin(point), margin(upper)
        need(lo < 0 <= hi, "binding stock deficit has an exact affine root")
        point += (upper-point)*(-lo)/(hi-lo)
    return {"minimum_fraction": point, "certificate": cut}


def summarize(rows, checkpoints):
    def group(group_rows):
        paths = [row["arms"][arm] for row in group_rows for arm in ARMS]
        result = {}
        for cap in CAPS:
            finite = [Q(p[cap]["minimum_fraction"]) for p in paths if p[cap]["minimum_fraction"] is not None]
            result[cap] = {
                "paths": len(paths), "no_guarantee_at_nominal_paths": len(paths)-len(finite),
                "minimum_fraction_when_finite": span(finite) if finite else None,
                "guarantee_counts": {r: sum(q <= Q(r) for q in finite) for r in checkpoints},
                "signed_load_margin_kW": {r: span([Q(p[cap]["load_margin_kW"][r]) for p in paths]) for r in checkpoints}
            }
        return result
    return {"all_paths": group(rows),
            "by_forcing": {tag: group([row for row in rows if row["forcing"] == tag])
                           for tag in sorted({r["forcing"] for r in rows})}}


def compute(plan, context, prior, marker):
    plant, series_by_role = series(context, plan)
    checkpoints = plan["wind_fraction_checkpoints"]
    cases = {}
    for (tag, arm), path in series_by_role.items():
        cases.setdefault(tag, {})[arm] = {fraction: minimum_cap(net_at(path, Q(fraction)), plant)
                                        for fraction in checkpoints}
    solve = cache(minimum_floor)
    rows = []
    for old in prior["rows"]:
        tag = old["forcing"]
        arms = {}
        for arm in ARMS:
            path = series_by_role[tag, arm]
            floor_caps = cases[tag][arm]
            item = old["arms"][arm]
            need(all(v["with_battery_kW"] > 0 for v in floor_caps.values())
                 and floor_caps["1"]["with_battery_kW"] == Q(item["no_solar"]["with_battery_kW"]),
                 "positive stress caps and same full-wind guarantee")
            proofs = {}
            for name in CAPS:
                cap = Q(item["inherited_caps_kW"][name])
                floor = solve(path, cap, plant)
                margins = {r: cap-proof["with_battery_kW"] for r, proof in floor_caps.items()}
                threshold = floor["minimum_fraction"]
                need(all((threshold is not None and threshold <= Q(r)) == (margins[r] >= 0)
                         for r in checkpoints), "direct and inverse thresholds agree")
                proofs[name] = floor | {"cap_kW": cap, "load_margin_kW": margins}
            arms[arm] = proofs
        rows.append({"dates": old["dates"], "forcing": tag, "arms": arms})
    need(len(rows)*len(ARMS) == plan["site_paths"], "complete inherited path cohort")
    return marker | {"anchors": cases, "rows": rows, "summary": summarize(rows, checkpoints)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, context, prior, method = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh wind-floor successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == method, "pinned wind-floor method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, compute(plan, context, prior, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first wind-floor outcome")
    if args.action == "replay":
        need(result.read_bytes() == encode(compute(plan, context, prior, marker)), "byte-identical wind-floor replay")
        print(args.study_sha256)
    else:
        from audit_wind_floor import audit
        checked = audit(plan, context, prior, read(result), marker, args.thermal_root)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
