"""Capture sharp, conditional subhour export-energy bounds."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys

from bounds import energy_bounds, estimate_location


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("metered-peak-shaving-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/metered-peak-shaving-verification.json"
FILES = ("README.md", "protocol.json", "bounds.py", "run.py", "audit.py", "tests/test_bounds.py")


def need(condition, label):
    if not condition:
        raise ValueError(label)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(body):
    return (json.dumps(body, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def parent_module(name):
    spec = importlib.util.spec_from_file_location(name, PARENT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def bind(plan):
    need(sha(RECEIPT) == plan["meter_receipt_sha256"], "pinned directional-meter receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["metered_profiles"] is True, "accepted measured profiles")
    for name, pin in receipt["scientific_sha256"].items():
        need(sha(PARENT / "results" / f"{name}.json") == pin, f"accepted parent {name}")
    need(sha(PARENT / "freeze.json") == receipt["freeze_sha256"], "pinned parent freeze")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        need(sha(PARENT / name) == pin, f"unchanged parent file {name}")
    meters = parent_module("meters")
    original = load(PARENT / "protocol.json")
    acquisition = load(PARENT / "acquisition.json")
    need(acquisition["index"] == plan["dataset"], "bound published release")
    return meters, original, meters.release(original, acquisition), receipt


def new_group():
    return {"counts": Counter(),
            "energy_kWh": {key: Q(0) for key in ("imported", "exported", "lower", "upper",
                                                "net_first", "directional_first")},
            "largest_errors": {}}


def tally(group, site, label, imported, exported, estimates, interval, scored, mismatches):
    counts, totals = group["counts"], group["energy_kWh"]
    counts["source_hours"] += 1
    if interval is None:
        counts["incompatible_hours"] += 1
        return
    counts["compatible_hours"] += 1
    if exported > 0:
        counts["export_positive_hours"] += 1
    if imported > 0 and exported > 0:
        counts["mixed_direction_hours"] += 1
        for method, state in scored.items():
            counts[f"mixed_{method}_{state}"] += 1
    totals["imported"] += imported
    totals["exported"] += exported
    totals["lower"] += interval[0]
    totals["upper"] += interval[1]
    for method, state in scored.items():
        totals[method] += estimates[method]
        key = method + "_" + state
        counts[key] += 1
        if state == "inside":
            continue
        gap = mismatches[method]
        if gap > group["largest_errors"].get(key, {}).get("distance_kWh", Q(0)):
            group["largest_errors"][key] = {
                "site": site, "hour_label_utc": label, "distance_kWh": gap,
                "imported_kWh": imported, "exported_kWh": exported,
                "estimate_kWh": estimates[method], "attainable_kWh": interval,
            }


def study(plan, pin, source):
    meters, original, hourly, receipt = source
    days, counts, mask = meters.cohort(original, *meters.parse(hourly, original))
    parent = load(PARENT / "results/study.json")
    need(mask == parent["source_tape_sha256"] and all(receipt["counts"][k] == v for k, v in counts.items()),
         "exact parent clock, meter and admission mask")
    pairs = []
    for site, date, _, readings in days:
        if readings is not None:
            pairs.extend((site, f"{date}T{hour:02d}:00:00+00:00", *pair) for hour, pair in enumerate(readings))
    mixed = sum(i > 0 and e > 0 for _, _, i, e in pairs)
    need(mixed == receipt["counts"]["complete_day_hours_with_both_directions"], "inherited mixed-direction count")
    hours = Q(plan["nominal_interval_hours"])
    need(hours == 1, "nominal-hour interpretation")
    arms = {}
    for (export_rate, import_rate), limit, mode in product(
            plan["envelopes_export_import_kW"], plan["caps_kW"], plan["direction_modes"]):
        export, purchase, cap = map(Q, (export_rate, import_rate, limit))
        need(export > 0 and purchase > 0 and cap >= 0
             and mode in {"exclusive", "overlap_allowed"}, "supported rate assumptions")
        groups = {s: new_group() for s in ("pooled", *original["sites"])}
        tape = sha256()
        for site, label, imported, exported in pairs:
            interval = energy_bounds(imported, exported, hours, export, purchase, cap, mode == "exclusive")
            estimates = {"net_first": min(hours * cap, max(Q(0), exported - imported)),
                         "directional_first": min(hours * cap, exported)}
            scores, gaps = {}, {}
            if interval is not None:
                for name, point in estimates.items():
                    scores[name], gaps[name] = estimate_location(point, interval)
                need(scores["directional_first"] != "below", "directional clip is an upper estimate")
            for key in ("pooled", site):
                tally(groups[key], site, label, imported, exported, estimates, interval, scores, gaps)
            tape.update(encoded([site, label, imported, exported, interval, estimates, scores]))
        arms[":".join((export_rate, import_rate, limit, mode))] = {"groups": groups, "hourly_sha256": tape.hexdigest()}
    return {"study": plan["study"], "freeze_sha256": pin, "parent_admission_sha256": mask,
            "source_counts": counts, "complete_day_nominal_hours": len(pairs), "mixed_direction_hours": mixed,
            "primary_arm": ":".join(plan["primary"]), "arms": arms}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    source = bind(plan)
    freeze = HERE / "freeze.json"
    registration = {"study": plan["study"], "before_first_bounds": True,
                    "files_sha256": {name: sha(HERE / name) for name in FILES}}
    if args.mode == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encoded(registration))
        print(sha(freeze))
        return
    pin = args.freeze_sha256
    need(sha(freeze) == pin and load(freeze) == registration, "external pin and unchanged protocol")
    out = HERE / "results"
    if args.mode == "capture":
        out.mkdir()

    def retain(name, value):
        path, content = out / name, encoded(value)
        if args.mode == "capture":
            with path.open("xb") as writer:
                writer.write(content)
        else:
            need(path.read_bytes() == content, f"byte-identical replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    outcome = study(plan, pin, source)
    retain("study.json", outcome)
    group = outcome["arms"][outcome["primary_arm"]]["groups"]["pooled"]
    print(json.dumps({"status": "PASS", "primary_counts": group["counts"],
                      "study_sha256": sha(out / "study.json")}))


if __name__ == "__main__":
    main()
