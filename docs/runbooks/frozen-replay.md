# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/energy-orchestration" && cd "$work/energy-orchestration"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/energy-orchestration/tree/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a) with tree `7ca236975f29493495ae7beaa4cabd02744663b4`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md) | [docs/results/2026/11-16/joint-thermal-site-dispatch-readiness-v1.md](../../docs/results/2026/11-16/joint-thermal-site-dispatch-readiness-v1.md) |
| [docs/research/2026/2026-11-17/continuous-battery-domain-v1.md](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/docs/research/2026/2026-11-17/continuous-battery-domain-v1.md) | [docs/results/2026/11-17/continuous-battery-domain-v1.md](../../docs/results/2026/11-17/continuous-battery-domain-v1.md) |
| [successors/continuous-battery-feasibility-v1/README.md](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/successors/continuous-battery-feasibility-v1/README.md) | [successors/source-layout-v2/originals/successors/continuous-battery-feasibility-v1/README.md.snapshot](../../successors/source-layout-v2/originals/successors/continuous-battery-feasibility-v1/README.md.snapshot) |
