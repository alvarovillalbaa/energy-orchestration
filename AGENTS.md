# Working in energy-orchestration

This repository implements EN-03 only. Read README.md and experiments/protocol.json.
All data and tariffs are synthetic. Never connect this simulator to actuators.
Preserve frozen studies; changes after analysis require a new protocol/version.
The optimizer is exact on the declared finite battery-state lattice, not on a
continuous plant. Domain validation owns physics; FND-01 owns interchange.
Run `PYTHONPATH=src python3 -m unittest discover -s tests/unit` and
`git diff --check`. Do not install an environment when Storage Guard fails.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
