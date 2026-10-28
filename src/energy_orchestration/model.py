"""Site-bus conventions, synthetic scenarios and causal observation views."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import math
import random

DT = 0.25
STEP = 0.25
CAPACITY = 2.0
INITIAL = 4
STATES = 9
EFF = 0.9
POWER = 3.0
DEGRADATION = 0.02
CURTAILMENT = 0.001
UNMET = 100.0
CRITICAL_SHARE = 0.6


def stamp(start, interval):
    return (datetime.fromisoformat(start.replace("Z", "+00:00")) +
            timedelta(hours=DT * interval)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class Frame:
    load: float
    pv: float
    wind: float
    buy: float
    sell: float
    grid: float

    def __post_init__(self):
        if not all(math.isfinite(v) for v in asdict(self).values()):
            raise ValueError("nonfinite scenario value")
        if min(self.load, self.pv, self.wind, self.grid) < 0 or self.sell > self.buy:
            raise ValueError("invalid demand/generation/limits or buy/sell tariff")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    start: str
    actual: tuple[Frame, ...]
    forecast: tuple[Frame, ...]
    issued_at: str
    regime: str

    def __post_init__(self):
        if not self.actual or len(self.actual) != len(self.forecast):
            raise ValueError("empty or unaligned scenario")
        if self.issued_at > self.start:
            raise ValueError("forecast unavailable at scenario start")


@dataclass(frozen=True)
class Observation:
    scenario_id: str
    index: int
    observed_at: str
    state: int
    current: Frame
    forecast: tuple[Frame, ...]
    remaining: int
    issued_at: str


def generate(seed, intervals=96):
    """Independent RNGs: forecast contains no future realized random innovations."""
    rng = random.Random(seed)
    regime = ["nominal", "ramps", "spike", "negative-price", "bias", "outage"][seed % 6]
    actual, forecast = [], []
    scale = rng.uniform(0.8, 1.2)
    for t in range(intervals):
        hour = t * DT
        load = scale * (1.8 + 0.6 * math.sin((hour - 6) * math.pi / 12))
        pv = 3.2 * max(0.0, math.sin((hour - 6) * math.pi / 12))
        wind = 0.7 + 0.4 * math.sin(hour * 1.7 + seed)
        buy = 0.38 if 17 <= hour < 21 else 0.13
        if regime == "negative-price" and 10 <= hour < 14:
            buy = -0.08
        sell = min(0.05, buy - 0.02)
        forecast.append(Frame(load, pv, wind, buy, sell, 4.0))
        actual_load = max(0.0, load + rng.uniform(-0.3, 0.3))
        actual_pv = max(0.0, pv + rng.uniform(-0.25, 0.25))
        actual_wind = max(0.0, wind + rng.uniform(-0.2, 0.2))
        if regime == "ramps" and t % 12 < 4:
            actual_pv *= 0.15
        if regime == "spike" and 18 <= hour < 19:
            actual_load += 3.0
        if regime == "bias":
            actual_load *= 1.25
            actual_pv *= 0.75
        grid = 0.0 if regime == "outage" and 18 <= hour < 20 else 4.0
        actual.append(Frame(actual_load, actual_pv, actual_wind, buy, sell, grid))
    start = f"2026-01-{1 + seed % 28:02}T00:00:00Z"
    return Scenario(f"synthetic-site-{seed:04}", start, tuple(actual), tuple(forecast),
                    stamp(start, -96), regime)


def scenario_dict(scenario):
    return asdict(scenario)


def scenario_from_dict(data):
    return Scenario(data["scenario_id"], data["start"],
                    tuple(Frame(**f) for f in data["actual"]),
                    tuple(Frame(**f) for f in data["forecast"]),
                    data["issued_at"], data["regime"])

