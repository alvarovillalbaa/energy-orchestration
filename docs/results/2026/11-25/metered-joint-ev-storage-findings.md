# Joint EV and battery dispatch improves 19 daily peaks

Joint scheduling lowered the minimum hourly import peak on **19 of 73**
charging days relative to the better of two fixed EV schedules, each
already paired with an optimally dispatched battery. The other 54 days
tie exactly. The mean peak gain is bounded by **83.884–83.900 W** across
all 73 days, and the largest gain rounds to **1.331 kW**.
The [protocol](../../../../successors/metered-joint-ev-storage-v1/protocol.json)
uses the same EV session energy, modeled windows and battery limits as the
earlier comparison. [Open Power System Data household release](https://data.open-power-system-data.org/household_data/2020-04-15)

| Schedule with 2 kWh PV-only battery | Charging days reaching 20% below the recorded daily peak |
| --- | ---: |
| Recorded EV schedule | 25/73 |
| Clock-shifted EV schedule | 27/73 |
| Better fixed schedule per day | 27/73 |
| Joint EV and battery schedule | 34/73 |

The first capture certifies 18 improvements and one unresolved sign
inside the one-watt precision bracket. A subsequent check held each
captured EV schedule fixed and derived its exact conditional battery
optimum. That tightened two upper bounds and certified the unresolved
day at a 0.270 W gain, with the lower bound from the background-only
optimum attained. The first capture is retained byte for byte. There are
85 exact peak optima across 87 admitted days. The two remaining brackets
are 1 W and 0.09 W wide. All 14 no-charge days agree exactly with
the fixed-schedule comparison.
[First capture](../../../../successors/metered-joint-ev-storage-v1/results/study.json) ·
[Witness audit](../../../../successors/metered-joint-ev-storage-v1/results/witness-audit.json)

The calculation preserves 103 inferred sessions and checks 2,088
hourly witness balances, including surplus-only charging, rate and stock
limits, and session energy at departure. The retained calendar includes
271 unavailable and eight boundary-censored dates. The exact feasibility
test at the 20% targets agrees with the separately rescheduled fixed
witnesses on all 41 successful days across charging days and controls.
[EN-05 charging policy and data lineage](../../../../../demand-flexibility/successors/causal-ev-shift-v1/README.md) ·
[Verification](metered-joint-ev-storage-verification.json)

These counterfactual gains assume advance knowledge of the metered hourly
background, modeled EV connection windows, and a battery that starts
empty each day. The objective is hourly peak power. Connection telemetry,
prospective dispatch, subhour peaks, total-energy optimization and field
performance remain separate questions.
