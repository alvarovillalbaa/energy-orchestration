# Extra grid import at fixed battery size with native solar readings

Every one of the **102** individual battery designs that fell short
under the ordered ten-second replay becomes feasible with **at most
3.5725 W** of additional grid import. This keeps the original
capacity, opening stock and 3 kW converter, and restores the opening
stock at the end of each 48-hour window. In **57 of 102** cases, the
required increase is at most 0.1 W.
[Native battery sizing](thermal-pv-native-sizing-findings.md) ·
[TalTech solar measurements](https://data.taltech.ee/records/6hayh-x0h25)

| Heating scenario | Matched cap, affected windows | Maximum increase (W) | Fixed scenario cap, affected windows | Maximum increase (W) | Common battery and fixed cap, affected windows | Maximum increase (W) |
|---|---:|---:|---:|---:|---:|---:|
| Cold | 18 of 75 | 0.376637 | 4 of 75 | 0.098326 | 0 of 75 | 0 |
| Mild | 18 of 75 | 0.402592 | 11 of 75 | 0.488235 | 0 of 75 | 0 |
| Warm | 34 of 75 | 3.572458 | 17 of 75 | 1.452752 | 1 of 75 | 0.016446 |

The largest increase is in the warm matched-cap treatment with
solar from August 4–5. Its original cap was about **1,611.429 W**
and the minimum is **1,615.001 W**. The binding interval starts
at 05:15 on model day one with a full battery and ends at 07:08:40
with zero stock. Of the 102 individual cases, 23 are bound by an
opening-to-interim interval and 79 by a full-to-interim interval.

With one common battery and cap per heating scenario, only the
warm scenario needs a change. Its August 28–29 solar window raises
the minimum common cap from approximately **1,719.7623 W** to
**1,719.7787 W**, with the quarter-average battery held fixed.
All 103 positive increases have an interim stock certificate.
The converter and terminal stock constraints pass at the reported
caps. [Exact caps and certificates](../../../../successors/thermal-pv-native-import-v1/results/study.json)

The independent audit verified 675 minimum caps and 11,664,000
ten-second increments, including the exact interval proof for every
positive increase. A Gitless stage reproduced the result byte for
byte using pinned artifacts from EN-01, EN-03 and EN-05.
[Method](../../../../successors/thermal-pv-native-import-v1/README.md) ·
[Independent audit](../../../../successors/thermal-pv-native-import-v1/results/audit.json) ·
[Verification](thermal-pv-native-import-verification.json)

The watt-level differences are numerical bounds for authored demand
and wind paired by relative position with measured solar. The nominal
converter parameters and aligned scenario clocks are model inputs.
Meter accuracy, sub-ten-second demand and actual feeder headroom
require separate evidence.
