# Recharge start uncertainty on the fixed TalTech dispatch

This comparison exchanges pinned JSON from `storage-density`. It keeps the
TalTech dispatch's 83 two-cell strings, charge power, conversion efficiency
and required AC-deliverable stock. The input supplies two requirement
corners at each cap. The tight corner has 148 mAh of opening-charge
allowance and the full 1 W terminal reserve. The loose corner has 150 mAh
and the base terminal power.

A witness at the tight corner certifies that radius for the whole continuous
range of allowances and targets. An exclusion at the loose corner excludes
that radius throughout the range. The lower radius and the last possibly
feasible grid radius form a bracket for each cap. The consumer recomputes
voltage, worst-quarter mismatch, worst-power lower bound and the fixed
opening-charge correction interval from the witness records.

If the loose-corner witness also meets the reserve, it establishes the
upper radius for every power target at all allowances that admit its
fixed correction. This yields a potentially larger exact-radius range
without treating the witness allowance as minimal.

The comparison applies to the fixed export and stock requirement. The radius is a
property of two interpolated post-2C archive traces and their uncertainty
enclosures. Live clock behavior and physical charge acceptance along the
TalTech stock trajectory remain unverified.
