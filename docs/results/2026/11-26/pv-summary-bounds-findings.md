# What five-minute photovoltaic summaries can guarantee

Across 56 complete days from one Tallinn site, retaining the minimum
and maximum alongside each five-minute mean raises the average
guaranteed cyclic delivery fraction from **50.66% to 80.90%** with
a 2,100 W converter in each direction. The archived ten-second trace
achieves 80.97% on average. The extrema raise the guarantee on every
date at both tested power gates. [TalTech archive](https://data.taltech.ee/records/6hayh-x0h25)

| Power gate per direction | Mean only floor | Mean and extrema floor | Measured ten-second optimum | Attainable ceiling |
|---:|---:|---:|---:|---:|
| 2,100 W | 50.66% | 80.90% | 80.97% | 92.06% |
| 4,620 W | 86.31% | 96.87% | 97.24% | 97.68% |

At 2,100 W, the two extra summaries close 30.24 percentage points,
or 73.1% of the original floor-to-ceiling gap. The extrema-based
floor equals the measured optimum on 40 of 56 days. The next fraction
on those days breaches the discharge cap. The measured block minimum
already identifies the highest ten-second discharge request for a
constant block target. At 4,620 W, retaining extrema closes 10.56
points and leaves the floor 0.37 points below the measured optimum.
The remaining limits at that gate are daily replenishment or stock
capacity.

## What is guaranteed

For each date, the floor is the greatest tested target fraction
feasible for **every** ten-second profile compatible with the recorded
summary. With the mean alone, the modeled generation range is 0 to
4,620 W. With extrema, it becomes the recorded range of each block.
The ceiling uses constant generation equal to the block mean. Both
endpoints preserve every five-minute generation total. Each profile
can use its own feasible opening stock. The model retains 346.5 Wh
deliverable stock, 81% round-trip efficiency, curtailed surplus and
equal opening and closing stock.

This is a retrospective information bound. The extrema are available
after each block closes. The study leaves forecasts, a shared opening
stock, ramp limits and timing within ten seconds outside its scope.
It uses observed PV output from one site and a modeled battery.

[Protocol](../../../../successors/pv-summary-bounds-v1/protocol.json) ·
[Exact results](../../../../successors/pv-summary-bounds-v1/results/study.json) ·
[Verification](pv-summary-bounds-verification.json)
