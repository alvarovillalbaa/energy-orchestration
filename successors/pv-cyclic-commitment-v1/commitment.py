"""Preserve daily obligations while committing a fraction against past days."""


def opening_limits(tape, fraction, power, capacity, gain, use):
    level = low = high = 0
    for generation, base in tape:
        mismatch = generation - fraction * base
        if mismatch < -power:
            return None
        if mismatch < 0:
            level += mismatch * use
        else:
            level += min(power, mismatch) * gain
        low, high = min(low, level), max(high, level)
        if high - level > capacity:
            return None
    upper = capacity + level - high
    return (-low, upper) if level >= 0 and -low <= upper else None


def supports(interval, stock):
    return interval is not None and interval[0] <= stock <= interval[1]


def greatest(support, maximum, stride=1):
    if maximum % stride:
        raise ValueError("commitment grid must include full service")
    low, high = 0, maximum // stride + 1
    while high - low > 1:
        mid = (low + high) // 2
        if support(mid * stride):
            low = mid
        else:
            high = mid
    return low * stride


def commitment(historical, stock, max_level, stride, required, interval):
    def support(level):
        return sum(supports(interval(day, level), stock) for day in historical)

    level = greatest(lambda level: support(level) >= required, max_level, stride)
    return level, support(level), None if level == max_level else support(level + stride)


def dispatch(tape, fraction, opening, power, capacity, gain, use):
    stock = opening
    request = direct = delivered_stock = stored = curtailed_numerator = 0
    for supply, base in tape:
        target = fraction * base
        mismatch = supply - target
        request += target * use
        direct += min(target, supply) * use
        if mismatch < 0:
            withdrawn = min(-mismatch * use, power * use, stock)
            stock -= withdrawn
            delivered_stock += withdrawn
        else:
            charge = min(min(mismatch, power) * gain, capacity - stock)
            stock += charge
            stored += charge
            curtailed_numerator += mismatch * gain - charge
    if opening + stored - delivered_stock != stock or not 0 <= stock <= capacity:
        raise ValueError("exact inventory closure")
    return {"requested": request, "direct": direct, "stock_service": delivered_stock,
            "unmet": request - direct - delivered_stock, "charged": stored, "closing": stock,
            "curtailed_numerator": curtailed_numerator}
