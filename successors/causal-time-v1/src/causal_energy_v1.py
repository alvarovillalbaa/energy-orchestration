"""Source-bound UTC chronology correction for the frozen EN-03 simulator."""

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from energy_orchestration.model import (DT, Frame, Observation, Scenario, generate,
                                        scenario_dict)
from energy_orchestration.runner import replay as baseline_replay, run as baseline_run
from energy_orchestration.simulator import Simulator as BaselineSimulator, digest

VERSION = "en03-causal-time/1.0.1"
BASELINE_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_FREEZE_SHA256 = "e9b9f46b0600bbab5479dab17d6862a1e03378e24afe4c368e0160549731a772"
EXPECTED_BINDING_SHA256 = "54925adab6d804eb10f63bc5e5b223da659b6ee3aa48e38901035e0ebc113212"
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})")
SCENARIO_FIELDS = {"scenario_id", "start", "actual", "forecast", "issued_at", "regime"}
FRAME_FIELDS = {"load", "pv", "wind", "buy", "sell", "grid"}


def instant(value):
    """Parse an explicit aware timestamp; no host timezone or lexical ordering."""
    if not isinstance(value, str) or STAMP.fullmatch(value) is None:
        raise ValueError("timestamp requires explicit Z or +/-HH:MM offset and at most six fractional digits")
    if not value.endswith("Z"):
        offset_hour, offset_minute = int(value[-5:-3]), int(value[-2:])
        if offset_hour > 23 or offset_minute > 59:
            raise ValueError("timestamp offset hour/minute outside 00..23/00..59")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid timestamp instant") from exc


def canonical(value, *, timespec="microseconds"):
    return instant(value).isoformat(timespec=timespec).replace("+00:00", "Z")


def _json_value(value):
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def _frame(data):
    if not isinstance(data, dict) or set(data) != FRAME_FIELDS:
        raise ValueError("frame requires the six declared power/tariff channels")
    for name, value in data.items():
        if type(value) not in (int, float):
            raise ValueError("frame channel must be numeric: " + name)
        try:
            finite = math.isfinite(value)
        except OverflowError as exc:
            raise ValueError("frame channel exceeds finite support: " + name) from exc
        if not finite:
            raise ValueError("frame channel must be finite: " + name)
    return Frame(**data)


def scenario_from_dict(data):
    """Admit 1..96 fixed 15-minute rows after comparing actual UTC instants."""
    if not isinstance(data, dict) or set(data) != SCENARIO_FIELDS:
        raise ValueError("unsupported scenario fields")
    for name in ("scenario_id", "regime"):
        if not isinstance(data[name], str) or not data[name].strip():
            raise ValueError("nonempty scenario identity and regime required")
    start, issued = instant(data["start"]), instant(data["issued_at"])
    if issued > start:
        raise ValueError("forecast issued after scenario start")
    actual, forecast = data["actual"], data["forecast"]
    if (not isinstance(actual, (list, tuple)) or not isinstance(forecast, (list, tuple)) or
            not 1 <= len(actual) <= 96 or len(actual) != len(forecast)):
        raise ValueError("aligned 1..96 actual/forecast rows required")
    # Validate the last implied interval endpoint too, including date rollover.
    try:
        start + timedelta(hours=DT * len(actual))
    except OverflowError as exc:
        raise ValueError("scenario horizon overflows UTC calendar") from exc
    return Scenario(data["scenario_id"], canonical(data["start"]),
                    tuple(_frame(row) for row in actual), tuple(_frame(row) for row in forecast),
                    canonical(data["issued_at"]), data["regime"])


def _scenario(value):
    return scenario_from_dict(scenario_dict(value) if isinstance(value, Scenario) else value)


def _observation(value, scenario):
    if not isinstance(value, Observation):
        raise ValueError("typed observation required")
    if type(value.index) is not int or not 0 <= value.index < len(scenario.actual):
        raise ValueError("observation index outside scenario")
    if type(value.state) is not int or not 0 <= value.state <= 8:
        raise ValueError("observation state outside declared lattice")
    for frame in (value.current, *value.forecast):
        if not isinstance(frame, Frame):
            raise ValueError("typed observation frame required")
        _frame(asdict(frame))
    expected_time = instant(scenario.start) + timedelta(hours=DT * value.index)
    observed, issued = instant(value.observed_at), instant(value.issued_at)
    if observed != expected_time:
        raise ValueError("observation does not match fixed 15-minute row chronology")
    if issued > observed or issued != instant(scenario.issued_at):
        raise ValueError("observation forecast issuance is future or foreign")
    if type(value.remaining) is not int or value.remaining != len(scenario.actual) - value.index:
        raise ValueError("observation remaining horizon mismatch")
    if value.current != scenario.actual[value.index] or value.forecast != scenario.forecast[value.index + 1:]:
        raise ValueError("observation current row or forecast suffix mismatch")
    return replace(value, observed_at=canonical(value.observed_at, timespec="auto"),
                   issued_at=canonical(value.issued_at))


class Simulator(BaselineSimulator):
    """Reject time/source inconsistencies before resetting or advancing state."""

    def reset(self, scenario):
        source_binding()
        accepted = _scenario(scenario)
        return super().reset(accepted)

    def observe(self, as_of=None):
        if as_of is not None:
            expected = instant(self.scenario.start) + timedelta(hours=DT * self.index)
            if instant(as_of) != expected:
                raise ValueError("observation time must equal current simulator instant")
        return _observation(super().observe(), self.scenario)

    def step(self, operation_id, observation, proposal, *, reason=None):
        accepted = _observation(observation, self.scenario)
        return super().step(operation_id, accepted, proposal, reason=reason)


def source_binding():
    """Bind current release bytes and preserve their original archive lineage."""
    path = BASELINE_ROOT / "experiments/freeze.json"
    actual_freeze = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_freeze != EXPECTED_FREEZE_SHA256:
        raise ValueError("baseline freeze identity changed")
    binding_path = Path(__file__).resolve().parents[1] / "baseline-binding.json"
    if hashlib.sha256(binding_path.read_bytes()).hexdigest() != EXPECTED_BINDING_SHA256:
        raise ValueError("successor baseline binding changed")
    binding = json.loads(binding_path.read_text())
    archive = BASELINE_ROOT / "experiments/frozen-source.tar.gz"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != binding["original_archive_sha256"]:
        raise ValueError("original frozen archive changed")
    for name, expected in binding["files"].items():
        if hashlib.sha256((BASELINE_ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError("baseline release source mismatch: " + name)
    return {"freeze_sha256": actual_freeze,
            "baseline_binding_sha256": EXPECTED_BINDING_SHA256,
            "original_archive_sha256": binding["original_archive_sha256"],
            "files": binding["files"],
            "successor_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def run(submitted, arm):
    """Normalize and validate the scenario before any policy receives a row.

    The original runner is reused only after the complete immutable scenario
    passes the boundary. Its controller, physics, fallback and budgets are unchanged.
    """
    binding = source_binding()
    original = scenario_dict(submitted) if isinstance(submitted, Scenario) else submitted
    accepted = scenario_from_dict(original)
    original = _json_value(original)
    return _json_value({"schema_version": VERSION, "source_binding": binding,
                        "submitted_scenario": original, "submitted_scenario_sha256": digest(original),
                        "information_regime": "perfect_future_research_bound" if arm["policy"] == "oracle" else "causal",
                        "record": baseline_run(accepted, arm)})


def replay(artifact):
    if artifact["schema_version"] != VERSION or artifact["source_binding"] != source_binding():
        raise ValueError("successor version or source binding mismatch")
    submitted = artifact["submitted_scenario"]
    if digest(submitted) != artifact["submitted_scenario_sha256"]:
        raise ValueError("submitted scenario hash mismatch")
    expected = _json_value(scenario_dict(scenario_from_dict(submitted)))
    if artifact["record"]["scenario"] != expected:
        raise ValueError("normalized scenario differs from admitted instants or rows")
    information = "perfect_future_research_bound" if artifact["record"]["arm"]["policy"] == "oracle" else "causal"
    if artifact["information_regime"] != information:
        raise ValueError("controller information regime mismatch")
    return {"schema_version": VERSION, "normalization_verified": True,
            "information_regime": information, **baseline_replay(artifact["record"])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo")
    demo.add_argument("--seed", type=int, default=0)
    demo.add_argument("--intervals", type=int, default=8)
    demo.add_argument("--policy", choices=("rule", "mpc", "robust", "oracle"), default="mpc")
    repeat = sub.add_parser("replay")
    repeat.add_argument("artifact", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            if not 1 <= args.intervals <= 96:
                raise ValueError("interval count must be 1..96")
            arm = {"arm_id": "causal-time-v1-" + args.policy, "policy": args.policy,
                   "forecast": "vintage", "horizon": args.intervals, "deadline_ms": 2000}
            result = run(generate(args.seed, args.intervals), arm)
        else:
            result = replay(json.loads(args.artifact.read_text()))
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        print(json.dumps({"schema_version": VERSION, "status": "invalid_input", "error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
