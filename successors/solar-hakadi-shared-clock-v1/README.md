# Shared timing error in the fixed TalTech recharge comparison

This comparison joins the certified Hakadi shared-clock endpoints to
the [fixed TalTech dispatch comparison](../solar-hakadi-jitter-transition-v1/README.md).
The consumer uses the producer's versioned JSON result and verification
receipt. The TalTech stock, charge efficiency and terminal requirement
come from the earlier dispatch artifact. This preserves ownership of both
the continuous timing calculation and the dispatch requirements.

The comparison holds the 83-string pack, archived stock, full 1 W terminal
reserve and 149 mAh opening allowance fixed. It checks all five fractions
of common timing error at both voltage caps. At attained endpoints it tests
the current difference, cell voltage, lower terminal-power bound and one
fixed signed opening correction. At excluded endpoints it checks the
recorded constraint violations. It recomputes transfer of the earlier
all-start exclusion through the independent residual component. The
fixed-pair exclusion and the all-start exclusion have separate fields.

The exact independent lower endpoint covers all common fractions since
every mixed timing set is inside that independent square. If the upper
anchor fails at a common shift, that shift belongs to every mixed timing
set at the same radius. Together these anchors refine the fixed-pair
bracket continuously across fractions and between the two caps.

The sensitivity describes the archived windows and the deterministic
timing sets. The consumer does not infer a clock-error distribution,
rerun the PV model or qualify a charge controller.
