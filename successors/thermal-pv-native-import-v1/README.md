# Grid import headroom at fixed battery capacity and opening stock

For every archived EN-03 two-day heating treatment, fix the
[quarter-average battery design](../thermal-pv-battery-sizing-v1/README.md)
and make the [ordered native solar replay](../thermal-pv-native-sizing-v1/README.md)
feasible using the smallest increase in the grid import cap. Preserve
the modeled wind, authored load, 3 kW converter and 90% charge and
discharge efficiencies. The original opening stock is also the
terminal minimum. Apply the same method to each scenario's common
quarter-average design across all its windows.
[TalTech solar records](https://data.taltech.ee/records/6hayh-x0h25)

For each 10-second bin, let `n` be demand net of solar and wind, and
`g` be the import cap. If `n-g` exceeds the discharge rating, the
bin is infeasible. Otherwise the maximum stock increment is the
minimum of three affine expressions in `g`: discharge at the
modeled efficiency, charge at the modeled efficiency, and saturation
at the charge limit. Starting from the fixed opening, take each
maximum increment and discard stock above capacity. This gives the
largest stock at every boundary by monotonicity of the update.

The resulting feasibility predicate is monotone. Locate adjacent
power breakpoints bracketing the minimum. On that range every interval
increment is affine. When a stock bound fails, the sum from opening
or the last full battery to the failing boundary must reach the
required stock. Advance the cap to that sum's zero and continue until
the entire path passes. The final active interval excludes all
smaller caps because its sum is monotone and has positive derivative
immediately to the left. The audit checks that certificate separately
and works backward from the terminal minimum to check feasibility.

Use `python3 -B run_import.py replay --freeze-sha256 SHA --study-sha256 SHA`
with the recorded pins. Run `audit_import.py` with the same pins.
Both accept the original solar and thermal artifact roots as arguments.

This bounds the modeled trade between a higher import cap and larger
storage. The result uses separate demand and solar clocks and applies
only at the ten-second interval scale.
