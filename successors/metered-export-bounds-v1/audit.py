"""Reopen meters and certify both endpoints through explicit time allocations."""

from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json

from run import HERE, bind, parent_module


def check(condition, message):
    if not condition:
        raise ValueError(message)


def serial(value):
    return (json.dumps(value, default=str, separators=(",", ":"), sort_keys=True) + "\n").encode()


def rebuild(p, hourly, meters, independent):
    raw, count = independent.observations(hourly, p)
    start, end = meters.window(p)
    dates = (end - start).days
    records, dispositions = [], Counter()
    hash_mask = sha256()
    for site in p["sites"]:
        fields = [f"{site}_grid_{side}" for side in ("import", "export")]
        for offset in range(dates):
            today = start + timedelta(days=offset)
            admitted = []
            for j in range(24):
                date = today + timedelta(hours=j)
                status, pair = independent.increment(raw, date, fields)
                dispositions[status] += 1
                iso = date.isoformat()
                hash_mask.update(serial([site, iso, status, pair]))
                if pair is not None:
                    admitted.append((site, iso, *pair))
            if len(admitted) == 24:
                records.extend(admitted)
    counts = {"source_rows": count, "day_roles": dates * len(p["sites"]),
              "selected_hour_roles": dates * 24 * len(p["sites"]),
              "complete_days": len(records) // 24, "hour_dispositions": dict(dispositions)}
    return records, counts, hash_mask.hexdigest()


def witnesses(imp, exp, duration, export_rate, import_rate, cap, mode):
    import_time = imp / import_rate
    export_time = exp / export_rate
    separation = mode == "exclusive"
    if max(import_time, export_time) > duration or (separation and import_time + export_time > duration):
        return None
    largest_export_slot = duration - import_time if separation else duration
    high_witness_rate = exp / largest_export_slot if largest_export_slot else Q(0)
    check(high_witness_rate <= export_rate and largest_export_slot * high_witness_rate == exp
          and export_time * export_rate == exp and import_time * import_rate == imp,
          "sharp endpoint time allocations preserve directional energy")
    low = export_time * min(export_rate, cap)
    high = largest_export_slot * min(high_witness_rate, cap)
    check(0 <= low <= high <= exp, "elementary absolute bounds")
    if separation:
        check(high <= min(exp, duration * cap), "exclusive upper bound lies below overlap bound")
    return low, high


def main():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    record = json.loads((HERE / "results/study.json").read_bytes())
    meters, original, hourly, _ = bind(plan)
    rows, counts, tape = rebuild(original, hourly, meters, parent_module("independent"))
    check((counts, tape, len(rows)) == (
        record["source_counts"], record["parent_admission_sha256"], record["complete_day_nominal_hours"]),
        "independent input roster, values and reasons")
    check(sum(a > 0 and b > 0 for _, _, a, b in rows) == record["mixed_direction_hours"], "mixed coverage")
    check(record["primary_arm"] == ":".join(plan["primary"]), "primary case")
    interval_cases = endpoint_witnesses = aggregate_groups = 0
    registered = set()
    duration = Q(plan["nominal_interval_hours"])
    for (e, i), c, mode in product(plan["envelopes_export_import_kW"], plan["caps_kW"], plan["direction_modes"]):
        key = ":".join((e, i, c, mode))
        registered.add(key)
        rate_e, rate_i, cap = Q(e), Q(i), Q(c)
        digest = sha256()
        audit = {site: {"counts": Counter(), "energy_kWh": {t: Q(0) for t in (
            "imported", "exported", "lower", "upper", "net_first", "directional_first")},
                        "largest_errors": {}} for site in ("pooled", *original["sites"])}
        for site, utc, imported, exported in rows:
            bounds = witnesses(imported, exported, duration, rate_e, rate_i, cap, mode)
            net = exported - imported
            limit = cap * duration
            estimates = {"net_first": limit if net > limit else net if net >= 0 else Q(0),
                         "directional_first": exported if exported < limit else limit}
            states = {}
            interval_cases += 1
            if bounds is not None:
                endpoint_witnesses += 2
                for name, value in estimates.items():
                    states[name] = "above" if bounds[1] < value else "below" if bounds[0] > value else "inside"
                check(states["directional_first"] != "below"
                      and (mode != "overlap_allowed" or states["directional_first"] == "inside"), "directional cap order")
            digest.update(serial([site, utc, imported, exported, bounds, estimates, states]))
            for group in (audit["pooled"], audit[site]):
                tallies = group["counts"]
                tallies["source_hours"] += 1
                if bounds is None:
                    tallies["incompatible_hours"] += 1
                    continue
                tallies["compatible_hours"] += 1
                check(bounds[1] <= exported, "capped export cannot add energy")
                amounts = {"imported": imported, "exported": exported, "lower": bounds[0], "upper": bounds[1], **estimates}
                for label, value in amounts.items():
                    group["energy_kWh"][label] += value
                if exported:
                    tallies["export_positive_hours"] += 1
                mixed = bool(imported and exported)
                if mixed:
                    tallies["mixed_direction_hours"] += 1
                for arm, location in states.items():
                    label = f"{arm}_{location}"
                    tallies[label] += 1
                    if mixed:
                        tallies["mixed_" + label] += 1
                    value = estimates[arm]
                    error = max(bounds[0] - value, value - bounds[1])
                    prior = group["largest_errors"].get(label)
                    if error > 0 and (prior is None or prior["distance_kWh"] < error):
                        group["largest_errors"][label] = {
                            "site": site, "hour_label_utc": utc, "distance_kWh": error,
                            "imported_kWh": imported, "exported_kWh": exported,
                            "estimate_kWh": value, "attainable_kWh": bounds,
                        }
        check(record["arms"][key] == {
            "hourly_sha256": digest.hexdigest(), "groups": json.loads(serial(audit))}, "independent arm " + key)
        aggregate_groups += len(audit)
    check(registered == set(record["arms"]), "complete grid")
    print(json.dumps({"status": "PASS", "source_hours": len(rows), "cases_checked": interval_cases,
                      "sharp_endpoint_witnesses": endpoint_witnesses, "aggregate_groups": aggregate_groups}))


if __name__ == "__main__":
    main()
