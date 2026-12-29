# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/energy-orchestration/tree/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 3 files below byte-identical at their registered paths. For example, [this study record](../../successors/continuous-battery-feasibility-v1/freeze.json) pins [docs/research/2026/2026-11-17/continuous-battery-domain-v1.md](../../docs/research/2026/2026-11-17/continuous-battery-domain-v1.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md](../../docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md)
- [docs/research/2026/2026-11-17/continuous-battery-domain-v1.md](../../docs/research/2026/2026-11-17/continuous-battery-domain-v1.md)
- [successors/continuous-battery-feasibility-v1/README.md](../../successors/continuous-battery-feasibility-v1/README.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/energy-orchestration/archive/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a.tar.gz).

~~~sh
set -eo pipefail
revision=ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a
test "$(git rev-parse "$revision^{tree}")" = "7ca236975f29493495ae7beaa4cabd02744663b4"
stage=$(mktemp -d)
git archive --format=tar --prefix=energy-orchestration/ "$revision" | tar -xf - -C "$stage"
cd "$stage/energy-orchestration"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 2,349 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md) | [docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md](../../docs/research/2026/2026-11-16/joint-thermal-site-dispatch-readiness-v1.md) | 201f1b4de387d48c3ac4778a8b512fd0a0bf8de6c23d973b238d3c0ecc605253 |
| [docs/research/2026/2026-11-17/continuous-battery-domain-v1.md](https://github.com/alvarovillalbaa/energy-orchestration/blob/ca2fbde3d0d57a7fcc58bf2f831e1f2b4c1b947a/docs/research/2026/2026-11-17/continuous-battery-domain-v1.md) | [docs/research/2026/2026-11-17/continuous-battery-domain-v1.md](../../docs/research/2026/2026-11-17/continuous-battery-domain-v1.md) | 0df4f8f8203fa876599ff0d1ec58b986d82aebf9652d93fc72f73fd02e58238a |
