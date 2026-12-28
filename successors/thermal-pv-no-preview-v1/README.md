# Thermal service without preview of solar generation

The earlier study minimizes total imported energy with complete
knowledge of the ten-second solar series. This study asks which
import cap guarantees the same authored non-solar site path
for every nonnegative solar realization. It uses EN-01's
measured PV projection and EN-05's pinned thermal recovery
paths. It retains the 2 kWh battery, 3 kW converter, 90%
efficiency each way and 1 kWh opening and terminal floor.
[Earlier optimum](../thermal-pv-total-import-v1/README.md) ·
[TalTech solar data](https://data.taltech.ee/records/6hayh-x0h25)

The zero-solar case determines the guarantee. At a fixed cap,
lower net load weakly reduces required discharge and weakly
increases possible charge. A constant net load within a
quarter-hour gives a constant maximum stock increment. The
stock trajectory under maximum charge is monotone within the
quarter until it reaches capacity. The existing quarter-hour
cap solver gives the exact guarantee with a power or stock
certificate. The zero-solar case itself attains the lower bound.

Precompute the minimum stock required after each slot for
zero future solar. The terminal reserve is 1 kWh. At each
backward step subtract the maximum increment available at zero
solar and clip the result below at zero. A stock above the
reserve can serve the entire suffix. A stock below it cannot
do so when the suffix has zero solar.

The forward rule observes the current solar bin, serves load,
and absorbs local surplus up to the available capacity. It
imports the minimum required to reach the next reserve or
discharges available stock above that reserve to displace grid
supply. The no-solar reserve supplies a feasibility invariant
under every nonnegative PV continuation. The measured replay
compares its energy use with an exact perfect-preview optimum
at the same cap. Current-bin means are revealed at decision
time by assumption. Non-solar inputs and battery capability
remain fixed and known in the model.

For each paired dispatch, the difference in total grid import
equals 19% of the difference in AC grid charging, minus 81%
of the difference in AC local charging, plus 90% of the
difference in final stored kWh. All comparisons retain the
original solar support, including its authored end-bin fill.
