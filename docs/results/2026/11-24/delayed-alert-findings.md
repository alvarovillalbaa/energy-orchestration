# Cost of delaying a cold alert on the EN-03 dispatch tree

At the 4 kW import limit, an alert that detects **54.315% of cold
futures** saves **40.550 Wh** of expected import when delivered any
time through hour 17. At hour 23 it still saves **26.815 Wh**,
about two thirds of its initial value. The authored alert has
zero false positives. Savings are relative to using only the
natural identification of the future at hour 24.
[Method and proof](../../../../successors/delayed-alert-v1/reference.md)

| Cold detection sensitivity | Hour 0 (Wh) | Hour 22 (Wh) | Hour 23 (Wh) | Latest hour preserving all positive savings |
| --- | ---: | ---: | ---: | ---: |
| 100% | 122.449 | 121.138 | 74.259 | 17 |
| 54.315% | 40.550 | 38.641 | 26.815 | 17 |
| 37.509% | 14.485 | 13.311 | 11.710 | 21 |
| 22.250% | 3.455 | 3.455 | 3.202 | 22 |
| 10.183% | 0 | 0 | 0 | — |
| 0% | 0 | 0 | 0 | — |

Each row is a registered channel, with detection probabilities
and energy rounded for display. At the lower tested sensitivity of
22.250%, all of the smaller early gain remains available at hour 22.
All 12 channels with positive initial gains still save some import
at hour 23. At hour 24 the observed forcing identifies the future
before dispatch and the gain is zero for every channel. The comparison
does not specify a sensitivity threshold between the registered
channels. [Complete frontier](../../../../successors/delayed-alert-v1/results/study.json)

The controller shares its actions before the alert. The reported
optimum carries one thermal stock and one battery inventory into
both report paths. At 4 kW all **350 matched savings** agree exactly
between the continuous inventory and quarter-kWh lattice. The
700 cases at 2 kW retain the cold-support infeasibility. That
refusal also applies at perfect sensitivity, because the cold
branch contributes positive unconditional probability and fails
even with early disclosure.

The audit rebuilds all 25 forward layers, checks 153,920 exact
polygon supports and verifies all 700 attainable report-stage optima.
The existing branch and posterior suffix proofs are reopened in
place. Both report files replay exactly in Python 3.11 and 3.12.
[Independent audit](../../../../successors/delayed-alert-v1/results/audit.json) ·
[Owner verification](delayed-alert-verification.json)

The result applies to the simulated forcing, service constraints,
observation timing and one-sided alert family. Real forecast calibration,
site validation and operating authority remain open.
