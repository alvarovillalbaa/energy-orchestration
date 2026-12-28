# Fixed midnight debit for carried PV commitments

On the observed chronology at 2.1 kW with five-minute means and extrema,
the original delivery targets tolerate a fixed debit of **0.163114 Wh** (rounded)
at each of the 52 admitted midnights. The limiting handoff is July 13 to
July 14, 2023. At 1 Wh the minimum uniform reduction is **2 basis points**,
or 0.226 kWh of scheduled AC delivery across the 56 dates. At 5 Wh it is
**11 basis points**, or 1.244 kWh. Seven of the eight designs already
needed a reduction at zero debit.

## Sensitivity

The largest debit in the fourth column applies to each design's own
zero-debit-optimal delivery targets. At 0.1 Wh all eight of those
target schedules remain feasible. Values in parentheses show the extra
uniform reduction relative to each design's zero-debit optimum. Reductions
are in basis points of the scheduled PV delivery fraction.

| Converter | Five-minute summary | Ordering obligation | Max. debit at zero-debit optimum (Wh) | 0 Wh | 1 Wh | 5 Wh | 10 Wh |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2.1 kW | Mean | Observed chronology | 0.249347 | 13 | 16 (+3) | 30 (+17) | 46 (+33) |
| 2.1 kW | Mean | Any order | 0.393768 | 115 | 117 (+2) | 126 (+11) | 137 (+22) |
| 2.1 kW | Mean and extrema | Observed chronology | 0.163114 | 0 | 2 (+2) | 11 (+11) | 21 (+21) |
| 2.1 kW | Mean and extrema | Any order | 0.478266 | 16 | 17 (+1) | 20 (+4) | 36 (+20) |
| 4.62 kW | Mean | Observed chronology | 0.488398 | 74 | 76 (+2) | 83 (+9) | 93 (+19) |
| 4.62 kW | Mean | Any order | 0.433888 | 119 | 121 (+2) | 129 (+10) | 140 (+21) |
| 4.62 kW | Mean and extrema | Observed chronology | 0.320442 | 21 | 22 (+1) | 25 (+4) | 29 (+8) |
| 4.62 kW | Mean and extrema | Any order | 0.738753 | 39 | 40 (+1) | 43 (+4) | 46 (+7) |

At the four any-order zero-debit optima, the binding constraint is
the gap between the smallest guaranteed terminal stock and the largest
required opening. The lowest guaranteed net recharge across those
four cases is about 4.539 Wh per day. The any-order guarantee includes repeated days
and fixes the first-window commitment from each original profile.

## Evidence

The model inherits 346.5 Wh of usable deliverable stock, 81% round-trip
efficiency and both converter limits. The debit is paid from carried
stock before each linked opening. Six dates are excluded as before,
with four separate chronological runs and no bill across gaps. The
any-order replay visits all 56 profiles in reverse date order. An
invariant and adverse repeated-profile checks determine the any-order
boundary for the full roster. The replay checks one witness sequence.
[Parent study](pv-causal-carry-findings.md) ·
[TalTech source](https://data.taltech.ee/records/6hayh-x0h25)

An independent audit reconstructs the stock bounds, verifies 16
frontiers and all 40 minimum reductions, and rejects the immediately
smaller cut wherever a positive cut is needed. It reproduces 2,688
native day ledgers and 2,568 simulated midnight debits. A separate
Python 3.11 source tree reproduced the original Python 3.12 study
byte for byte with network and file writes disabled.
[Protocol](../../../../successors/pv-carry-midnight-debit-v1/protocol.json) ·
[Machine results](../../../../successors/pv-carry-midnight-debit-v1/results/study.json) ·
[Verification](pv-carry-midnight-debit-verification.json)

The Wh values describe a hypothetical one-time debit per midnight
under exact, retrospectively supplied PV summaries. Continuous
self-discharge, auxiliary consumption measured in the field and new
day profiles remain unverified.
