"""Fit exact site limits under a surplus-only battery charging rule."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-recovery-transfer-v1")
sys.path.insert(0, str(PARENT))
import run_transfer as parent
from run_transfer import ARMS, CAPS, arguments, claim, digest, encode, need, read, receipt
from import_cap import Failure, Tape, UNIT, minimum_cap
from native import Stock, profiles
from sizing import minimum_design

METHOD = ("README.md", "protocol.json", "run_surplus.py", "audit_surplus.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


class SurplusTape(Tape):
    def increments(self, cap, scale, a=0, b=None):
        k = scale // self.scale
        ceiling, cap_units = int(self.charge * scale), int(cap * scale)
        for i in range(a, len(self.net) if b is None else b):
            net = self.net[i] * k
            yield min(ceiling, -net) * 81 if net < 0 else min(0, cap_units - net) * 100

    def first_failure(self, cap, opening, capacity):
        scale = lcm(self.scale, cap.denominator, opening.denominator, capacity.denominator)
        initial = stock = int(opening * scale * UNIT)
        top = int(capacity * scale * UNIT)
        start = 0
        for end, delta in enumerate(self.increments(cap, scale), 1):
            stock += delta
            if stock < 0:
                return Failure(start, end, Q(0))
            if stock >= top:
                start, stock = end, top
        return Failure(start, len(self.net), opening) if stock < initial else None

    def increment(self, cap, a, b):
        scale = lcm(self.scale, cap.denominator)
        return Q(sum(self.increments(cap, scale, a, b)), scale * UNIT)

    def breakpoints(self, low, high):
        a, b = low * self.scale, high * self.scale
        points = sorted({value for value in self.net if a < value < b})
        return [low, *(Q(p, self.scale) for p in points), high]

    def sizing(self, cap, plant):
        scale = lcm(self.scale, cap.denominator)
        ledger = Stock()
        for delta in self.increments(cap, scale):
            ledger.add(delta)
        bounds = ledger.report(scale * UNIT)
        return sizing_card(bounds, max(Q(0), self.maximum - cap), plant)


def sizing_card(bounds, discharge, plant):
    failures = []
    if discharge > plant.discharge:
        failures.append("discharge_power")
    if bounds["unbounded_increment_kWh"] < 0:
        failures.append("terminal_energy")
    requirements = bounds | {"status": "+".join(failures) if failures else "feasible"}
    return {"requirements": requirements, "maximum_mandatory_discharge_kW": discharge,
            "minimum_design": minimum_design([requirements], plant)}


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    checked = receipt(OWNER, "thermal-pv-recovery-transfer", plan["parent_receipt_sha256"])
    inputs, predecessor = parent.bind(thermal_root, solar_root)
    marker = parent.admit(predecessor, checked["freeze_sha256"])
    old = parent.recorded(marker, checked["study_sha256"])
    plant = inputs[0]
    values = plan["fixed_battery"]
    need(plant.capacity == values["capacity_kWh"] and plant.opening == plant.closing == values["opening_and_terminal_floor_kWh"]
         and plant.charge == plant.discharge == values["bidirectional_limit_kW"]
         and plant.eta_charge == plant.eta_discharge == Q(values["one_way_efficiency"])
         and plan["clock_seconds"] == 10 and plan["date_pairs"] == 75 and plan["heating_scenarios"] == 3
         and tuple(plan["thermal_paths"]) == ARMS, "fixed site geometry, clock and paths")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": checked["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (inputs, old), freeze


def cases(inputs, previous, reader):
    for (dates, tag, quarters, paths, _), old in zip(parent.census(inputs, reader), previous["rows"], strict=True):
        need(tuple(old["dates"]) == dates and old["forcing"] == tag, "preserved exact paired case")
        yield dates, tag, quarters, paths, old


def optimum(tape, plant, control=None):
    if control and parent.prefix_certificate(control["lower_certificate"]):
        cap = control["minimum_cap_kW"]
        if tape.maximum - cap <= plant.discharge and tape.first_failure(cap, plant.opening, plant.capacity) is None:
            return control
    card = minimum_cap(tape, plant.opening, plant.capacity, Q(0))
    return {k: card[k] for k in ("minimum_cap_kW", "lower_certificate")}


def common_at_fixed_cap(cards, plant):
    return minimum_design((c["requirements"] | {k: Q(v) for k, v in c["requirements"].items() if k != "status"}
                           for c in cards), plant)


def summarize(rows, tags, plant):
    summary = {}
    for tag in sorted(tags):
        cohort = [r["arms"] for r in rows if r["forcing"] == tag]
        summary[tag] = {}
        for arm in ARMS:
            selected = [row[arm] for row in cohort]
            caps = [Q(s["surplus_only"]["minimum_cap_kW"]) for s in selected]
            ordinary = [Q(s["grid_assisted_cap_kW"]) for s in selected]
            increments = [a - b for a, b in zip(caps, ordinary, strict=True)]
            thermal = [a - Q(r["original"]["surplus_only"]["minimum_cap_kW"]) for a, r in zip(caps, cohort, strict=True)]
            result = {"range_additional_import_kW": [min(increments), max(increments)],
                      "requires_more_import": sum(i > 0 for i in increments), "highest_required_import_kW": max(caps),
                      "recovery_changes_kW": {"lower": sum(i < 0 for i in thermal), "higher": sum(i > 0 for i in thermal),
                                              "delta_range_kW": [min(thermal), max(thermal)]},
                      "prefix_binds": sum(parent.prefix_certificate(s["surplus_only"]["lower_certificate"]) for s in selected),
                      "fixed_caps": {}}
            for mode in CAPS:
                sizing = [s["battery"][mode] for s in selected]
                cards = [c["minimum_design"] for c in sizing if c["minimum_design"] is not None]
                changes = [Q(c["minimum_design"]["capacity_kWh"]) - Q(c["parent_capacity_kWh"])
                           for c in sizing if c["minimum_design"] is not None]
                result["fixed_caps"][mode] = {
                    "counts": dict(Counter(c["requirements"]["status"] for c in sizing)),
                    "feasible_capacity_increases": sum(i > 0 for i in changes),
                    "maximum_feasible_capacity_kWh": max((Q(c["capacity_kWh"]) for c in cards), default=None),
                    "maximum_feasible_capacity_increase_kWh": max(changes, default=None),
                }
                if mode == "fixed_scenario":
                    result["fixed_caps"][mode]["common_design"] = common_at_fixed_cap(sizing, plant)
            summary[tag][arm] = result
    return summary


def compute(inputs, previous, marker):
    plant = inputs[0]
    rows = []
    for dates, tag, quarters, paths, old in cases(inputs, previous, profiles):
        arms = {}
        for arm in ARMS:
            tape = SurplusTape(quarters, paths[arm], plant)
            reference = old["arms"][arm]
            prior = Q(reference["grid"]["minimum_cap_kW"])
            grid = optimum(tape, plant, arms["original"]["surplus_only"] if arm in ARMS[1:] else None)
            need(grid["minimum_cap_kW"] >= prior, "charging restriction cannot reduce required import")
            battery = {}
            for mode, cap in old["battery_sizing_caps_kW"].items():
                earlier = reference["battery"][mode]["minimum_design"]
                need(earlier is not None, "feasible parent comparison")
                card = tape.sizing(Q(cap), plant)
                if card["minimum_design"] is not None:
                    need(card["minimum_design"]["capacity_kWh"] >= Q(earlier["capacity_kWh"]),
                         "charging restriction cannot reduce required capacity")
                battery[mode] = card | {"parent_capacity_kWh": earlier["capacity_kWh"]}
            arms[arm] = {"surplus_only": grid, "grid_assisted_cap_kW": prior, "battery": battery}
        rows.append({"dates": dates, "forcing": tag, "battery_sizing_caps_kW": old["battery_sizing_caps_kW"], "arms": arms})
    return marker | {"source_counts": previous["source_counts"], "rows": rows,
                     "summary": summarize(rows, inputs[-1], plant)}


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned surplus-charging method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned surplus-charging outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(OUT / "study.json", compute(*inputs, marker))
    else:
        need(encode(recorded(marker, args.study_sha256)) == encode(compute(*inputs, marker)), "byte-stable surplus-charging replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
