# Minimum grid import cap under complete wind outages

The [fixed-cap outage study](../thermal-wind-outage-v1/README.md)
finds how many windless quarters three existing import limits can
support. This successor finds the exact import limit for a given
budget. It compares a single loss block with a budget that can be
spent in any quarters. Solar is zero, the battery may charge from
the grid, and the same three thermal command paths are drawn from
EN-05. Whole-quarter wind losses use EN-03's authored wind.

The inherited maximum-stock dispatch serves each quarter from
observed supply and preserves as much stored energy as possible.
Any other service-preserving dispatch from the same opening stock
can attain at most that stock. To test a cap for a single loss
block, start each possible block with its maximal nominal prefix
stock and compare its ending stock against the nominal suffix
reserve. Testing blocks of the full allowed width covers smaller
blocks because removing additional wind can only decrease stock.
For arbitrary placement, retain the least maximal prefix stock
and its witness mask for each spent budget. The transition takes
the lower of the nominal and outage branches. Monotonicity of the
clipped stock update makes the retained state sufficient.

Start each inverse at a certified cap for an outage allowed in
the current family. If the feasibility check finds a failure, solve
that outage tape exactly using the existing deterministic cap
inverse. This gives a strictly higher necessary cap. The algorithm
visits each obstructing tape at most once because subsequent
caps can already serve that tape. The final causal feasibility
check yields an upper certificate. A saved tape and its binding
stock or discharge-power constraint certify the lower endpoint.

Each cap is audited with independently reconstructed site paths,
backward reserves, and its sharp lower certificate. The 675 original
roles supply fixed-cap parity across dates. There are nine distinct
physical traces after removing solar, so each cap is summarized
once per forcing and thermal path. A common cap is the maximum of
the corresponding exact path caps.

Wind loss here means complete loss for a selected quarter. Equal
budgets can remove different amounts of energy. Field outage
frequency, net load forecast error and physical dispatch await
separate validation.
