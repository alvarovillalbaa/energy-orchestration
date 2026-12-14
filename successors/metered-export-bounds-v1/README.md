# Export caps with separate hourly meter registers

Use published nominal-hour import and export counter increments.
Compare the energy from clipping hourly net export with the exact
range of finer export energy compatible with those registers and
authored import and export power limits. Neither counter is inferred
from the other. [CoSSMic household dataset](https://data.open-power-system-data.org/household_data/2020-04-15)

Let `E` and `I` be export and import in kWh, `T` the interval
duration, `C` the export cap, and `Ue` and `Ui` the available
export and import power. If only one direction can flow at a time,
the registers require `E/Ue + I/Ui ≤ T`. The lower capped energy
is `min(1,C/Ue) × E`. The upper is
`min(E,C × (T − I/Ui))`. Sending export at its upper rate
achieves the lower bound. Running import at its upper rate and
spreading export over the remaining time achieves the upper.

A second model permits the two directions to coexist and requires
only the individual rate limits. It replaces the available export
time by `T`. This gives a sensitivity to the direction convention.
Both models treat each interval as independent and keep incompatible
counter pairs visible. The archive gives processed counter endpoints.
It cannot locate the within-hour power trajectories or establish the
assumed rate limits.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-26/metered-export-bounds-findings.md) ·
[Verification](../../docs/results/2026/11-26/metered-export-bounds-verification.json)
