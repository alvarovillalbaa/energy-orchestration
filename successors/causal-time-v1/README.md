# Causal time v1

Active version: `en03-causal-time/1.0.1`.
This source-bound successor fixes forecast-issuance comparisons for aware
timestamps and fractional seconds. It preserves the original controller,
physics, fallback and retained studies.

Run from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/causal-time-v1/src python3.12 -m causal_energy_v1 demo --policy mpc --intervals 8
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/causal-time-v1/src python3.12 -m causal_energy_v1 replay successors/causal-time-v1/results/v1.0.1/demo.json
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/causal-time-v1/src python3.12 -m unittest discover -s successors/causal-time-v1/tests
```

Python entry points are `scenario_from_dict`, `Simulator`, `run` and `replay`
from `causal_energy_v1`. The original API remains available for its frozen
study; use these explicit successor entry points for the corrected admission
boundary. No dependencies, installation or network access are required.

Read the [defect, source lineage and limits](../../docs/references/causal-time-v1.md).
The [original counterexample](results/counterexample.json) and
[bounded equivalence checks](results/v1.0.1/equivalence.json) are implementation
evidence on synthetic fixtures, not a new independent scientific study.

The [1.0.0 history manifest](history/1.0.0/manifest.json) binds the preserved
first source/evidence archive. Ordinary 1.0.0 result files remain unchanged;
the current replay entry point accepts current-version source bindings only.
