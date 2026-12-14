"""Screen terminal work per watt against the sealed TalTech stock bracket."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_duration.py", "tests/test_duration.py")
STATES = ("power_sufficient", "energy_dominant", "unresolved")
UNITS = {"cutoff": "mV", "work": "Wh", "power": "W"}
FIELDS = ["cutoff_mV", "nominal_work_Wh", "nominal_power_floor_W", "work_band_Wh", "power_floor_band_W"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(body):
    return (json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)+"\n").encode()


def claim(path, value):
    with path.open("xb") as f:
        f.write(encode(value))


def read(path):
    return json.loads(path.read_bytes())


def input_record(root, name, pin):
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()) and digest(path) == pin, "pinned and confined input")
    return read(path)


def bind(solar_root, storage_root):
    plan = read(HERE / "protocol.json")
    solar, storage = plan["solar"], plan["storage"]
    stock = input_record(solar_root, solar["stock_path"], solar["stock_sha256"])
    sol_check = input_record(solar_root, solar["receipt_path"], solar["receipt_sha256"])
    sol_audit = sol_check["checks"]["independent_audits"]["pv-slew-local-stock-v1"]
    sol_inputs = sol_check["primary"]
    watts = Q(stock["converter_W"])
    c = stock["summary"]
    cap = tuple(Q(c[k]) for k in ("common_capacity_lower_Wh", "common_capacity_upper_Wh"))
    require(stock["status"] == sol_check["status"] == sol_audit["status"] == "PASS"
            and stock["study"] == "en01/pv-slew-local-stock/1.0.0"
            and sol_audit["study_sha256"] == sol_check["files_sha256"][solar["stock_path"]] == solar["stock_sha256"]
            and stock["summary"] == sol_inputs["localized_capacity"]
            and sol_audit["paths_checked"] == len(stock["rows"]) == 100
            and watts == Q(sol_inputs["converter_at_registered_intervals"]["10"]["common_min_converter_W"])
            and watts > 0 and 0 < cap[0] <= cap[1], "reconciled solar power and stock")
    manifest = input_record(storage_root, storage["manifest_path"], storage["manifest_sha256"])
    st_check = input_record(storage_root, storage["receipt_path"], storage["receipt_sha256"])
    artifact_pin = manifest["payload_sha256"]
    term = input_record(storage_root, manifest["payload_path"], artifact_pin)
    require(st_check["manifest_sha256"] == storage["manifest_sha256"]
            and st_check["artifact_sha256"] == st_check["replay"]["artifact_sha256"]
            == st_check["independent_audit"]["artifact_sha256"] == artifact_pin
            and st_check["status"] == st_check["replay"]["status"] == st_check["independent_audit"]["status"] == "PASS"
            and st_check["fnd01"]["schema"] == st_check["fnd01"]["payload_readback"] == "PASS"
            and manifest["project_id"] == "EN-02" and manifest["producer_version"] == "1.0.0"
            and term["artifact"] == manifest["payload_schema"] == "en02/hakadi-terminal-window-exchange/1.0.0"
            and term["freeze_sha256"] == st_check["freeze_sha256"] == manifest["provenance"]["producer_revision"]
            and term["units"] == manifest["units"] == UNITS and term["fields"] == FIELDS
            and term["threshold_halfwidth_mV"] == 25, "reconciled cell artifact and units")
    traces = term["traces"]
    require(len(traces) == 4 and {(r["cell"], r["rate_label_C"]) for r in traces} == {(1, 1), (2, 1), (1, 2), (2, 2)}
            and sum(len(r["windows"]) for r in traces) == st_check["independent_audit"]["windows_checked"],
            "complete cell and rate roster")
    freeze = {"study": plan["study"], "solar": solar, "storage": storage | {"payload_sha256": artifact_pin},
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    pv = {"converter_W": watts, "capacity_Wh": list(cap), "native_interval_s": 10, "run_count": len(stock["rows"]),
          "export_cap_W": sol_inputs["export_cap_W"], "ramp_W_per_min": sol_inputs["symmetric_limit_W_min"]}
    return plan, pv, traces, freeze


def label(low, high, needed):
    if low >= needed[1]:
        return "power_sufficient"
    if high < needed[0]:
        return "energy_dominant"
    return "unresolved"


def amounts(row):
    level, work, power, eband, pband = row
    work, power = Q(work), Q(power)
    emin, emax = map(Q, eband)
    pmin, pmax = map(Q, pband)
    require(0 < emin <= work <= emax and 0 < pmin <= power <= pmax, "positive terminal work and power enclosures")
    return level, work, power, emin, emax, pmin, pmax


def windows(plan, trace, pv, literal):
    a, b, step = plan["cutoffs_mV"]
    roster = list(range(a, b+1, step))
    require([r[0] for r in trace["windows"]] == roster, "complete registered voltage grid")
    cmin, cmax = pv["capacity_Wh"]
    rating = pv["converter_W"]
    needed = cmin/rating, cmax/rating
    references = {}
    arms = {"nominal": [], "cutoff_sensitivity": []}
    old = None
    for row in trace["windows"]:
        cutoff, work, power, emin, emax, pmin, pmax = amounts(row)
        ratio = work/power
        band = emin/pmax, emax/pmin
        shape = (ratio, *band)
        require(band[0] <= ratio <= band[1] and (old is None or all(new <= before for before, new in zip(old, shape, strict=True))),
                "nonincreasing terminal duration")
        old = shape
        if literal:
            rules = {"nominal": (work, work, power, power), "cutoff_sensitivity": (emin, emax, pmin, pmax)}
            for mode, (a, b, c, d) in rules.items():
                if a*rating >= cmax*d:
                    state = "power_sufficient"
                elif b*rating < cmin*c:
                    state = "energy_dominant"
                else:
                    state = "unresolved"
                arms[mode].append(state)
        else:
            arms["nominal"].append(label(ratio, ratio, needed))
            arms["cutoff_sensitivity"].append(label(*band, needed))
        if cutoff in plan["reference_cutoffs_mV"]:
            references[str(cutoff)] = {"work_Wh": work, "power_floor_W": power, "nominal_minutes": 60*ratio,
                                       "duration_minutes": [60*r for r in band],
                                       **{k: v[-1] for k, v in arms.items()}}
    require(set(references) == set(map(str, plan["reference_cutoffs_mV"])), "complete reference cutoffs")
    borders = {}
    for mode, states in arms.items():
        counts = Counter(states)
        low = max((x for x, state in zip(roster, states, strict=True) if state == STATES[0]), default=None)
        high = min((x for x, state in zip(roster, states, strict=True) if state == STATES[1]), default=None)
        require(sum(counts.values()) == len(roster) and (low is None or high is None or low < high),
                "ordered continuous cutoff screen")
        borders[mode] = {"power_through_mV": low, "energy_from_mV": high,
                         "counts": {key: counts[key] for key in STATES}}
    return {**{k: trace[k] for k in ("cell", "rate_label_C", "source")}, "reference": references,
            "windows_checked": len(roster), "borders": borders}


def common(records):
    result = {}
    for arm in ("nominal", "cutoff_sensitivity"):
        low = [r["borders"][arm]["power_through_mV"] for r in records]
        high = [r["borders"][arm]["energy_from_mV"] for r in records]
        result[arm] = {"power_through_mV": None if None in low else min(low),
                       "energy_from_mV": None if None in high else max(high)}
    return result


def compute(plan, pv, traces, marker, literal=False):
    results = [windows(plan, r, pv, literal) for r in traces]
    rate = {str(c): common([r for r in results if r["rate_label_C"] == c]) for c in (1, 2)}
    start = rate["2"]["cutoff_sensitivity"]["energy_from_mV"]
    stop = rate["1"]["cutoff_sensitivity"]["power_through_mV"]
    return {**marker, "pv": pv, "required_minutes": [60*c/pv["converter_W"] for c in pv["capacity_Wh"]],
            "scope": plan["scope"], "traces": results, "by_rate": rate, "all_traces": common(results),
            "one_c_power_two_c_energy_interval_mV": [start, stop] if start is not None and stop is not None and start <= stop else None}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--solar-root", type=Path, default=WORKSPACE / "solar-capture")
    cli.add_argument("--storage-root", type=Path, default=WORKSPACE / "storage-density")
    args = cli.parse_args()
    plan, pv, traces, freeze = bind(args.solar_root, args.storage_root)
    if args.action == "seal":
        require(not OUT.exists(), "fresh cross-repository screen")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned screen freeze")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256,
              "solar_study_sha256": freeze["solar"]["stock_sha256"],
              "terminal_exchange_sha256": freeze["storage"]["payload_sha256"]}
    first, outcome = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        require(digest(outcome) == args.study_sha256 and read(first) == marker, "pinned first screen outcome")
    result = compute(plan, pv, traces, marker, literal=args.action == "audit")
    if args.action == "capture":
        claim(outcome, result)
    else:
        require(outcome.read_bytes() == encode(result), "same cutoff thresholds and duration enclosures")
    print(encode({"status": "PASS", "action": args.action, "study_sha256": digest(outcome),
                  "traces": len(traces), "grid_rows_checked": sum(r["windows_checked"] for r in result["traces"])}).decode(), end="")


if __name__ == "__main__":
    main()
