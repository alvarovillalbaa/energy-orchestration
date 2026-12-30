# energy-orchestration

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

## Field studies

- [EN-03 · Supply diversity and storage under matched demand](studies/EN-03/README.md)

Last updated: 2026-12-04

EN-03 v0.1.0: a local, synthetic microgrid dispatch benchmark. It compares a
transparent rule, exact finite-state rolling optimization, rectangular-robust
MPC and a perfect-future research bound. No credentials, service, database or
third-party numerical solver is needed. Python 3.11+ is sufficient.

With the same fixed pair and full reserve, every split between shared
and independent timing error gives a 15.7471–15.7472 ms marginal radius
bracket. Delaying both windows by the upper radius violates the
third-quarter current condition.
[Findings](docs/results/2026/12-04/solar-hakadi-shared-clock-findings.md) ·
[Verification](docs/results/2026/12-04/solar-hakadi-shared-clock-verification.json)

The fixed TalTech comparison supports ±15.7471 ms of independent start
error per trace and excludes ±15.7472 ms across 149–150 mAh, 4.06035–4.0760 V
per cell and the full terminal reserve range.
[Findings](docs/results/2026/12-03/solar-hakadi-jitter-transition-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-jitter-transition-verification.json)

At 4.0760 V per cell, the fixed TalTech comparison requires 148.753 mAh
of opening-charge allowance for ±15.7 ms of start error and 152.381 mAh
for ±15.8 ms on the 0.001 mAh grid. Both hold across the full reserve range.
[Findings](docs/results/2026/12-03/solar-hakadi-jitter-allowance-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-jitter-allowance-verification.json)

The fixed 83-string TalTech comparison admits ±1.1 ms of independent
start error per trace at 4.0600 V per cell across 148–150 mAh and the full
power range. At 4.0760 V, ±15.7 ms is attainable with the full reserve
from 148.752743 mAh of opening allowance, rounded up.
[Findings](docs/results/2026/12-03/solar-hakadi-offset-jitter-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-offset-jitter-verification.json)

With 83 strings, 4.0600 V per cell is the first sufficient cap
on the 0.1 mV grid throughout 148–150 mAh of opening-charge
allowance and from the base terminal power through the full
1 W reserve. The 4.0599 V cap is excluded throughout that range.
[Findings](docs/results/2026/12-03/solar-hakadi-offset-voltage-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-offset-voltage-verification.json)

At 150 mAh of opening-charge allowance and 83 strings,
4.0400 V per cell misses the TalTech dispatch before reserve.
At 4.0760 V it meets the dispatch and its 1 W reserve,
with another 8.705–8.709 W of terminal margin.
[Findings](docs/results/2026/12-03/solar-hakadi-offset-power-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-offset-power-verification.json)

For the fixed TalTech recharge-power target at 83 strings,
the smallest opening-charge difference is about 151.62 mAh
at 4.0400 V per cell and 147.63 mAh at 4.0760 V.
[Opening-charge offset](docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.md)

The aligned-count exclusion also holds with the inherited
current bias and transition-current sensitivities.
[Uncertain charge alignment](docs/results/2026/12-03/solar-hakadi-charge-2c-widened-alignment-sizing.md)

The fixed-start post-2C archive model excludes all string
counts at per-cell caps up to 4.0760 V when the recorded discharges
define a common nominal charge origin.
[Aligned-count exclusion](docs/results/2026/12-03/solar-hakadi-charge-2c-aligned-count-sizing.md)

The 83-string recharge screen also excludes common charge
origins at the two preceding discharge or charge starts.
[Earlier cycle origins](docs/results/2026/12-03/solar-hakadi-charge-2c-cycle-origin-sizing.md)

The 83-string charge-power screen excludes treating the
two recorded post-2C recharge starts as a common charge origin.
[Charge coverage along the archive](docs/results/2026/12-03/solar-hakadi-charge-2c-progress-sizing.md)

The 83-string post-2C sizing certificate retains ±25.8 ms
of start error with ±20 ms of voltage-to-current lag.
[Channel-lag sensitivity](docs/results/2026/12-03/solar-hakadi-charge-2c-channel-lag-sizing.md)

With both recharge histories fixed to 2C, the 83-string
screen tolerates ±25.8 ms of independent start error per
trace at caps from 4.03545 to 4.0760 V per cell.
[Post-2C timing and sizing](docs/results/2026/12-03/solar-hakadi-charge-2c-jitter-sizing.md)

With both recharge histories fixed to 2C, the joint resource
screen needs 83 strings at caps from 4.03655 to 4.0760 V per cell.
[Post-2C dispatch sizing](docs/results/2026/12-03/solar-hakadi-charge-2c-count-sizing.md)

All three selected recharge cases fail the quarter-current
and power test when both preceding discharge labels are fixed
to 2C, even at zero start error.
[History-conditioned recharge screen](docs/results/2026/12-03/solar-hakadi-charge-history-sizing.md)

With the same 1 W terminal reserve and 4.0400 V per cell,
82 Hakadi strings tolerate ±28.2 ms of independent start error
per trace. The 81-string case tolerates ±10.5 ms.
[Start-time uncertainty screen](docs/results/2026/12-03/solar-hakadi-start-jitter-sizing.md)

The selected Hakadi cases first meet the 100 µA constraint
in every moving window at 9.7 s, 9.5 s and 8.9 s on the
100 ms grid, under the same 1 W reserve.
[Moving-average duration bands](docs/results/2026/12-03/solar-hakadi-rolling-span-sizing.md)

Applying the 100 µA tolerance to every moving 2.5-second
mean excludes the three selected Hakadi cases admitted
by the four fixed-quarter means under the same reserve.
[Moving-average current comparison](docs/results/2026/12-03/solar-hakadi-rolling-gap-sizing.md)

Applying the 100 µA tolerance to instantaneous current
excludes all three selected Hakadi cases admitted by the
quarter-current screen at the same fixed reserve.
[Instantaneous current comparison](docs/results/2026/12-03/solar-hakadi-instantaneous-gap-sizing.md)

At 4.0400 V per cell, adding an 82nd string more than
doubles the independent current-bias radius supported by
the archive screen with the 1 W reserve.
[Sizing by bias limit](docs/results/2026/12-03/solar-hakadi-bias-limit-sizing.md)

With the same 1 W reserve and ±50 µV per-cell voltage bias,
the archive requires 81 strings at 4.0400 V with shared
±25 µA current bias and 82 with independent current biases.
[Sizing under bounded biases](docs/results/2026/12-03/solar-hakadi-bias-reserve-sizing.md)

With 1 W of modeled pack-terminal power margin, 80, 81
and 82 strings require 4.0753, 4.0374 and 3.9964 V per
cell, respectively, in the fixed TalTech archive screen.
[Power headroom and reserve bands](docs/results/2026/12-03/solar-hakadi-power-headroom-sizing.md)

With 100 µA allowed per quarter, the first per-cell caps
for 80, 81 and 82 strings are 4.0706, 4.0374 and 3.9812 V,
respectively, in the fixed TalTech archive screen.
[Count bands by voltage](docs/results/2026/12-03/solar-hakadi-voltage-tolerance-sizing.md)

Allowing 100 µA per quarter gives exact archive minima of
82, 81, 81 and 80 two-cell strings at 2C for the fixed
TalTech dispatch. A threshold above 421.726 µA is needed
to reach 80 strings at 4.0704 V.
[Tolerance sizing](docs/results/2026/12-03/solar-hakadi-quarter-tolerance-sizing.md)

The exact four-quarter screen excludes up to 120 two-cell
strings at each of the four TalTech charge voltage caps. At
least 121 strings are necessary at 2C in the archive screen.
[Frontier sizing](docs/results/2026/12-03/solar-hakadi-quarter-frontier-sizing.md)

The earlier exact screen established lower bounds of 85, 84,
84 and 83 strings across the four charge voltage caps.
[Exact-match sizing](docs/results/2026/12-03/solar-hakadi-quarter-exact-sizing.md)

The earlier quarter-window bounds excluded the half-window
minima and established necessary counts of 83, 82, 82 and 81
strings at the four TalTech charge caps.
[Quarter-window sizing](docs/results/2026/12-03/solar-hakadi-quarter-window-sizing.md)

For the fixed 54.302 Wh TalTech dispatch witness, the joint resource
screen with five-second half-window agreement requires 80–82
two-cell strings at 2C depending on the charge voltage cap.
At 1C it requires 105 strings in 13 cutoff settings, or
106 on the 5 mV and 10 mV grids with ±5 mV of extra common error.
[Findings](docs/results/2026/12-03/solar-hakadi-bidirectional-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-bidirectional-verification.json)

At 2C, a 10 mV cutoff grid with ±5 mV of extra common error
requires 56 Hakadi strings for discharge at the registered TalTech bounds.
The 54.744 Wh dispatch witness left a stock gap of 0.159116 Wh
for 55 strings at ±0.5 mV on either coarse grid.
[Study](successors/solar-hakadi-grid-stock-v1/README.md) ·
[Findings](docs/results/2026/12-03/solar-hakadi-grid-stock-findings.md) ·
[Verification](docs/results/2026/12-03/solar-hakadi-grid-stock-verification.json)

The later 54.302 Wh solar witness closes six previously open
settings. Both coarse grids now support 55 strings at 2C with
±0.5 mV extra common cutoff error. The same count works on all
three grids at ±1 mV.
[Dispatch evidence](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/results/2026/12-03/pv-slew-grid-stock-findings.md)

Those cutoff counts cover discharge. Under the observed charge envelopes,
neither 55 nor 56 strings can restore the reserve on the fixed export
paths. Charge power alone requires at least 79 strings for those paths.
[Recharge comparison](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/results/2026/12-03/pv-hakadi-charge-join-findings.md)

The earlier retune admitted 79 strings at 54.302 Wh under a loose
charge envelope. The later exact archive refinement excludes 79
even with independent window currents.
[Earlier retuned count](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/results/2026/12-03/pv-hakadi-retuned-count-findings.md) ·
[Refined archive bound](https://github.com/alvarovillalbaa/storage-density/blob/932ccd72635caec05f2bead04072f6fd01666c75/docs/results/2026/12-03/hakadi-charge-voltage-ceiling-findings.md)

That dispatch assumes zero continuous standby. The fixed exports
have zero standby margin in each of the six newly closed cutoff
settings. Retuning with the same per-run export tolerance still
limits standby to about 34.1053 µW by a necessary energy bound.
[Standby findings](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/results/2026/12-03/pv-slew-standby-grid-findings.md)

If the modeled auxiliary draws power only during discharge, the six
cutoff settings can retain the original exports at up to about 61.145455 µW.
The result uses the verified work lower bound of each fixed setting.
[Discharge-only evidence](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/results/2026/12-03/pv-slew-discharge-aux-findings.md)

A fixed cutoff across 0–2 equivalent seconds retains 105 strings
at 1C and 55 at 2C at the witnessed TalTech stock. With ±0.5 mV
extra common offset at 2C, the 1 mV grid retains 55 strings and
the 5 and 10 mV grids require 56.
[Findings](docs/results/2026/12-02/solar-hakadi-fixed-cutoff-findings.md) ·
[Verification](docs/results/2026/12-02/solar-hakadi-fixed-cutoff-verification.json)

Across nine distinct zero-solar thermal paths, the minimum common
grid import cap rises from 3.843 kW with nominal wind to 4.234 kW
with 105 minutes of complete wind loss. The latter cap also
supports full loss for 48 hours. At 45 minutes, dispersed losses
require 11.126 W more than a single outage block.
[Study](successors/thermal-wind-import-v1/README.md) ·
[Findings](docs/results/2026/12-02/thermal-wind-import-findings.md) ·
[Verification](docs/results/2026/12-02/thermal-wind-import-verification.json)

With the traced power floor, 105 strings at 1C and 55 at
2C remain the minima across 0–2 equivalent seconds of cutoff
persistence. The best tested 2C joint derating is about 0.118791%
at 1 s, up from 0.109669% at zero persistence.
[Findings](docs/results/2026/12-02/solar-hakadi-persistence-findings.md) ·
[Verification](docs/results/2026/12-02/solar-hakadi-persistence-verification.json)

The continuous cutoff screen retains 105 strings at 1C and 55 at
2C for the 1,015 W TalTech dispatch. At 2C, the exact rated-power
cutoff gives 1.573590 Wh of stock margin. The joint work and power
derating has an unattained supremum of about 0.109669010%.
[Findings](docs/results/2026/12-02/solar-hakadi-continuous-cutoff-findings.md) ·
[Certificate](docs/results/2026/12-02/solar-hakadi-continuous-cutoff-verification.json)

With the same 1,015 W AC discharge rating, the verified 54.744 Wh
TalTech witness reduces the model minimum from 108 to 105 whole
Hakadi pairs at 1C and from 58 to 55 at 2C. The next smaller 1C
count misses the power floor. At 2C it misses the necessary stock.
[Findings](docs/results/2026/12-02/solar-hakadi-string-count-findings.md) ·
[Count certificate](docs/results/2026/12-02/solar-hakadi-string-count-closure-verification.json)

With first-cell cutoff in the reconstructed Hakadi series pairs,
3.445–3.610 V separates power sizing at 1C from energy sizing at 2C
for the lossy TalTech stock requirement. The screen includes
independent ±25 mV cutoff offsets and up to 50 mAh initial charge advance.
[Study](successors/solar-hakadi-series-v1/README.md) ·
[Findings](docs/results/2026/12-02/solar-hakadi-series-findings.md) ·
[Verification](docs/results/2026/12-02/solar-hakadi-series-verification.json)

With the verified lossy TalTech buffer, both Hakadi 1C traces
are sized by discharge power from 3.465 to 3.670 V while both
2C traces need a larger energy scale. At the minimum charger,
the requirement is 125.603 Wh and 1,127.778 W at the cell terminal.
[Study](successors/solar-sodium-lossy-stock-v1/README.md) ·
[Findings](docs/results/2026/12-02/solar-sodium-lossy-stock-findings.md) ·
[Verification](docs/results/2026/12-02/solar-sodium-lossy-stock-verification.json)

For the ideal TalTech buffer, both Hakadi 1C traces have enough
work per watt when scaled to the converter rating between 3.480
and 3.665 V. Both 2C traces need more stock in that interval.
The comparison reads pinned data from EN-01 and EN-02.
[Study](successors/solar-sodium-duration-v1/README.md) ·
[Findings](docs/results/2026/12-02/solar-sodium-duration-findings.md) ·
[Verification](docs/results/2026/12-02/solar-sodium-duration-verification.json)

With zero solar, the local-surplus cap covers at least 90 minutes
without wind on all 675 thermal paths, regardless of which six
quarters lose wind. At the midpoint cap, allowing arbitrary outage
placement reduces the guarantee by 15 minutes on 14 cold paths.
[Study](successors/thermal-wind-outage-v1/README.md) ·
[Findings](docs/results/2026/12-02/thermal-wind-outage-findings.md) ·
[Verification](docs/results/2026/12-02/thermal-wind-outage-verification.json)

With zero solar and at least half the authored wind in every
quarter, the midpoint import cap guarantees service on 494
of 675 thermal paths. At 85.087% of authored wind it covers
all 675. The higher local-surplus cap covers 619 paths at
zero wind and all 675 at 23.061%.
[Study](successors/thermal-pv-wind-floor-v1/README.md) ·
[Findings](docs/results/2026/12-02/thermal-pv-wind-floor-findings.md) ·
[Verification](docs/results/2026/12-02/thermal-pv-wind-floor-verification.json)

Covering zero future solar needs a paired median of 151.5 W
more import capacity than the observed-solar minimum. The
inherited midpoint covers all 675 paths. At the exact
guaranteed cap, the current-only dispatch imports a paired
median of 0.810 kWh more than perfect preview.
[Study](successors/thermal-pv-no-preview-v1/README.md) ·
[Findings](docs/results/2026/12-02/thermal-pv-no-preview-findings.md) ·
[Verification](docs/results/2026/12-02/thermal-pv-no-preview-verification.json)

Allowing the battery to displace direct grid service makes the
midpoint cap reduce minimum import on all 675 thermal PV paths.
The paired median reduction is 0.115 kWh. At the same midpoint
cap, the median reduction from grid-first dispatch is 3.034 kWh.
[Study](successors/thermal-pv-total-import-v1/README.md) ·
[Findings](docs/results/2026/12-02/thermal-pv-total-import-findings.md) ·
[Verification](docs/results/2026/12-02/thermal-pv-total-import-verification.json)

Halfway between each path's two grid caps, median AC grid charging
falls from 1.111 to 0.528 kWh per two-day window. Direct grid supply
still raises total import in 253 of 675 paths.
[Study](successors/thermal-pv-grid-charge-energy-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-grid-charge-energy-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-grid-charge-energy-verification.json)

Charging only from local PV and wind surplus raises minimum
grid import by 0.753–1.899 kW across all 675 thermal paths.
At the inherited baseline caps, 416 of 1,350 comparisons have
a terminal energy shortfall that additional battery capacity
cannot resolve.
[Study](successors/thermal-pv-surplus-charging-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-surplus-charging-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-surplus-charging-verification.json)

Both 24-hour thermal recovery schedules preserve the site's
minimum import in all 225 matched cases. The binding energy
intervals end on the first morning. At the cap matched to each
date pair, battery capacity falls in nine cases by up to 0.847 kWh.
[Study](successors/thermal-pv-recovery-transfer-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-recovery-transfer-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-recovery-transfer-verification.json)

All 102 individual designs that fall short with native solar
retain their original battery and converter with up to 3.5725 W
of extra import. For common scenario batteries, only the warm
case needs an increase, about 0.0164 W.
[Study](successors/thermal-pv-native-import-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-native-import-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-native-import-verification.json)

With ordered 10-second TalTech readings, 102 of 450 inherited
quarter-average designs fall short. All cases retain their grid
and converter limits after resizing. The maximum nameplate
increase is 7.813 Wh.
[Study](successors/thermal-pv-native-sizing-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-native-sizing-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-native-sizing-verification.json)

All 172 evaluable treatments needing extra opening stock can obtain
it from 1 kWh at 23:45 on the preceding date. At the matched cap,
serving that whole preceding day fails in 97 of 204 cases even with
unlimited capacity. The fixed scenario caps serve all 204.
[Study](successors/thermal-pv-preparation-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-preparation-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-preparation-verification.json)

At the matched baseline grid cap, all 225 thermal treatments need
more than 2 kWh of capacity to finish with their opening stock.
Of those, 193 also need more than 1 kWh at opening. Using one cap
per scenario, the cold case needs 2.936 kWh and 1.016 kWh at opening.
[Study](successors/thermal-pv-battery-sizing-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-battery-sizing-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-battery-sizing-verification.json)

Combining the EN-05 thermal offers with EN-01's TalTech quarter
means raises the exact modeled import cap in all 225 paired cases.
With 2 kWh storage the increase is 0.089–0.612 kW. First-morning
energy availability sets every minimum.
[Study](successors/thermal-pv-grid-cap-v1/README.md) ·
[Findings](docs/results/2026/11-28/thermal-pv-grid-cap-findings.md) ·
[Verification](docs/results/2026/11-28/thermal-pv-grid-cap-verification.json)

Across the 83 complete TalTech days, 256 W bands raise the common
guaranteed target from 48.49% to 52.54% even with zero carried stock.
The next target exceeds the 346.5 Wh store within one day, at both
converter ratings. The same limits hold under arbitrary repetition.
[Study](successors/pv-compact-carryover-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-compact-carryover-findings.md) ·
[Verification](docs/results/2026/11-27/pv-compact-carryover-verification.json)

At 2,100 W, adding EN-01 counts and sums in 256 W bands to the
quarter-hour extrema raises mean guaranteed cyclic delivery from
74.12% to 78.07%, improving 77 of 83 complete service windows.
[Study](successors/pv-compact-cyclic-service-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-compact-cyclic-service-findings.md) ·
[Verification](docs/results/2026/11-27/pv-compact-cyclic-service-verification.json)

At 90% conversion and 55% midnight retention, calendar radii
through eight days give an indefinite guarantee. Radii nine
through 37 first allow a failure on operating day ten, and
radius 38 allows one on day two. At 87% conversion and full
retention, repeating the August 19 profile first fails on day 83.
[Study](successors/pv-calendar-horizon-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-calendar-horizon-findings.md) ·
[Verification](docs/results/2026/11-27/pv-calendar-horizon-verification.json)

At 90% conversion, indefinite transitions within eight calendar
days need 52.3627% retention. Arbitrary order needs 65.7944%.
At 88% conversion a 38-day radius already admits a failing
three-profile path even at full midnight retention.
[Study](successors/pv-calendar-handoff-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-27/pv-calendar-handoff-findings.md) ·
[Verification](docs/results/2026/11-27/pv-calendar-handoff-verification.json)

At 2.1 kW with means and extrema, 90% conversion and 1 W of
standby, the admitted runs need 34.8740% stock retention at
midnight. Arbitrary repetition needs 65.7944%. The
inverse thresholds now cover the complete unit interval.
[Study](successors/pv-midnight-retention-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-midnight-retention-findings.md) ·
[Verification](docs/results/2026/11-27/pv-midnight-retention-verification.json)

At 2.1 kW with means and extrema, fixed 346.5 Wh stock and 1 W
standby require 86.3924% conversion efficiency in observed order
and 88.3150% over arbitrary repetitions. The continuous frontier
shows the remaining standby limit even with lossless conversion.
[Study](successors/pv-efficiency-standby-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-efficiency-standby-findings.md) ·
[Verification](docs/results/2026/11-27/pv-efficiency-standby-verification.json)

At 2.1 kW with five-minute means and extrema, 359.428 Wh of
deliverable capacity preserves the original observed chronology
under a continuous 1 W standby draw. Indefinite arbitrary order
still requires a reduction of at least 87 basis points.
[Study](successors/pv-standby-capacity-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-standby-capacity-findings.md) ·
[Verification](docs/results/2026/11-27/pv-standby-capacity-verification.json)

At 2.1 kW with means and extrema, a 1 W standby draw requires a
24-basis-point delivery reduction across the observed chronology.
Billing the same 24 Wh at the end of every day requires 50 points.
[Study](successors/pv-distributed-standby-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-distributed-standby-findings.md) ·
[Verification](docs/results/2026/11-26/pv-distributed-standby-verification.json)

The original commitments at 2.1 kW with five-minute means and extrema
tolerate about 0.163 Wh of fixed debit per observed midnight. A 1 Wh
debit requires a 2-basis-point reduction in chronology. At 5 Wh the
minimum reduction is 11 basis points.
[Study](successors/pv-carry-midnight-debit-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-carry-midnight-debit-findings.md) ·
[Verification](docs/results/2026/11-26/pv-carry-midnight-debit-verification.json)

With daily means and extrema, carrying stock at 2,100 W serves the
inherited commitments across all 52 observed midnight links. The
arbitrary-order guarantee reduces them by 16 basis points. At
4,620 W the chronological and any-order reductions are 21 and 39.
[Study](successors/pv-causal-carry-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-causal-carry-findings.md) ·
[Verification](docs/results/2026/11-26/pv-causal-carry-verification.json)

At the inherited daily PV targets, the worst symmetric closing
tolerance falls from 126.697 to 0.289 Wh at 2,100 W and from
122.241 to 0.559 Wh at 4,620 W when extrema are available. With one
common opening across dates and extrema, the tolerances are 28.765 and
65.770 Wh.
[Study](successors/pv-causal-tolerance-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-causal-tolerance-findings.md) ·
[Verification](docs/results/2026/11-26/pv-causal-tolerance-verification.json)

With exact daily restoration, five-minute means alone yield a zero
causal maximum on all 56 days at both converter limits. Retaining
extrema raises the mean daily maximum to 80.685% at 2,100 W and
95.655% at 4,620 W. The controller receives exact summaries up front.
[Study](successors/pv-causal-maximum-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-causal-maximum-findings.md) ·
[Verification](docs/results/2026/11-26/pv-causal-maximum-verification.json)

At the inherited delivery level and with the exact block summaries
provided up front, causal charging restores the opening stock on
53 of 56 days at 2,100 W and 40 at 4,620 W when extrema are available.
Means alone leave conflicting continuations on every date.
[Study](successors/pv-causal-restoration-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-26/pv-causal-restoration-findings.md) ·
[Verification](docs/results/2026/11-26/pv-causal-restoration-verification.json)

One opening stock per day preserves all 56 prior photovoltaic
guarantees at both power gates. At 2,100 W with block extrema,
opening at 7.5 Wh on every date limits the worst reduction to
0.16 percentage points. The cohort optimum is retrospective.
[Study](successors/pv-common-opening-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-common-opening-findings.md) ·
[Verification](docs/results/2026/11-26/pv-common-opening-verification.json)

At 2,100 W, retaining the extrema of the EN-01 five-minute PV windows
alongside the mean raises the average guaranteed cyclic delivery
fraction from 50.66% to 80.90% on 56 days. The ten-second trace's
optimum averages 80.97% under the same modeled plant.
[Study](successors/pv-summary-bounds-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-summary-bounds-findings.md) ·
[Verification](docs/results/2026/11-26/pv-summary-bounds-verification.json)

For a 2.1 kW export cap on CoSSMic household counters, clipping
nominal-hour net export gives an estimate below the attainable
range in 2,992 hours and above it in 126. This is conditional on
6 kW export, 12 kW import and exclusive directions. Of 15,048
nominal hours, 52 are incompatible with that envelope.
[Study](successors/metered-export-bounds-v1/README.md) ·
[Findings](docs/results/2026/11-26/metered-export-bounds-findings.md) ·
[Verification](docs/results/2026/11-26/metered-export-bounds-verification.json)

June-only selection leaves the 2,100 W commitment unchanged. At
4,620 W the selected partial restoration adds 363.334 kWh and cuts
full service with reserve from 54 to 51 days. The fixed half-restoration
arm with all 14 historical days adds 325.647 kWh and passes 55 days
in the retrospective comparison.
[Study](successors/pv-partial-restoration-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-partial-restoration-findings.md) ·
[Verification](docs/results/2026/11-25/pv-partial-restoration-verification.json)

On 56 measured PV days at 2,100 W, planning against a 50% closing
reserve adds 159.597 kWh relative to requiring restoration of opening
stock in historical tests. Both meet the closing reserve on all dates.
Complete service falls from 55 to 47 days.
[Study](successors/pv-terminal-reserve-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-terminal-reserve-findings.md) ·
[Verification](docs/results/2026/11-25/pv-terminal-reserve-verification.json)

With carried stock on 56 measured PV days, trailing calibration
at 2,100 W delivers and replenishes on 51 days versus 48 with June
calibration. It delivers 48.865 kWh less overall. Restricting the
June arm's hindsight comparison to its actual opening cuts that
maximum by 22.04 percentage points on average.
[Study](successors/pv-cyclic-commitment-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyclic-commitment-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyclic-commitment-verification.json)

On 56 complete days, energy-preserving five-minute PV averaging
raises the feasible fraction of a preceding-window delivery schedule
by 11.08 percentage points at 2,100 W per direction. At 4,620 W
the increase falls to 0.44 points. Both models close daily battery stock.
[Study](successors/pv-cyclic-resolution-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyclic-resolution-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyclic-resolution-verification.json)

Hour-by-hour joint planning raises the mean peak by 60.5 W over
the EN-05 clock schedule with battery tracking, and by 97.0 W with
battery requests computed from the forecast. The EV timing accounts
for 60.4 W of the tracking difference in a fixed-schedule hindsight
diagnostic.
[Study](successors/metered-causal-joint-v1/README.md) ·
[Findings](docs/results/2026/11-25/metered-causal-joint-findings.md) ·
[Verification](docs/results/2026/11-25/metered-causal-joint-verification.json)

Joint EV and PV-battery scheduling lowers the hourly import peak
on 19 of 73 charging days relative to the better fixed EV schedule
with optimal battery dispatch. It raises the count reaching a 20%
peak reduction from 27 to 34.
[Study](successors/metered-joint-ev-storage-v1/README.md) ·
[Findings](docs/results/2026/11-25/metered-joint-ev-storage-findings.md) ·
[Verification](docs/results/2026/11-25/metered-joint-ev-storage-verification.json)

A June-fitted history forecast with half-strength shaping delivers
161.270 Wh more than flat at 4.62 kW on the same July–August windows
and energy budgets. It improves 58 of 62 dates and recovers 3.90%
of the exact retrospective timing gain.
[Study](successors/pv-learned-window-shape-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-learned-window-shape-findings.md) ·
[Verification](docs/results/2026/11-25/pv-learned-window-shape-verification.json)

When every five-minute window requests the same energy, the flat
target selected in June delivers more in July and August than all
six variable shapes tested. The quarter-strength ramp delivers
0.465 kWh less at 2.1 kW and 0.325 kWh less at 4.62 kW.
Under the same limits, the maximum possible gain with prior
knowledge of each window's generation is 6.810 and 4.138 kWh.
[Study](successors/pv-causal-window-shape-v1.0.1/README.md) ·
[Timing bound](successors/pv-window-timing-oracle-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-causal-window-shape-findings.md) ·
[Verification](docs/results/2026/11-25/pv-causal-window-shape-verification.json)

Carrying inventory through 60 observed midnights at 81% round-trip
efficiency adds 2.374 Wh to the preceding-mean schedule and 0.780 Wh
to the equal-energy loss-balanced schedule. At 96% and 4,620 W
the gains are 2.842 and 96.169 Wh. The preceding mean still leads
through the entire 81–96% modeled range, under both inventory policies.
[Study](successors/pv-midnight-carry-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-midnight-carry-findings.md) ·
[Verification](docs/results/2026/11-25/pv-midnight-carry-verification.json)

The equal-energy PV comparison keeps the preceding-mean schedule
ahead in aggregate for every modeled round-trip efficiency from
81% to 96%. Across 57 complete days, its certified advantage is
at least 25.84 Wh at 4,620 W and 202.58 Wh at 2,100 W.
[Study](successors/pv-efficiency-frontier-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-efficiency-frontier-findings.md) ·
[Verification](docs/results/2026/11-25/pv-efficiency-frontier-verification.json)

With a 385 Wh store starting empty and 4,620 W per direction, the
loss-balanced PV schedule delivers 84.35 Wh less across 57 days after
matching scheduled energy exactly per day. It improves delivery on
24 days and reduces it on 33. The unscaled schedule reduces unmet
energy by 12.241 kWh while requesting 13.561 kWh less.
[Study](successors/pv-matched-service-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-matched-service-findings.md) ·
[Verification](docs/results/2026/11-25/pv-matched-service-verification.json)

With carried inventory and modeled conversion losses, a 385 Wh store
at 4,620 W covers 7 of 57 gap-free days on the preceding-mean PV
schedule. The loss-balanced schedule covers 15 days, cuts median
needed capacity from 673.61 to 492.26 Wh and schedules 1.22% less energy.
[Study](successors/pv-stock-carry-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-stock-carry-findings.md) ·
[Verification](docs/results/2026/11-25/pv-stock-carry-verification.json)

Direct history-conditioned PV reserves bring median active-window
stock from 364.36 to 295.51 Wh. Joint power and stock coverage falls
from 61 to 25 of 62 held-out days against the propagated EN-01 band.
[Study](successors/pv-direct-reserve-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-direct-reserve-findings.md) ·
[Verification](docs/results/2026/11-25/pv-direct-reserve-verification.json)

The EN-01 schedule tape supports an exact continuous DC balance with
charge and discharge losses. At 50 W per module and sample-linear
generation, allowing PV spillage raises fixed-coefficient feasibility
from 114 to 127 of 144 runs. Under the wider ramp case the counts
are 84 and 91.
[Study](successors/pv-firming-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-25/pv-firming-findings.md) ·
[Verification](docs/results/2026/11-25/pv-firming-verification.json)

Pairing the clock-based EV charging schedule from EN-05 with a 2 kWh
battery lowers the daily peak on 17 of 73 charging days and raises it on 8
relative to the battery alone. An exact conditional bound verifies the
minimum peak attainable under each fixed EV schedule.
[Study and proof](successors/metered-ev-battery-v1/README.md) ·
[Findings](docs/results/2026/11-25/metered-ev-battery-findings.md) ·
[Verification](docs/results/2026/11-25/metered-ev-battery-verification.json)

A one-hour supervisory delay lowers modeled peak attainment from 468
to 386 of 623 days when the battery can use a local current signal to
follow its import ceiling. With the same delay, fixed commands
clipped by a local limit reach nine or 67 days.
[Study](successors/metered-telemetry-delay-v1/README.md) ·
[Findings](docs/results/2026/11-25/metered-telemetry-delay-findings.md) ·
[Verification](docs/results/2026/11-25/metered-telemetry-delay-verification.json)

At 2 kWh, the same-day running threshold reaches 465 of 623 daily
targets. Reserving energy below the peak already incurred raises
it to 468. The same change to the self-consumption rule raises
its count from 185 to 297.
[Study and proof](successors/metered-peak-floor-v1/README.md) ·
[Findings](docs/results/2026/11-25/metered-peak-floor-findings.md) ·
[Verification](docs/results/2026/11-25/metered-peak-floor-verification.json)

The [metered overnight study](successors/metered-overnight-v1.0.1/README.md)
raises the exact 2 kWh maximum from 321 to 529 of 623 positive-peak
days, preserving every daily-empty success. The previous-day
threshold rule reaches 234 days under an ideal current-hour signal.
[Findings](docs/results/2026/11-25/metered-overnight-findings.md) ·
[Verification](docs/results/2026/11-25/metered-overnight-verification.json)

The [metered peak-shaving study](successors/metered-peak-shaving-v1/README.md)
uses an authored battery on published household import and export
profiles. A 1 kW, 2 kWh battery at 90% efficiency in each direction
can reduce the peak by 20% on 321 of 623 complete positive-peak days.
On 148 days there is enough total surplus, but it arrives too late
to meet the peak target from empty inventory.
[Findings](docs/results/2026/11-25/metered-peak-shaving-findings.md) ·
[Verification](docs/results/2026/11-25/metered-peak-shaving-verification.json)

The [continuous alert threshold](successors/continuous-alert-threshold-v1.0.1/README.md)
proves that both battery domains start saving at the same detection
threshold for every false-positive rate and informative report hour.
With 20% false positives, the boundaries are 28.146265% through hour 22
and 28.897451% at hour 23. The first positive gain interval also has
exact continuous savings.
[Findings](docs/results/2026/11-25/continuous-alert-threshold-findings.md) ·
[Verification](docs/results/2026/11-25/continuous-alert-threshold-verification.json)

The [false-positive alert study](successors/alert-false-positive-v1/README.md)
gives the exact lattice value for all binary alerts at every report hour.
At 20% false positives, detection must exceed 28.146265% through hour 22
or 28.897451% at hour 23. The same line certifies the zero-gain region
for continuous inventory. At hour 24 the alert has zero value.
[Findings](docs/results/2026/11-25/alert-false-positive-findings.md) ·
[Verification](docs/results/2026/11-25/alert-false-positive-verification.json)

The [alert sensitivity study](successors/alert-sensitivity-v1.0.2/README.md)
certifies the same import savings for both battery domains across
all sensitivities and 25 report hours. Savings begin above 10.182831%
cold detection through hour 22 and 11.121814% at hour 23. Hour 24
gives zero savings. The value reaches the perfect-detection endpoint
continuously in both domains.
[Findings](docs/results/2026/11-25/alert-sensitivity-findings.md) ·
[Verification](docs/results/2026/11-25/alert-sensitivity-verification.json)

The [delayed cold-alert study](successors/delayed-alert-v1/README.md)
gives exact import gains for 14 channels at every hour from 0 to 24.
At 54.315% cold detection and zero false positives, 40.550 Wh of
savings remain available through hour 17 and 26.815 Wh at hour 23.
Both battery domains have identical gains at all 350 matched roles.
[Findings](docs/results/2026/11-24/delayed-alert-findings.md) ·
[Verification](docs/results/2026/11-24/delayed-alert-verification.json)

The [information budget study](successors/information-budget-v1/reference.md)
characterizes optimal finite forecasts at any Shannon information cap.
At equal priors, 0.1 bits save 33.338 Wh, and approximately 0.250 bits suffice
for half of the complete-revelation gain. The independent numerical
[audit correction](successors/information-budget-v1.0.1/README.md) preserves
the first refusal and all original study values.
[Findings](docs/results/2026/11-24/information-budget-findings.md) ·
[Verification](SOURCES.md#information-budget-verification)

The [all-prior accuracy study](successors/prior-accuracy-v1/README.md)
gives the exact import-savings range for any prior and Bayes accuracy
with finite reports. The largest same-accuracy range is 40.155 Wh at
a 36.5522% cold prior. The upper witness has the same accuracy as
always predicting the warm future. [Findings](docs/results/2026/11-24/prior-accuracy-findings.md)

The forecast-channel study extends the exact posterior result to every
binary error pattern at a half prior. The greatest difference between two
forecasts with the same accuracy is 31.644 Wh of expected import at 4 kW.
The best binary report reaches the bound for all finite alphabets. Both
battery domains share the information gain curve. Forecast calibration and
physical qualification remain open. [Findings](docs/results/2026/11-24/forecast-channel-findings.md)

The [complete-posterior successor](successors/posterior-closure-v1.0.1/README.md)
closes all ten remaining source gaps with two new complete prefix proofs.
Its [findings](docs/results/2026/11-21/posterior-closure-findings.md) certify all
59 intervals over the complete posterior in both battery domains. Thirteen
old proofs and sixteen policy vectors remain reused, with no new vector.
Each domain has seven active posterior and signal-reliability pieces. Their
expected imports differ by a fixed 0.324977586..0.324977587 kWh across every
symmetric signal reliability, while their information-value functions agree.
Both full runtime replays and separate audits pass. The original truncated-pin
refusal remains. All registered support roles stay unchanged; empirical
forecast calibration, physical qualification and native admission remain open.

The earlier [imperfect-signal study](successors/noisy-signal-v1/navigation.md)
gave exact values at six authored signal reliabilities in both battery
domains and a global posterior cover. Its
[findings](docs/results/2026/11-20/noisy-signal-findings.md) retain49exact intervals
and ten positive gaps,all below0.304Wh. Both near-perfect/perfect support jumps
are exactly zero. All2kWsupport negatives and the warm continuous marginal remain.
A resource correction preserves the first compressed-byte failure and reopens
its ten prefix tapes,computing only two additional weights. No empirical forecast
calibration,physical validation or operating authority follows.

The [perfect-announcement timing study](successors/lead-time-v1/README.md)
now retains all25 reveal hours on that same two-branch tree. Its
[findings](docs/results/2026/11-19/lead-time-findings.md) show that signals
through hour17 preserve the full oracle value;later delays cost up to
0.122449 expected kWh in either battery domain. All100 frontier points and200
trajectory roles remain,with23 new global certificates and100 full48h paths.
The2kW all-branch support remains infeasible. This is a perfect-signal model,
with no empirical forecasting or physical validation claim.

The [shared-prefix successor](successors/shared-prefix-dispatch-v1/README.md)
now fixes two futures with identical first 24 hours and branch reveal at hour 24.
Its [findings](docs/results/2026/11-18/shared-prefix-findings.md) quantify the
value of perfect branch information: 0.122449 expected kWh at 4 kW in each battery
domain, under authored half/half weights and hard service/terminal stocks.
The 2 kW support is infeasible. All 16 rows, including 7 negatives, are retained, with
new global prefix certificates and full carried-state thermal/battery checks.
This is a conditional synthetic information value, with no empirical forecast claim.

The [known-support information study](successors/finite-support-causal-v1/README.md)
now constructs a current-only research controller over the same complete
six-condition policy library. Its [findings](docs/results/2026/11-18/finite-support-causal-findings.md)
retain nine attaining runs and three source negatives: the first thermal
observation identifies the known weather tape, preserving its oracle optimum.
Without thermal sensing, the 4 kW cases have no common first heat command in
the finite graph despite individual feasibility. This exposes the distinction
between a causal online API and future knowledge in a complete prior library;
unknown-future performance, physical validity and operating authority remain open.

The additive [coupled thermal study](successors/thermal-dispatch-exchange-v1/README.md)
connects original EN-04 plant responses through whole EN-05 offers. Six of twelve
modeled dispatch rows preserve full service. Eligible pairs import more energy;
hypothetical bill and objective changes remain separate registered outcomes.

The subsequent [joint thermal/battery study](docs/results/2026/11-17/joint-thermal-dispatch-v1.md)
compares exact finite-graph import-energy optimization with one matched
coordinate sweep, using independently admitted EN-04 transitions through EN-05.
Eight of twelve rows preserve full service; three of four eligible pairs import
less energy, while the cold 4 kW pair ties. The warm 2 kW case increases event
peak and the hypothetical cost objective despite its energy saving. Both arms
share feasibility by construction. These reused invented worlds establish
neither continuous-plant optimality nor performance under uncertain forecasts.

A separate [continuous battery refinement](docs/results/2026/11-17/continuous-battery-feasibility-v1.md)
resolves the mild 2 kW lattice question: a full trajectory exists with continuous
inventory under the same thermal graph and coefficient values. Five of six
conditions have verified witnesses; cold 2 kW retains a complete negative model
certificate. These are feasibility results, with no new energy, peak or cost
optimization claim and no native integer-state Simulator execution.

The subsequent [continuous import-energy optimum](docs/results/2026/11-18/continuous-import-optimum-findings.md)
verifies global minimum import on that complete finite thermal graph with
continuous battery inventory and a matched exact-coefficient lattice arm.
Five of six continuous conditions and four lattice conditions have attaining
optima. The largest pairable reduction is 0.633233 kWh over 48 hours (1.230380%);
mild 2 kW is continuous-only feasible and cold 2 kW remains infeasible in both.
All first failures and source values are preserved through versioned verifier
corrections. These reused synthetic cases establish no physical plant optimum,
causal forecasting performance or operating authority.

```sh
PYTHONPATH=src python3 -m energy_orchestration demo --policy mpc --output /tmp/en03-demo.json
PYTHONPATH=src python3 -m energy_orchestration replay /tmp/en03-demo.json
PYTHONPATH=src python3 -m unittest discover -s tests/unit
```

The source [specification](docs/specs/EN-03-energy-orchestration.md) and
[execution plan](docs/specs/03-execution-plan.md) explain the portfolio intent.
The current [system boundary](docs/system-boundary.md) defines units, losses,
information access, constraints and supported extensions. The frozen
[protocol](experiments/protocol.json) owns the comparisons, denominators,
exclusions and stopping rule. The [thesis report](reports/thesis.md) interprets
the complete results and limitations; the [release receipt](docs/release.md)
maps the source gates to executable evidence.

`Simulator.reset(scenario)`, `observe(as_of)`, `step(operation_id, observation,
proposal)` and `score()` implement the public domain interface. Each step
independently checks battery dynamics, site-bus balance, bounds, priority service
and episode terminal inventory. Proposals and executed actions remain separate.
Rejected proposals trigger a registered revalidated local fallback. A duplicate
operation returns its original execution; a changed duplicate or stale
observation fails without advancing time. Infeasible fallback stops explicitly.

Battery energy is restricted to a declared 0.25 kWh lattice. Dynamic programming
is exact on this finite control space. It is not a continuous-plant optimality
claim. Tariffs are hypothetical EUR/kWh values. Service interruption is scored
separately from physical violations; outage load shedding is never called a
zero-violation reliability success. There are no emissions or renewable-origin
export claims.

`demo` accepts `--policy rule|mpc|robust|oracle`, `--seed`, `--intervals 1..96`
and optional `--output`. `replay RECORD` accepts JSON or gzip JSON and checks
scenario/config hashes, every execution and final totals without rerunning a
controller. The oracle deliberately sees future realized inputs and is a bound.

An explicit [causal-time successor](docs/references/causal-time-v1.md) corrects
forecast issuance comparisons for aware offsets and fractional seconds. Its
guarded scenario/simulator and source-bound run/replay entry points preserve
the original physical/controller behavior and retained study outcomes.

Full study replay:

```sh
PYTHONPATH=src python3 experiments/study.py replay
```

`study.py pilot|main` writes first outcomes once, retaining them rather than
overwriting. A main run requires a committed file freeze. Use a new versioned
protocol and output destination for further experiments. Replays do not enlarge
the independent sample. The main study crosses nominal/robust policies with
vintage/persistence forecasts, includes a horizon sweep and injected-fault arm,
and retains every run including failures. All data are independently seeded
synthetic site-day blocks, not measurements from real sites.

The [pinned FND-01 release](docs/source-checksums.json) owns the portable evidence contracts.
Domain execution uses the standard library; contract export/verification uses
the separately released `research-contracts==0.1.0` package and its pinned
validator dependencies. In this workspace, add `../research-contracts/src` to
`PYTHONPATH` in a compatible existing environment; see docs/release.md. No
producer-internal API is imported. The archive exporter binds requests,
responses and traces to frozen experiment/config/input hashes. Observation
streams in these exports are **post-run archives**, indexed by request ID;
controllers receive only the causal Observation object, never these archives.

Hosted model/harness arms require FND-02 and a separately selected accessible
provider and budget. They are recorded exclusions in this release. “Jev” remains
unidentified. Mocks inject deterministic faults at the proposal boundary; they
do not represent an evaluated hosted model or prove remote cancellation.
Thermal loads are modeled in the separate successors above. Empirical storage
models, network dynamics, demand charges and physical actuation remain outside
this delivery. No redistribution license is assigned.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
