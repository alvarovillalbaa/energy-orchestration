"""Verify exact wind guarantees with independently reconstructed site paths."""

from collections import Counter
from fractions import Fraction as Q

from audit_no_preview import verify_cap
from run_grid_cap import THERMAL_PATHS
from run_transfer import DEADLINE, RECOVERY, START
from run_wind_floor import ARMS, CAPS, OWNER, SITE_COMPARISON, encode, need, read, summarize


def literal_paths(thermal_root, slots):
    recovery = read(thermal_root / RECOVERY)["comparisons"]
    offers = {item["scenario_id"]: item["profiles_kw"] for item in read(thermal_root / THERMAL_PATHS[-1])["offers"]}
    paths = {}
    for row in read(OWNER / SITE_COMPARISON)["rows"]:
        if row["grid_limit_kw"] != 4 or row["thermal_arm"] != "treatment":
            continue
        tag = row["scenario_id"]
        profiles = offers[tag]
        choices = recovery[tag]["deadlines"][str(DEADLINE)]["limits"]
        for arm in ARMS:
            path = []
            for i, record in enumerate(row["ledger"]):
                hour = i // 4
                treatment = Q(record["thermal_requested_kw"])
                need(record["slot"] == i and record["thermal_hour"] == hour
                     and treatment == Q(profiles["treatment"][hour]), "literal link to held thermal command")
                new = treatment
                if arm != "original" and hour >= START:
                    if hour < START+DEADLINE:
                        new = Q(choices[arm]["electrical_path_kW"][hour-START])
                    else:
                        new = Q(profiles["baseline"][hour])
                gross = Q(record["total_requested_kw"])-treatment+new
                wind = Q(record["frame"]["wind"])
                need(gross >= 0 and wind > 0, "valid authored gross demand and wind")
                path.append((gross, wind))
            need(len(path) == slots and (tag, arm) not in paths, "same literal site support")
            paths[tag, arm] = tuple(path)
    return paths


def check_floor(path, cap, plant, proof):
    token = proof["minimum_fraction"]
    retained = Q(1) if token is None else Q(token)
    cut = proof["certificate"]
    slack = [cap-load+retained*wind for load, wind in path]
    deltas = [plant.hours * (min(plant.charge, z)*plant.eta_charge if z >= 0 else z/plant.eta_discharge)
              for z in slack]
    if token is not None:
        reserve = plant.closing
        for delta in reversed(deltas):
            need(0 <= reserve <= plant.capacity, "attainable backwards suffix reserve")
            reserve = max(Q(0), reserve-delta)
        need(0 <= retained <= 1 and reserve <= plant.opening and min(slack) >= -plant.discharge,
             "a feasible causal reserve and converter at the reported minimum")

    kind = cut["kind"]
    if kind == "zero_floor":
        need(token is not None and retained == 0, "the zero fraction attains the domain floor")
    elif kind == "discharge_power":
        slot = cut["slot"]
        need(0 <= slot < len(path) and (-slack[slot] > plant.discharge if token is None
                                        else retained > 0 and -slack[slot] == plant.discharge),
             "strict exclusion at full wind or binding pointwise discharge")
    else:
        a, b = cut["interval"]
        origin = plant.opening if a == 0 else plant.capacity
        required = plant.closing if b == len(path) else Q(0)
        deficit = origin + sum(deltas[a:b]) - required
        need(kind == "stock" and 0 <= a < b <= len(path)
             and Q(cut["origin_kWh"]) == origin and Q(cut["required_kWh"]) == required
             and (deficit < 0 if token is None else retained > 0 and deficit == 0
                  and any(z <= plant.charge for z in slack[a:b])),
             "strict exclusion at full wind or stock cut with positive left slope")
    return token is not None


def audit(plan, context, prior, saved, marker, thermal_root):
    _, (inputs, _, _), _ = context
    plant = inputs[0]
    quarters = plan["quarters_per_path"]
    paths = literal_paths(thermal_root, quarters)
    checkpoints = plan["wind_fraction_checkpoints"]
    need(all(saved[k] == v for k, v in marker.items())
         and set(paths) == {(tag, arm) for tag, roles in saved["anchors"].items() for arm in roles},
         "same experiment and complete reconstructed path roles")
    counts = Counter()
    caps = {}
    for (tag, arm), path in paths.items():
        frozen = saved["anchors"][tag][arm]
        need(frozen.keys() == set(checkpoints), "complete wind retention checkpoints")
        for fraction in checkpoints:
            net = [load-Q(fraction)*wind for load, wind in path]
            caps[tag, arm, fraction] = verify_cap(net, plant, frozen[fraction])[0]
            counts["minimum_grid_caps_verified"] += 1

    for inherited, row in zip(prior["rows"], saved["rows"], strict=True):
        tag = inherited["forcing"]
        need(row["dates"] == inherited["dates"] and row["forcing"] == tag
             and row["arms"].keys() == set(ARMS), "same measured-solar date cohort and thermal arms")
        for arm in ARMS:
            old = inherited["arms"][arm]
            need(caps[tag, arm, "1"] == Q(old["no_solar"]["with_battery_kW"])
                 and row["arms"][arm].keys() == set(CAPS), "same nominal wind and inherited cap roles")
            for name in CAPS:
                cap = Q(old["inherited_caps_kW"][name])
                proof = row["arms"][arm][name]
                need(Q(proof["cap_kW"]) == cap and proof["load_margin_kW"].keys() == set(checkpoints),
                     "same cap for the direct and inverse problems")
                finite = check_floor(paths[tag, arm], cap, plant, proof)
                for fraction in checkpoints:
                    margin = cap-caps[tag, arm, fraction]
                    need(Q(proof["load_margin_kW"][fraction]) == margin
                         and (finite and Q(proof["minimum_fraction"]) <= Q(fraction)) == (margin >= 0),
                         "matching exact cap margin and attained wind floor")
                counts["inherited_cap_roles_verified"] += 1
                counts["finite_wind_floors" if finite else "full_wind_exclusions"] += 1
                counts[f'{proof["certificate"]["kind"]}_certificates'] += 1
                counts["quarter_stock_checks"] += quarters
    need(counts["inherited_cap_roles_verified"] == len(CAPS)*plan["site_paths"]
         and encode(saved["summary"]) == encode(summarize(saved["rows"], checkpoints)), "complete paired summary")
    return {"status": "PASS", **counts}
