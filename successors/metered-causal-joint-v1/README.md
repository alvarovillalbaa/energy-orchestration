# Hour-by-hour EV and PV-battery coordination

The study reuses the measured household intervals and inferred EN-05
connection windows of the [joint perfect-foresight benchmark](../metered-joint-ev-storage-v1/README.md).
It compares the published clock-based EV rule with jointly planned EV
charging and battery use. Both have the same energy obligation and
equipment limits. [OPSD household release](https://data.open-power-system-data.org/household_data/2020-04-15)

At each modeled hour a controller has the completed profiles of up to
seven earlier admitted dates, the battery state, the previous import
peak and the active EV session card. It plans the remaining day using
the per-hour median of those profiles. It searches the one-watt grid
for the lowest forecast import cap, taking only the first EV command
and replanning after that hour. Unreleased EV sessions are omitted
from the plan. All forecasts and commands are retained.

Each EV rule is run with two battery policies. Tracking can respond to
an ideal instantaneous net meter within the modeled constant-power
hour. A pre-issued battery command may only be reduced to respect
actual surplus or demand. Both use the same peak planning rule and
physical stock equations.

The active-session frontier comes from the frozen parent. A reversed
required-stock check tests the issued cap and the previous watt. The
metered rollout checks service, loss, import and stock balances for each
arm and compares realized peaks with the parent's retrospective bounds.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/metered-causal-joint-findings.md) · [Verification](../../docs/results/2026/11-25/metered-causal-joint-verification.json)
