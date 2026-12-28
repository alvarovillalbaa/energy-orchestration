# Recent PV history trades delivered energy for replenished days

On the same 56 complete July–August days, the rolling 14-day
calibration at **2,100 W** delivered the full target and replenished
opening stock on **51 days**, compared with **48** using a fixed June
archive. Rolling delivered **48.865 kWh less** across those dates.
The primary improvement criterion required more delivered energy
along with at least as many replenished full-service days. It was
not met. [Measured inverter archive](https://data.taltech.ee/records/6hayh-x0h25)

| Power per direction | Training dates | Mean committed share | Delivered (kWh) | Full service | Full service and replenished | Full service and exact closure |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 2,100 W | Fixed June | 52.95% | 604.439 | 52/56 | 48/56 | 34/56 |
| 2,100 W | Last 14 complete days | 49.79% | 555.574 | 55/56 | 51/56 | 44/56 |
| 4,620 W | Fixed June | 67.96% | 793.842 | 50/56 | 46/56 | 27/56 |
| 4,620 W | Last 14 complete days | 60.34% | 694.649 | 54/56 | 50/56 | 29/56 |

At 4,620 W the rolling arm delivers 99.193 kWh less and completes
four more full-service days with replenishment. Both policies
select a commitment satisfying at least 90% of their historical
dates at the opening stock available that day. The fixed archive
contains 25 complete June dates. Replenishment means ending at or
above the opening amount. The table separately reports exact closure
of the greedy replay.

## Cost of the inherited opening stock

At 2,100 W, fixing opening stock to the June arm's actual carried
value reduces the hindsight maximum by 22.04 percentage points on
average relative to freely choosing the opening. It constrains 50
days. On 49 of those days, the inherited opening exceeds the **upper**
end of the opening interval for the free-opening optimum. The
remaining day is below its lower end. A high opening becomes a
constraint when the schedule must restore that same amount by the
end of the day. For this check, the predecessor's greedy periodic
witness starts at capacity minus the largest suffix deficit, which
is the exact upper end of the allowed opening interval.
[Free-opening study](pv-cyclic-resolution-findings.md) · [Daily results](../../../../successors/pv-cyclic-commitment-v1/results/study.json)

The exact backward audit reproduced 224 policy-day brackets and
checked 1,935,360 bins of dispatch. Each policy starts its first
admitted day and each post-gap segment empty. The accounting reports
inventory at each gap boundary. The experiment covers one measured
inverter, uses a modeled battery and assumes the current ten-second
mean is available for feedback in that bin. Actual converter and
battery behavior and prospective transfer to another site remain
unverified. [Verification](pv-cyclic-commitment-verification.json)
