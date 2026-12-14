# Ten-second solar readings change exact battery minima

The **450 designs** found using quarter-average solar all remain
feasible at their original grid and converter limits after sizing
with the ordered 10-second TalTech readings. The inherited battery
and opening values fall short in **102** cases. The largest increase
in capacity is **7.813 Wh**, and the largest increase in opening
stock is **7.530 Wh**. These maxima occur on different date pairs.
[Quarter-average sizing](thermal-pv-battery-sizing-findings.md) ·
[TalTech solar archive](https://data.taltech.ee/records/6hayh-x0h25)

| Baseline grid cap policy | Cases | Inherited design fails with native increments at quarter boundaries | Inherited design fails at 10-second boundaries |
| --- | ---: | ---: | ---: |
| Matched by date pair | 225 | 65 | 70 |
| One fixed cap per heating scenario | 225 | 25 | 32 |
| Total | 450 | 90 | 102 |

Applying charge saturation and conversion losses before averaging
accounts for 90 failures even if stock is checked only at quarter
boundaries. Stock checks inside the quarter reveal 12 more. The
largest native discharge requirement is **2.493 kW**, within the
inherited 3 kW rating. It exceeds the quarter-average discharge
peak in 432 cases, with a maximum increase of about 0.120 kW.

At the fixed scenario caps, the common cold and mild designs keep
their exact inherited minima. The warm design increases by about
**0.098 Wh** from 2.795763 to 2.795862 kWh, with 1 kWh at opening.
Across two-day windows, the total available stock increment before
capacity clipping can fall by as much as 2.513 kWh. That sum is
distinct from the energy deficit at a binding stock constraint.
[Exact case bounds](../../../../successors/thermal-pv-native-sizing-v1/results/study.json)

The independent audit reconstructs all 8,729 accepted quarter records
from the signed EN-01 projection and checks 7,776,000 increments across
all cap and scenario comparisons. The ordered calculation replays
byte for byte in a Gitless stage using the same three owners’ inputs.
[Method](../../../../successors/thermal-pv-native-sizing-v1/README.md) ·
[Verification](thermal-pv-native-sizing-verification.json)

Demand and wind remain authored, constant within the quarter and
separate from the solar clock. The last unsupported quarter retains
zero guaranteed generation. These bounds quantify the effect of
aggregation in the model. Sub-ten-second power and field reliability
remain unverified.
