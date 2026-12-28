# Exact-path launcher for the frozen wind-import audit

The [first isolated audit](first-audit-failure.json) stopped before
its calculations. Ancestor modules had already added their source
directories and the original CLI resolved a different module
called `audit_import`.

This version loads the frozen audit by its pinned path under a unique
module name. Ancestor imports retain their existing resolution.
The [original protocol and outcome](../thermal-wind-import-v1/README.md)
provide all numerical inputs and scientific criteria. Replay still
runs the original entry point. The corrected audit checks the same
first capture using the original audit code.
