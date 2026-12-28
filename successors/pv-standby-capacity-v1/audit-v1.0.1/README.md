# Audit loader correction v1.0.1

The frozen [first run](../README.md) captured and replayed correctly.
Its original independent audit hit the preserved
[import refusal](first-audit-refusal.json) before evaluating any
numeric check. The correction loads the same frozen audit and runner
under distinct names, then releases the generic alias before the
inherited data readers load. The same arithmetic is used to verify
all capacities and source bindings. This is a verified replay of the
existing study.

    python3 -B audit_adapter.py seal
    python3 -B audit_adapter.py capture --freeze-sha256 FREEZE
    python3 -B audit_adapter.py replay --freeze-sha256 FREEZE

The corrected loader's own freeze and first-attempt marker persist.
Original capture, method and refusal stay available.
