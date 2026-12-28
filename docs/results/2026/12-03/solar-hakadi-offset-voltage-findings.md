# TalTech recharge cap across the opening-charge and power range

For the fixed 83-string dispatch, **4.0600 V per cell** is the first
sufficient cap on the 0.1 mV grid throughout **148–150 mAh** of
opening-charge allowance and **912.7335–913.7335 W** of required terminal
power. The power range includes the complete 1 W reserve. The preceding
cap, **4.0599 V**, is excluded throughout the same range.
[Exact dispatch comparison](../../../../successors/solar-hakadi-offset-voltage-v1/results/study.json) ·
[Storage archive bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-offset-voltage-findings.md)

At 4.0599 V the storage producer excludes the loosest corner, 150 mAh
and the base power. The exclusion therefore covers every tighter case.
At 4.0600 V the producer supplies a witness for the tightest corner,
148 mAh and the full reserve. That witness also qualifies at all
intermediate requirements. It supplies **922.4281 W** at the pack
terminal, about **8.6946 W** beyond the base power plus reserve.
The recorded 54.302 Wh AC stock requirement stays part of the fixed
TalTech dispatch.

The consumer imported only pinned producer JSON. It independently
checked exact power, cell voltages, fixed-quarter current mismatch and
opening-charge alignment for four witness records, then verified the
comparison of the two outer corners. The native EN-03 benchmark also
replayed all 270 retained runs and 25,920 decisions.
[Consumer method](../../../../successors/solar-hakadi-offset-voltage-v1/README.md) ·
[Verification](solar-hakadi-offset-voltage-verification.json)

The result concerns archived recharge windows at fixed timing and static
bias allowances. Physical recharge availability over the same sequence of
stock states remains unverified.
