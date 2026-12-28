# Equal-energy PV schedules chosen before each window

Version 1.0.1 corrects the daily aggregation in the first attempt.
The analysis retains the original inputs and experimental design.
[Original failure](../pv-causal-window-shape-v1/results/failure.json)

Use the same measured ten-second PV generation as the
[midnight inventory study](../pv-midnight-carry-v1/README.md).
Every schedule requests the same AC energy within each five-minute
window. Its volume equals the previous observed block's energy.
The new comparison changes when that volume is due within the window.
[TalTech source data](https://doi.org/10.48726/6hayh-x0h25)

The flat target sets one power level. The replay target copies the
earlier block's thirty-bin shape. A third target uses a smooth ramp
whose two half-block means reproduce the preceding block's difference,
with a slope limit that keeps every request within the declared AC
power range. For each shape, test blends of one quarter, one half and
one toward the flat request. All thirty requests are fixed from
completed samples at the same origin.

The study selects the best-delivering candidate per hardware setting
on June 16–30 and retains the selection before computing July and
August outcomes. Keep every fixed candidate, the exact 346.5 Wh
deliverable capacity and 81% modeled round-trip efficiency, with
converter limits of 2.1 and 4.62 kW and a separate zero-stock control.
Stock crosses a midnight only when it follows a supported window
with no interruption. Compare gaps to a five-minute relaxation that
removes within-window chronology and has no more restrictive power
limits. Its upper bound applies to all schedules meeting the same
energy budget per block.

The actual modeled dispatch reacts to the current generation bin
within its fixed target. The target schedule itself is decided earlier.
The archive contains one inverter, and the assumed battery is a model.
The study leaves a customer's within-window delivery tolerance,
measured power limits and field service open.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```

[Findings](../../docs/results/2026/11-25/pv-causal-window-shape-findings.md) ·
[Verification](../../docs/results/2026/11-25/pv-causal-window-shape-verification.json)
