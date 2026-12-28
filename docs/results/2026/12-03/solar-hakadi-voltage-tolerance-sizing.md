# TalTech sizing by Hakadi charge voltage at 100 µA

At 100 µA of allowed absolute difference in each quarter
mean, the fixed TalTech archive screen gives the following
minimum string counts on its 0.1 mV voltage grid. Each
parallel string comprises two cells in series.
[EN-02 voltage crossover](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-voltage-tolerance-findings.md)

| Per-cell charge cap on the grid | Minimum parallel strings in the archive screen |
|---:|---:|
| 3.9811 V or below | At least 83 |
| 3.9812–4.0373 V | 82 |
| 4.0374–4.0705 V | 81 |
| 4.0706–4.1000 V | 80 |

Each threshold uses an attaining witness at the lower end
of its band. Lower voltage caps remove windows. At fixed
pack-terminal power, smaller string counts require more
power per string. The 79-string power exclusion applies
throughout the archive.

The 54.302 Wh dispatch witness and its 1,014.148331 W AC
charge requirement carry forward. The charging efficiency
of 90% gives the rounded 912.733498 W terminal floor.
These charge thresholds apply to that fixed power across
the registered 2C discharge cutoffs. The 80-string
witness at 4.0706 V has about 5.29 mW of modeled pack
power margin. Instrument calibration, an operating voltage
margin and the pack's stock-dependent recharge remain open.
[Fixed dispatch comparison](solar-hakadi-bidirectional-findings.md) ·
[Fixed-cap tolerance results](solar-hakadi-quarter-tolerance-sizing.md) ·
[Bound inputs and cap bands](solar-hakadi-voltage-tolerance-sizing.json)
