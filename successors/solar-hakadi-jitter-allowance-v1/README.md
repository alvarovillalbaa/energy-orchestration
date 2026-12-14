# Minimum opening allowance for a fixed TalTech timing requirement

This comparison exchanges pinned JSON from `storage-density`. It retains the
83 two-cell strings, TalTech charging power, conversion efficiency and required
AC-deliverable stock. At each voltage cap and timing radius, one producer result
sets a lower allowance bound at the base power. The other supplies an upper
bound at the full 1 W reserve. Matching grid minima close the whole continuous
power range by monotonicity of the requirement.

The audit recomputes each witness's fixed correction interval, independent
shifted start intervals, four-quarter current mismatch, peak voltage, and
worst terminal power using only the producer's pinned immutable JSON records.
It also verifies the allowance step and the absence of a surviving smaller
allowance when the producer reports a closed minimum.

The comparison concerns separately acquired recharge traces and modeled
uncertainties. The pack's actual charge alignment, instrument clocks and
recharge feasibility on the TalTech duty cycle require physical evidence.
