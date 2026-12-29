# Evidence limits

The local dispatch benchmark cannot establish continuous plant performance.

## Frozen replay

[successors/continuous-battery-feasibility-v1/freeze.json](successors/continuous-battery-feasibility-v1/freeze.json) records or reads historical paths. Follow the [replay guide](docs/runbooks/frozen-replay.md) for those checks. File identity alone does not establish a successful numerical rerun. Missing or restricted inputs remain subject to the [original evidence limits](SOURCES.md).

The AFS layout check flags `docs/research/2026/`. The [frozen inputs](docs/runbooks/frozen-replay.md#current-checkout) must stay there until a separately versioned study can replace these bindings. Use [SOURCES.md](SOURCES.md) for new entries.
