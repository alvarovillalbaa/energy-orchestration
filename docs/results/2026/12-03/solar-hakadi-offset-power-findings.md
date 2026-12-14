# Opening-charge allowances around the TalTech dispatch target

At **150 mAh** of opening-charge allowance and 83 strings, the
**4.0400 V** archive screen misses the TalTech dispatch by
**0.291–0.301 W** at the pack terminal even before the reserve.
At **4.0760 V**, the same allowance clears the target with the
1 W reserve and leaves **8.705–8.709 W** of further terminal margin.
[Storage producer bounds](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-2c-offset-power-findings.md)

The fixed dispatch requires about **912.7335 W** at the terminal
before the reserve and **913.7335 W** with it. Both thresholds first
pass at **152 mAh** on the tested grid for the lower voltage cap and
**148 mAh** for the higher cap. The immediately preceding allowances,
150 and 147 mAh respectively, exclude even the base target.
[Exact dispatch comparisons](../../../../successors/solar-hakadi-offset-power-v1/results/study.json)

The join reads only versioned JSON from the storage producer.
It checked all 36 comparisons and read back 16 witnesses for
voltage, quarter-current agreement, power and opening-charge alignment.
The original EN-03 benchmark also replayed all 270 retained runs.
[Consumer method](../../../../successors/solar-hakadi-offset-power-v1/README.md) ·
[Verification](solar-hakadi-offset-power-verification.json)

The 54.302 Wh AC-deliverable stock requirement remains part of
the fixed dispatch. Evidence here concerns the paired archive
recharge windows. Physical acceptance of charge along the same
stock trajectory requires synchronized series measurements.
