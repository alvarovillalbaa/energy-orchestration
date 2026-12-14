# Wind availability needed when solar is absent

The inherited midpoint import cap guarantees electricity service and
terminal battery stock on **494 of 675 thermal paths** at half the
authored wind in every quarter and zero solar. It covers 72 paths
when wind also falls to zero. A floor of **85.087%** of authored wind
is sufficient for all 675 at the midpoint cap. The exact largest
required fraction is just below that rounded value.
[Method](../../../../successors/thermal-pv-wind-floor-v1/README.md)

| Inherited grid cap | Zero wind | Half wind | Nominal wind | Wind floor sufficient for all paths, rounded up |
|---|---:|---:|---:|---:|
| Assisted minimum | 0 | 0 | 0 | Outside the tested range |
| Midpoint | 72 | 494 | 675 | 85.087% |
| Local-surplus minimum | 619 | 675 | 675 | 23.061% |

All columns assume zero solar. The cap called local-surplus minimum
was sized under an earlier surplus-only charging rule. This stress
test inherits the cap value and allows grid charging, as in the
no-preview comparison. The half-wind midpoint counts are 208 cold,
187 mild and 99 warm, each out of 225. The 56 zero-wind shortfalls
at the local-surplus cap all occur in the warm scenario.
[Exact path floors and margins](../../../../successors/thermal-pv-wind-floor-v1/results/study.json)

| Authored heating scenario | Required cap at zero wind (kW) | Half wind (kW) | Nominal wind (kW) | Added cap from nominal to zero (W) |
|---|---:|---:|---:|---:|
| Cold | 4.233836 | 4.023091 | 3.842541 | 391.3 |
| Mild | 3.066632 | 2.801607 | 2.589715 | 476.9 |
| Warm | 2.562990 | 2.237855 | 1.945922 | 617.1 |

Cap values are rounded to the displayed precision. Within a heating
scenario, the required cap is identical across the three recovery
schedules at each tested wind level. The stock constraints that
attain these minima end by hour 14.75, before the recovery paths
split at hour 20. At the midpoint cap and half wind, the paired median
load margin is +62.7 W, with a worst shortfall of 220.2 W. With no
wind the paired median shortfall is 202.4 W and the largest is 545.4 W.
[Prior solar-only guarantee](thermal-pv-no-preview-findings.md)

An independent audit reconstructed the site and thermal inputs,
checked 27 exact checkpoint cap certificates and reconciled all
2,025 path-cap combinations. For the 1,350 attainable wind floors
it verified the backward battery reserve. The other 675 have
strict full-wind exclusions. A Gitless export preserved the three
source repository owners and replayed the capture byte for byte.
[Verification](thermal-pv-wind-floor-verification.json)

The retained wind fraction is a lower bound applied to each slot
of an authored wind trace. The result is conditional on fixed loads,
the original opening and terminal stock, and the specified battery
and converter limits. Weather likelihood, load uncertainty,
metering and field dispatch remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_wind_floor_export.py \
  --freeze-sha256 bcf388225c9842f6cc57facadbb0405576783ba340b6db20a19d59fbc31ddb3e \
  --study-sha256 7158a3ade8fef7982ec8838617ee14cf50defbc1186e068c4188c1292b8b4aa9 \
  --replay-python python3.11 --audit-python python3.12
```
