"""Invert registered wind-outage budgets to exact grid import caps."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-wind-outage-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/thermal-wind-outage-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_import.py", "audit_import.py")
MODES = ("contiguous", "arbitrary")

sys.path.insert(0, str(PARENT))
import run_outage as parent
from grid_cap import minimum_cap
from run_outage import ARMS, CAPS, arguments, claim, digest, encode, forward, integer_stock, need, read, series


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["parent_outage_receipt_sha256"]
    need(digest(RECEIPT) == receipt_pin, "pinned fixed-cap outage receipt")
    receipt = read(RECEIPT)
    roots = {"energy-orchestration": OWNER, "solar-capture": solar_root, "demand-flexibility": thermal_root}
    for path, pin in receipt["files_sha256"].items():
        name, *rest = Path(path).parts
        root = roots[name].resolve()
        child = root.joinpath(*rest).resolve()
        need(child.is_relative_to(root) and digest(child) == pin, "verified source across owners")
    upstream, context, anchors, parent_method = parent.bind(thermal_root, solar_root)
    study = PARENT / "results/study.json"
    need(
        receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
        and receipt["exact_replay"] and digest(parent.FREEZE) == receipt["freeze_sha256"]
        and read(parent.FREEZE) == parent_method and digest(study) == receipt["study_sha256"]
        and read(PARENT / "results/first-attempt.json") == {
            "study": upstream["study"], "freeze_sha256": receipt["freeze_sha256"]}
        and all(plan[k] == upstream[k] for k in ("site_paths", "quarters_per_path")),
        "pinned fixed-cap study and complete source cohort",
    )
    widths = plan["outage_quarters"]
    need(widths == sorted(set(widths)) and widths[0] == 0 and widths[-1] == plan["quarters_per_path"],
         "strictly increasing budgets span the horizon")
    method = {
        "study": plan["study"], "parent_outage_receipt_sha256": receipt_pin,
        "files_sha256": {name: digest(HERE / name) for name in FILES},
    }
    return plan, context, anchors["anchors"], read(study), method


def block_failure(normal, outage, prefix, capacity, closing, budget):
    horizon = len(normal)
    needed = [0]*horizon + [closing]
    for i in reversed(range(horizon)):
        needed[i] = max(0, needed[i+1]-normal[i][0])
    for start in range(horizon-budget+1):
        stop = start+budget
        stock = prefix[start]
        for i in range(start, stop):
            delta, power_ok = outage[i]
            stock = min(capacity, stock+delta)
            if not power_ok or stock < 0:
                return ((1 << budget)-1) << start
        if stock < needed[stop]:
            return ((1 << budget)-1) << start
    return None


def scattered_failure(normal, outage, prefix, capacity, closing, budget):
    horizon = len(outage)
    previous, old_masks = prefix, [0]*(horizon+1)
    for width in range(1, budget+1):
        current, masks = [prefix[0]], [0]
        for i, ((nominal, _), (failed, power_ok)) in enumerate(zip(normal, outage, strict=True)):
            good = min(capacity, current[-1]+nominal)
            bad = min(capacity, previous[i]+failed)
            lost = old_masks[i] | (1 << i)
            if not power_ok:
                return lost
            stock, mask = (bad, lost) if bad < good else (good, masks[-1])
            if stock < (closing if i+1 == horizon else 0):
                return mask
            current.append(stock)
            masks.append(mask)
        previous, old_masks = current, masks
    return None


def rejection(path, plant, cap, budget, mode):
    capacity, opening, closing, normal, outage = integer_stock(path, cap, plant)
    prefix = forward(normal, capacity, opening, closing)
    if prefix is None:
        return 0
    if budget == 0 or forward(outage, capacity, opening, closing) is not None:
        return None
    rule = block_failure if mode == "contiguous" else scattered_failure
    return rule(normal, outage, prefix, capacity, closing, budget)


def tape(path, mask):
    return tuple(load if mask & (1 << i) else load-wind for i, (load, wind) in enumerate(path))


def certify(path, plant, mask):
    proof = minimum_cap(tape(path, mask), plant)
    return proof | {"outage_mask": mask}


def invert(path, plant, budget, mode, lower):
    visited = set()
    while True:
        cap = lower["with_battery_kW"]
        mask = rejection(path, plant, cap, budget, mode)
        if mask is None:
            return lower
        need(mask not in visited, "a strict cap increase eliminates its failing tape")
        visited.add(mask)
        lower = certify(path, plant, mask)
        need(lower["with_battery_kW"] > cap, "each failed tape imposes a strictly stronger lower cap")


def frontier(path, plant, budgets):
    previous = {mode: certify(path, plant, 0) for mode in MODES}
    caps = {"0": previous}
    for budget in budgets[1:]:
        if budget == len(path):
            exact = certify(path, plant, (1 << len(path))-1)
            caps[str(budget)] = dict.fromkeys(MODES, exact)
            continue
        block = invert(path, plant, budget, "contiguous", previous["contiguous"])
        lower = max((previous["arbitrary"], block), key=lambda card: card["with_battery_kW"])
        scattered = invert(path, plant, budget, "arbitrary", lower)
        previous = {"contiguous": block, "arbitrary": scattered}
        caps[str(budget)] = previous
    return caps


def summary(edges, budgets):
    result = {}
    for budget in map(str, budgets):
        records = {tag: {arm: {mode: Q(card[budget][mode]["with_battery_kW"]) for mode in MODES}
                         for arm, card in arms.items()} for tag, arms in edges.items()}
        deltas = [v["arbitrary"]-v["contiguous"] for arms in records.values() for v in arms.values()]
        result[budget] = {
            "common_minimum_kW": {mode: max(v[mode] for arms in records.values() for v in arms.values()) for mode in MODES},
            "placement_penalty_traces": sum(v > 0 for v in deltas),
            "maximum_placement_penalty_kW": max(deltas),
            "change_from_original_by_forcing_kW": {
                tag: {arm: {mode: scores[mode]-arms["original"][mode] for mode in MODES}
                      for arm, scores in arms.items() if arm != "original"} for tag, arms in records.items()},
        }
    return result


def inherited_checks(plan, edges, anchors, old):
    counts = Counter()
    for tag, arms in edges.items():
        for arm, cards in arms.items():
            end = str(plan["quarters_per_path"])
            for budget, fraction in (("0", "1"), (end, "0")):
                expected = Q(anchors[tag][arm][fraction]["with_battery_kW"])
                need(all(Q(cards[budget][mode]["with_battery_kW"]) == expected for mode in MODES),
                     "nominal and full-loss minima match the pinned wind-floor anchors")
                counts["endpoint_caps_checked"] += len(MODES)
    for row in old["rows"]:
        tag = row["forcing"]
        for arm in ARMS:
            for cap_name in CAPS:
                inherited = row["arms"][arm][cap_name]
                cap = Q(inherited["cap_kW"])
                for budget in plan["outage_quarters"]:
                    for mode in MODES:
                        certified = inherited[mode]
                        threshold = Q(edges[tag][arm][str(budget)][mode]["with_battery_kW"])
                        need((cap >= threshold) == (certified is not None and certified >= budget),
                             "reproduce each inherited fixed-cap classification")
                        counts["inherited_classifications_checked"] += 1
    need(counts["inherited_classifications_checked"] == plan["site_paths"]*len(CAPS)*len(plan["outage_quarters"])*len(MODES),
         "complete inherited path comparisons")
    return dict(counts)


def evaluate(plan, context, anchors, old, marker):
    plant, paths = series(context, plan)
    need(len(paths) == len(set(paths.values())) == plan["distinct_zero_solar_traces"], "count distinct physical traces")
    edges = {}
    for (tag, arm), path in sorted(paths.items()):
        edges.setdefault(tag, {})[arm] = frontier(path, plant, plan["outage_quarters"])
    parity = inherited_checks(plan, edges, anchors, old)
    return marker | {
        "caps": edges, "inherited_controls": parity,
        "inherited_date_rows_by_forcing": dict(Counter(row["forcing"] for row in old["rows"])),
        "summary": summary(edges, plan["outage_quarters"]),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, context, anchors, old, method = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh wind import study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned wind import method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, context, anchors, old, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first wind import outcome")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan, context, anchors, old, marker)), "byte-identical import replay")
        print(args.study_sha256)
    else:
        from audit_import import audit
        checked = audit(plan, context, anchors, old, read(result), marker, args.thermal_root)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
