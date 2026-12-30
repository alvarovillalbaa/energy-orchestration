# Dispatch under forecast uncertainty

## Questions and order

1. Which plans are feasible on the declared battery lattice?
2. How do nominal and robust policies compare with a rule under different forecasts?

## Hypotheses

Working interpretation of the [study scope](../../../docs/specs/EN-03-energy-orchestration.md). The protocol specifies a directional comparison without a powered superiority claim.

## Reasoning

Different information sets or state grids can confound a policy comparison.

## Method

Use matched current observations and the declared forecast conditions. Separate lattice results from continuous feasibility. Use the [recorded method or acceptance criteria](../../../experiments/protocol.json). This outline leaves the original protocols and thresholds unchanged.

## Evidence and status

See the [study record](../../../README.md) and [supporting references](../../../REFERENCES.md) for existing results. The local dispatch benchmark cannot establish continuous plant performance. The next review should check the first question against the recorded assumptions before extending the comparison.

## Reproducibility

[Source layout v2](../../../successors/source-layout-v2/README.md) tests whether the publication can be recovered from this checkout. See the [replay procedure](../../runbooks/frozen-replay.md) before running historical commands.
