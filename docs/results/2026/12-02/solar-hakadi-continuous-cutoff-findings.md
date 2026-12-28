# Continuous cutoff sizing for the TalTech discharge witness

The previous count certificate used a 5 mV cutoff grid. Allowing all
nominal cutoffs between 2.050 and 3.725 V retains the minimum of
105 strings at 1C and 55 at 2C. The sizing rule requires 1,015 W
AC discharge and 54.743999933 Wh from the witnessed export schedules,
with 90% discharge conversion. The same worst-case cell threshold
offsets and initial charge advance apply.
[Solar dispatch](../../../../../solar-capture/docs/results/2026/12-02/pv-slew-hakadi-threshold-findings.md) ·
[Earlier grid screen](solar-hakadi-string-count-findings.md)

| Rate | Minimum strings | Stock-maximizing cutoff at rated power (V) | Guaranteed AC stock (Wh) | Margin over the witness (Wh) |
|---|---:|---:|---:|---:|
| 1C | 105 | 3.699560637 | 61.033017 | 6.289017 |
| 2C | 55 | 3.505978254 | 56.317590 | 1.573590 |

The table gives rounded values. At 2C, the grid's 3.510 V cutoff
left about 0.179 mWh of margin. Evaluating at the exact power
threshold yields the 1.573590 Wh margin shown above. One fewer
string still fails. At 1C, 104 strings can supply at most
1,012.29336 W under the registered floor rule. At 2C, 54 strings
can support at most 37.133 Wh, an outward-rounded upper bound
below the necessary solar capacity of 50.379937 Wh.

The extra stock at the lowest admissible cutoff comes with equality
on the power constraint. To tolerate uniform derating of both
resources, the cutoff must rise. The 1C and 2C cases have joint
derating suprema of about 0.318459252% and 0.109669010%. At
3.7113 V and 3.5098 V, respectively, first-contact work jumps
below the dispatch requirement. Every derating fraction strictly
below the exact supremum has a feasible cutoff in this screen.
[One-sided work proof](../../../../../storage-density/docs/results/2026/12-02/hakadi-continuous-cutoff-findings.md)

Replay regenerated the TalTech request from the original solar and
count certificates. Then it rechecked both count exclusions, the two
work witnesses and the strict one-sided comparisons in a 14-file
Gitless artifact stage. The stage used consumer code and pinned
inputs and rejected an incorrect receipt hash. This is a sizing
calculation from archived discharges. Converter voltage
compatibility, charge acceptance, pack interaction and field export
remain open.
[Request](../../../../successors/solar-hakadi-continuous-cutoff-v1/request.json) ·
[Joined certificate](solar-hakadi-continuous-cutoff-verification.json)

```sh
python3.12 -B tools/verify_solar_hakadi_continuous.py \
  docs/results/2026/12-02/solar-hakadi-continuous-cutoff-verification.json \
  --export-python python3.11
```
