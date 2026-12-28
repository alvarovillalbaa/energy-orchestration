# Initial rule threshold carried into the executable protocol

The first run stopped with a missing configuration key before any
battery optimization or rule replay. The frozen protocol stated a
1 kW threshold for the previous-day rule's first day in prose.
This version adds that same value as the required structured field.
It retains the original inputs, solver and audit by exact hash.
[First invocation](../../docs/results/2026/11-25/metered-overnight-first.json) ·
[Original design](../metered-overnight-v1/protocol.json)
