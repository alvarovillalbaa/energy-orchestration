# Delayed battery telemetry with two local actuation interfaces

The earlier peak-reduction rule sees the same hour's net import or
surplus. This experiment delays supervisory meter reports by one or
two hours while keeping the same battery and household profiles.
Controlled and uncontrolled peak observations have the same delay.
[Frozen protocol](protocol.json) ·
[Earlier zero-delay study](../metered-peak-floor-v1/README.md)

For the first interface, the supervisor commits a charge or discharge
request using a forecast from the last report or the previous day's
same hour. The local device can only reduce that request when the
actual import or surplus is too small. For the second interface,
the supervisor sends an import ceiling. The local device uses
current net flow to choose its own action toward that ceiling.
Both interfaces assume ideal local headroom at hourly resolution.
[Metered household data](https://data.open-power-system-data.org/household_data/2020-04-15)

With no local observation and an uncertainty class that permits zero
headroom, every positive charge can require grid energy and every
positive discharge can create export. Zero is the only action that
guarantees both constraints in that class.

Replay from this directory with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
