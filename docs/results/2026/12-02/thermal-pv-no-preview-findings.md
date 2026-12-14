# Thermal service with no forecast of solar generation

The smallest import limit fitted to the observed solar trace
cannot guarantee service at zero solar on any of the **675
two-day paths**. Guaranteeing the same fixed site demand and
battery terminal stock needs **2.0–359.1 W** more, with a
paired median of **151.5 W**. The previously tested midpoint
and local-surplus cap values already cover all 675 paths.
[TalTech measured solar](https://data.taltech.ee/records/6hayh-x0h25) ·
[EN-01 solar exchange](../../../../../solar-capture/successors/pv-compact-dispatch-exchange-v1/README.md) ·
[EN-05 thermal recovery](../../../../../demand-flexibility/successors/thermal-recovery-deadline-v1/README.md)

| Authored heating scenario | Paths | Exact zero-solar cap, rounded (kW) | Binding stock interval (elapsed hours) | Median paired import premium (kWh AC) |
| --- | ---: | ---: | ---: | ---: |
| Cold | 225 | 3.842541 | 6.00–7.00 | 0.542 |
| Mild | 225 | 2.589715 | 5.75–7.00 | 0.716 |
| Warm | 225 | 1.945922 | 5.50–7.00 | 1.278 |

Within each scenario, the cap is identical on all source date
pairs and all three heating recovery paths. The required
stock interval ends at hour seven in each case, before the
recovery schedules diverge. At the inherited midpoint caps
the smallest remaining margin is about 71.7 W.
[Exact cap certificates and paired ledgers](../../../../successors/thermal-pv-no-preview-v1/results/study.json)

At the zero-solar cap, the tested policy with only current
solar readings imports an extra **0.309–2.336 kWh AC** per
48 hours compared with perfect preview at the same cap.
The paired median is **0.810 kWh**, and the premium is positive
on all 675 measured-solar replays. Both finish at 1 kWh.
The current-only rule charges more from the grid on every path
and absorbs less local surplus on 322. The 19% round-trip
loss on paid charging and the 81% value of lost local charging
explain the exact import difference.
[Earlier perfect-preview comparison](thermal-pv-total-import-findings.md)

Zero solar minimizes the maximum feasible stock increment
at every step for the fixed non-solar loads. The attaining
zero-solar cap and suffix reserve therefore guarantee
feasibility for every nonnegative solar continuation under
the model. The import premium measures the particular rule
that discharges down to that reserve. It assumes the current
ten-second mean is available at decision time and retains
the inherited end-bin fill. Load and wind forecast errors,
field telemetry and battery behavior remain open.
[Method](../../../../successors/thermal-pv-no-preview-v1/README.md) ·
[Verification](thermal-pv-no-preview-verification.json)

The audit rebuilt the literal solar projection and checked
all 675 cap certificates, 11,664,000 current-only decisions
and 675 same-cap optima. The Gitless source export preserved
the three repository owners, replayed the capture byte for
byte on Python 3.11 and passed the independent Python 3.12
audit.

## Replay from the owner repository

```sh
study=successors/thermal-pv-no-preview-v1
freeze=7b08f775a6f1a0e144de7a570c114976b6fc648d881e615a812efb2cfe3513d9
capture=df8a1c049edf1569fa5eebbcb2bcbde86989b9382a26bf96c081bbfe80f53ad8
python3.11 -B "$study/run_no_preview.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/run_no_preview.py" audit --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B tools/verify_no_preview_export.py --freeze-sha256 "$freeze" --study-sha256 "$capture" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
