# Continuous DC firming of refreshed PV schedules

EN-03 consumes the versioned [EN-01 link tape](../../../solar-capture/successors/pv-firming-input-v1/README.md).
It includes four schedules across 2,163 five-minute links and 144 runs.
Within each link the delivery target is affine between the observed start
and the forecast end. It resets to the next observed start at the boundary.
Both one-sided power values count. Generation is either the affine
interpolant of observed I-V sweep powers or any nonnegative path satisfying
the source's 1× or 2× ramp constraint and observed endpoints. The two
retrospective limits are retained from the producer.
[IEA PVPS Task 13 source dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/).

Let \(m\) be generation minus scheduled delivery in W at the DC bus.
Charging stores \(0.9\,m\) from nonnegative surplus. A deficit draws
\(-m/0.9\) from inventory. The lower and upper PV ramp envelopes are
simultaneously feasible paths, formed by joining the interval extrema.
The inventory derivative is monotone in generation, so those same paths
bound every no-spill cumulative inventory. The smallest common initial
stock is the negative minimum prefix of the lower path, with the initial
zero included. Capacity is the maximum upper prefix minus the minimum
lower prefix. All extrema include the interval interiors. The extrema
of the signed mismatch certify the directional converter power requirements.

For the spill case, clip positive mismatch to the allowed charge power
and send any remaining surplus to curtailment. The discharge requirement
stays fixed because the schedule must be met. On the lower generation
path let \(A(t)\) be cumulative net stock change after charge clipping
and conversion losses. Capacity must cover the largest ordered drawdown
\(A(s)-A(t)\) for \(s\leq t\). The initial stock must cover
\(-\min A(t)\), including the initial zero. These conditions suffice.
Greedy charging uses the available surplus and spills at the upper stock
boundary. With capacity \(B\) and initial stock \(x_0\), its stock is
\(A(t)+\min(x_0,B-\max_{s\leq t}A(s))\). Every other path has pointwise
larger admitted net inventory inflow, so its prefixes and ordered
drawdown feasibility follow. The lower path attains the capacity bound.
Each directional power gate admits equality.

Split each affine mismatch segment at zero and at the positive charge cap.
Integrate the stock derivative exactly in Wh. Independent positive-part
primitives check every segment integral, and a saturating step recurrence
checks the attaining greedy inventory. A lossless ablation reproduces the
producer's capacities at the sampled knots. Compare the authored symmetric
50 W and 100 W limits per module, with and without spillage. The cases
allow one preselected inventory within each run and free terminal stock.
The reference is an exact conditional engineering model. Sub-interval
generation, measured storage losses, external energy, overnight carry and
AC delivery are outside the evidence.

The first attempt reached JSON encoding and exceeded Python's decimal
integer conversion limit. Version 1.0.1 retains exact fractions as short
decimal rational strings or, for larger values, a pair of signed
hexadecimal numerator and denominator strings. Feasibility assertions
compare stock prefixes directly with their bounds. The schedules, ramp
limits, charge gates, efficiency and mathematical comparisons carry
forward. [Preserved first attempt](../pv-firming-v1/results/failure.json).

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
