"""Translate structured PV summaries into extremal block inventories."""

from datetime import date, timedelta


def need(condition, message):
    if not condition:
        raise ValueError(message)


def decode(row, ceiling, width, count):
    total, low, high, groups = row
    need(type(total) is type(low) is type(high) is int and 0 <= low <= high <= ceiling, "valid extrema and support")
    need(isinstance(groups, list), "band entries")
    base = (count, total, 0, ceiling)
    if low == high:
        need(not groups and total == count * low, "constant quarter")
        fixed = ((count, total, low, high),)
        return total, ((base,), fixed, fixed)
    ends = ((1, low, low, low), (1, high, high, high))
    previous = -1
    boxes = []
    for index, n, summed in groups:
        need(type(index) is type(n) is type(summed) is int and index > previous and n > 0, "ordered occupied bands")
        lo, hi = max(low, index * width), min(high, (index + 1) * width - 1)
        need(lo <= hi and n * lo <= summed <= n * hi, "band is realizable")
        boxes.append((n, summed, lo, hi))
        previous = index
    need(sum(n for n, *_ in boxes) == count - 2 and sum(s for _, s, *_ in boxes) == total - low - high,
         "bands reconcile count and power")
    return total, ((base,), (*ends, (count - 2, total - low - high, low, high)), (*ends, *boxes))


def read_schedule(payload, config, expected_fields):
    need(payload["source"] == expected_fields, "pinned producer schema, source, units and support")
    n = config["target_seconds"] // config["native_seconds"]
    expected = date.fromisoformat(config["first_date"])
    admitted, excluded = {}, {}
    for label, positions in payload["dates"]:
        need(label == expected.isoformat() and len(positions) == expected_fields["slots_per_date"], "canonical source dates")
        expected += timedelta(days=1)
        decoded = [None if row is None else decode(row, expected_fields["modeled_support_mW"],
                                                    expected_fields["band_width_mW"], n) for row in positions]
        incomplete = [i for i, row in enumerate(decoded) if row is None]
        if incomplete:
            excluded[label] = incomplete
            continue
        admitted[label] = [(previous[0], current[0], current[1]) for previous, current in zip(decoded, decoded[1:])]
    need(expected.isoformat() == config["end_exclusive"], "all registered dates")
    return admitted, excluded


def compress_groups(groups, extremize, power_scale):
    combined = {}
    for n, total, lo, hi in groups:
        for p, multiplicity in extremize(total, lo, hi, n):
            combined[p * power_scale] = combined.get(p * power_scale, 0) + multiplicity
    return tuple(sorted(combined.items()))
