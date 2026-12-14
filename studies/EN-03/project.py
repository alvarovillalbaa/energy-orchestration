"""Optional local validation of archived EN-04 and EN-05 against the portable hourly profiles."""

import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
p = json.loads((here / "protocol.json").read_bytes())
producer = root / "thermal-efficiency/successors/thermal-response-exchange-v1/results/producer.json"
offers = root / "demand-flexibility/successors/thermal-offer-exchange-v1/results/offers.json"
for f, pin in [(producer, "en04_sha256"), (offers, "en05_sha256")]:
    if hashlib.sha256(f.read_bytes()).hexdigest() != p[pin]:
        raise ValueError("unrecognized source")
data = json.loads(offers.read_bytes())
if data["producer_file_sha256"] != p["en04_sha256"] or data["empirical_validation"]:
    raise ValueError("source binding")
profiles = {}
for offer in data["offers"]:
    if not (offer["admissible"] and offer["complete"] and offer["units"]["power"] == "kW"
            and offer["control_owner"] == "EN-04-thermal-exchange"
            and offer["producer_artifact_id"] == json.loads(producer.read_bytes())["artifact_id"]):
        raise ValueError("inadmissible trajectory")
    profiles[offer["scenario_id"]] = offer["profiles_kw"]
file = here / "offers.json"
raw = (json.dumps(profiles, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
if file.exists():
    if file.read_bytes() != raw:
        raise ValueError("projection changed")
else:
    with file.open("xb") as stream:
        stream.write(raw)
