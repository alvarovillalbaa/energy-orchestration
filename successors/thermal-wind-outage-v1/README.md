# Capacity to ride through complete interruptions of wind

This study keeps the three grid caps per site path from the pointwise
wind-floor comparison. Solar is zero, and each quarter receives
either its full authored wind or zero wind. Battery limits, loads,
grid charging, opening stock and minimum closing stock are fixed.

The dispatch uses only current supply and stock. It first serves
demand with the available wind and import, then charges to the
highest permitted stock with any surplus. This update maximizes stock
at every quarter among schedules that have served demand. A discharge
power failure also excludes every schedule. Higher stock dominates
lower stock because excess charge may be curtailed.

For one contiguous outage, the stock at the start comes from the
nominal forward run. A backward calculation gives the stock needed
at the end of the outage to finish its nominal suffix. For any
placement of outages, retain the least maximal stock over each
prefix and outage budget. Each update compares an ordinary quarter
at the same budget with an outage at the preceding budget. The
monotone stock update makes these minima sufficient. The null result
denotes failure even at zero outage quarters.

The results include the first failing outage in each family whenever
the whole horizon is not guaranteed. The independent audit reconstructs
the paths, computes required reserves backward and replays the
counterexamples. No weather-frequency or equal-energy-loss model
is used.

Run `run_outage.py seal`, then use the method digest for `capture`.
The `replay` and `audit` actions also require the study digest.
