"""Certify exact wind-outage budgets at the inherited thermal site caps."""

import argparse
from fractions import Fraction as Q
from functools import cache
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-wind-floor-v1")
sys.path.insert(0, str(PARENT))
import run_wind_floor as wind_floor
from run_wind_floor import ARMS, CAPS, arguments, change, claim, digest, encode, need, read, series

RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-wind-floor-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_outage.py", "audit_outage.py")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["wind_floor_receipt_sha256"], "pinned wind-floor receipt")
    receipt = read(RECEIPT)
    roots = {"energy-orchestration": OWNER, "solar-capture": solar_root, "demand-flexibility": thermal_root}
    for path, pin in receipt["files_sha256"].items():
        name, *rest = Path(path).parts
        root = roots[name]
        child = root.joinpath(*rest)
        need(child.resolve().is_relative_to(root.resolve()) and digest(child) == pin, "verified source across owners")
    prior_plan, context, _, old_method = wind_floor.bind(thermal_root, solar_root)
    outcome = PARENT / "results/study.json"
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and read(PARENT / "freeze.json") == old_method and digest(outcome) == receipt["study_sha256"]
         and all(plan[k] == prior_plan[k] for k in ("site_paths", "quarters_per_path")), "pinned wind-floor study")
    method = {"study": plan["study"], "wind_floor_receipt_sha256": plan["wind_floor_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, context, read(outcome), method


def integer_stock(path, cap, plant):
    normal = [change(load-wind, cap, plant) for load,wind in path]
    zero = [change(load, cap, plant) for load,_ in path]
    need(all(a >= b for a,b in zip(normal,zero,strict=True)), "stock update is monotone in wind")
    bounds = plant.capacity,plant.opening,plant.closing
    scale = lcm(*(x.denominator for x in (*normal,*zero,*bounds)))
    limit, opening, terminal = [int(x*scale) for x in bounds]
    return (limit, opening, terminal,
            [(int(delta*scale), load-wind-cap <= plant.discharge) for (load,wind),delta in zip(path,normal,strict=True)],
            [(int(delta*scale), load-cap <= plant.discharge) for (load,_),delta in zip(path,zero,strict=True)])


def forward(steps, capacity, opening, target):
    stock = [opening]
    for i, (delta,power_ok) in enumerate(steps, 1):
        x = min(capacity, stock[-1]+delta)
        if not power_ok or x < (target if i == len(steps) else 0):
            return None
        stock.append(x)
    return stock


def contiguous(nominal, outage, prefix, capacity, target):
    n = len(outage)
    need_at = [0]*n+[target]
    for i in reversed(range(n)):
        need_at[i] = max(0, need_at[i+1]-nominal[i][0])
    fail_length = n+1
    failed = None
    for start in range(n):
        stock = prefix[start]
        for i in range(start,min(n,start+fail_length-1)):
            delta,power_ok = outage[i]
            stock = min(capacity, stock+delta)
            if not power_ok or stock < need_at[i+1]:
                fail_length, failed = i-start+1, [start,i+1]
                break
    return fail_length-1, failed


def arbitrary(normal, outage, prefix, capacity, target, last_budget):
    n = len(outage)
    previous, old_masks = prefix, [0]*(n+1)
    for budget in range(1,last_budget+1):
        current, masks = [prefix[0]], [0]
        for i, ((wind_step,_),(zero_step,power_ok)) in enumerate(zip(normal,outage,strict=True)):
            good = min(capacity, current[-1]+wind_step)
            bad = min(capacity, previous[i]+zero_step)
            if not power_ok:
                return budget-1, old_masks[i] | (1 << i)
            if bad < good:
                stock, mask = bad, old_masks[i] | (1 << i)
            else:
                stock, mask = good, masks[-1]
            if stock < (target if i+1 == n else 0):
                return budget-1, mask
            current.append(stock)
            masks.append(mask)
        previous, old_masks = current, masks
    raise ValueError("arbitrary placement must include its failing contiguous window")


def budgets(path, cap, plant):
    capacity, opening, target, nominal, outage = integer_stock(path, cap, plant)
    n = len(path)
    prefix = forward(nominal, capacity, opening, target)
    if prefix is None:
        return {"contiguous": None, "arbitrary": None, "first_contiguous_failure": [0,0], "first_arbitrary_failure_mask": 0}
    if forward(outage,capacity,opening,target) is not None:
        return {"contiguous":n, "arbitrary":n, "first_contiguous_failure":None, "first_arbitrary_failure_mask":None}
    one, interval = contiguous(nominal,outage,prefix,capacity,target)
    many, mask = arbitrary(nominal,outage,prefix,capacity,target,one+1)
    need(interval is not None and 0 <= many <= one < n and mask.bit_count() == many+1,
         "both minimal failing budgets have a concrete outage")
    return {"contiguous":one, "arbitrary":many, "first_contiguous_failure":interval, "first_arbitrary_failure_mask":mask}


def summarize(rows, checkpoints):
    def group(group_rows):
        result = {}
        for cap in CAPS:
            histories = [row["arms"][arm][cap] for row in group_rows for arm in ARMS]
            hit = [item for item in histories if item["arbitrary"] is not None]
            gaps = [item["contiguous"]-item["arbitrary"] for item in hit]
            result[cap] = {"paths":len(histories), "nominal_feasible":len(hit),
                           "strictly_lower_arbitrary_budgets":sum(g > 0 for g in gaps), "largest_budget_drop":max(gaps,default=None),
                           "guarantee_counts": {mode:{str(k):sum(item[mode] >= k for item in hit) for k in checkpoints}
                                                for mode in ("contiguous","arbitrary")}}
        return result
    return {"all_paths":group(rows),
            "by_forcing":{tag:group([r for r in rows if r["forcing"]==tag]) for tag in sorted({r["forcing"] for r in rows})}}


def evaluate(plan, context, old, marker):
    plant, paths = series(context, plan)
    solve = cache(budgets)
    rows = []
    for baseline in old["rows"]:
        tag = baseline["forcing"]
        arms = {}
        for arm in ARMS:
            caps = {}
            for name in CAPS:
                previous = baseline["arms"][arm][name]
                cap = Q(previous["cap_kW"])
                proof = solve(paths[tag,arm],cap,plant)
                floor = previous["minimum_fraction"]
                need((proof["arbitrary"] is None) == (floor is None)
                     and (proof["arbitrary"] == plan["quarters_per_path"]) == (floor is not None and Q(floor)==0),
                     "zero and all outage parity with wind-floor predecessor")
                caps[name] = proof | {"cap_kW":cap}
            arms[arm] = caps
        rows.append({"forcing":tag, "dates":baseline["dates"], "arms":arms})
    solve.cache_clear()
    need(len(rows)*len(ARMS) == plan["site_paths"], "all inherited path roles")
    return marker | {"rows":rows, "summary":summarize(rows,plan["outage_quarter_checkpoints"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("action", choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, context, old, method = bind(args.thermal_root,args.solar_root)
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh wind outage study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned wind outage method")
    marker = {"study":plan["study"], "freeze_sha256":args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result,evaluate(plan,context,old,marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first wind outage outcome")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan,context,old,marker)), "byte-identical wind outage replay")
        print(args.study_sha256)
    else:
        from audit_outage import audit
        checked = audit(plan,context,old,read(result),marker,args.thermal_root)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
