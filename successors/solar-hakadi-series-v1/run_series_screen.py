"""Screen reconstructed series windows against verified terminal resources."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)+"\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = load(HERE / "protocol.json")
    values = {}
    for role in ("storage", "buffer"):
        pin = plan[role]
        owner = ROOT / pin["owner"]
        receipt, study = (owner / pin[name] for name in ("receipt", "study"))
        require(digest(receipt) == pin["receipt_sha256"] and digest(study) == pin["study_sha256"],
                "pinned source files")
        proof, result = load(receipt), load(study)
        require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"]
                and proof["study_sha256"] == proof["independent_audit"]["study_sha256"] == pin["study_sha256"]
                and proof["freeze_sha256"] == result["freeze_sha256"], "verified source results")
        values[role] = result
    require(values["storage"]["study"] == "en02/hakadi-series-window/1.0.0"
            and values["buffer"]["study"] == "en03/solar-sodium-lossy-stock/1.0.0"
            and values["buffer"]["units"]["stock"] == "Wh" and values["buffer"]["units"]["power"] == "W",
            "registered model versions and units")
    method = {"study": plan["study"], "inputs": {r: plan[r] for r in values},
              "files_sha256": {p: digest(HERE / p) for p in ("README.md", "protocol.json", "run_series_screen.py")}}
    return plan, values, method


def measurements(plan, data):
    a, b, step = plan["cutoffs_mV"]
    levels = list(range(a, b+1, step))
    require(set(data["storage"]["rates"]) == {"1", "2"}, "both rate-labeled series pairs")
    require(set(data["buffer"]["ratings"]) == {"minimum", "midpoint", "inherited"}, "all verified buffer ratings")
    for rate, pair in data["storage"]["rates"].items():
        require([r["cutoff_mV"] for r in pair["cases"]] == levels, "complete registered voltage grid")
        for row in pair["cases"]:
            yield rate, row


def resource(row):
    e_min, e_max = (Q(row[k][i], 10**9) for k, i in (("minimum_work_nWh", 0), ("maximum_work_nWh", 1)))
    floor = Q(row["common_power_floor_W"])
    require(0 < e_min <= e_max and floor > 0, "positive terminal work and power envelope")
    return e_min, e_max, floor


def classify(ratio, e_min, e_max, floor):
    return "power_covers" if e_min/floor >= ratio else "energy_dominates" if e_max/floor < ratio else "mixed"


def summarize(windows):
    by_cutoff = {rate: {w[0]: w[1] for w in rows} for rate, rows in windows.items()}
    shared = [c for c, state in by_cutoff["1"].items() if state == "power_covers"
              and by_cutoff["2"][c] == "energy_dominates"]
    return {"shared_1C_power_2C_energy_grid_mV": shared,
            "by_rate": {rate: {"power_through_mV": max((c for c, s in rows.items() if s == "power_covers"), default=None),
                               "energy_from_mV": min((c for c, s in rows.items() if s == "energy_dominates"), default=None)}
                        for rate, rows in by_cutoff.items()}}


def compute(plan, data, mark):
    results = {}
    for name, card in data["buffer"]["ratings"].items():
        stock, power = map(Q, (card["system"]["terminal_stock_Wh"], card["system"]["terminal_discharge_W"]))
        require(stock > 0 and power > 0, "positive buffer sizing requirement")
        ratio = stock/power
        windows, reference = {"1": [], "2": []}, {"1": {}, "2": {}}
        for rate, row in measurements(plan, data):
            c = row["cutoff_mV"]
            e_min, e_max, floor = resource(row)
            windows[rate].append([c, classify(ratio, e_min, e_max, floor)])
            if c in plan["reference_cutoffs_mV"]:
                reference[rate][str(c)] = [max(stock/e, power/floor) for e in (e_max, e_min)]
        results[name] = summarize(windows) | {"windows": windows, "reference_joint_scale": reference,
                                             "standalone_overlap_mV": card["one_c_power_two_c_energy_interval_mV"]}
    return mark | {"ratings": results, "units": plan["units"]}


def audit(plan, data, saved):
    checked = 0
    require(saved["units"] == plan["units"] and set(saved["ratings"]) == set(data["buffer"]["ratings"]),
            "literal unit and rating roster")
    for name, card in data["buffer"]["ratings"].items():
        want = saved["ratings"][name]
        stock, power = map(Q, (card["system"]["terminal_stock_Wh"], card["system"]["terminal_discharge_W"]))
        literals = {"1": [], "2": []}
        for rate, row in measurements(plan, data):
            c = row["cutoff_mV"]
            stop = list(map(Q, (row["minimum_work_nWh"][0], row["maximum_work_nWh"][1])))
            floor = Q(row["common_power_floor_W"])
            required = 10**9*stock*floor
            available_lower, available_upper = (x*power for x in stop)
            expected = ("energy_dominates" if available_upper < required else
                        "power_covers" if available_lower >= required else "mixed")
            literals[rate].append([c, expected])
            if c in plan["reference_cutoffs_mV"]:
                for scale, e in zip(map(Q, want["reference_joint_scale"][rate][str(c)]), reversed(stop), strict=True):
                    work, draw = scale*e/10**9, scale*floor
                    require(work >= stock and draw >= power and (work == stock or draw == power),
                            "independent joint scale endpoint balance")
            checked += 1
        require(literals == want["windows"] and want["standalone_overlap_mV"] == card["one_c_power_two_c_energy_interval_mV"],
                "all cross-multiplied classifications and inherited comparison")
        summary = summarize(literals)
        require(all(want[k] == v for k, v in summary.items()), "summary matches the complete voltage grid")
    return checked


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, data, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh series screen")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned series screening method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        require(load(first) == marker and digest(study) == args.study_sha256, "pinned study capture")
    if args.action == "audit":
        saved = load(study)
        require(all(saved[k] == v for k, v in marker.items()), "same observed screen")
        print(encode({"status": "PASS", "study_sha256": args.study_sha256,
                      "windows_audited": audit(plan, data, saved)}).decode(), end="")
        return
    result = compute(plan, data, marker)
    if args.action == "capture":
        claim(study, result)
    else:
        require(study.read_bytes() == encode(result), "byte-identical replay")
    print(digest(study))


if __name__ == "__main__":
    main()
