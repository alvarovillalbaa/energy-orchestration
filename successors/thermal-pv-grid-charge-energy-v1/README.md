# Minimum grid energy used to charge the battery at fixed import caps

Keep the 675 site paths and each path's two exact import caps from the
[surplus-only study](../thermal-pv-surplus-charging-v1/README.md). Measure
the minimum energy drawn from the AC grid to charge the battery at the
lower cap, the midpoint and the higher cap. The original EN-05 thermal
paths, EN-01 ten-second PV samples and all other site assumptions stay
fixed for each comparison. [TalTech data](https://data.taltech.ee/records/6hayh-x0h25)

Represent a slot in stored-energy units by the free increment `f`, which
is either maximum local charging or negative mandatory discharge, and
optional paid increment `u`. At fixed grid cap, direct import to load is
fixed. Local surplus has first use of the converter. Grid charging
uses the residual converter and feeder headroom.
The backward reserve rule is `r = max(0, r_next - f - u)`. A forward
dispatch uses free energy first and charges from the grid only to meet
the next reserve. It verifies capacity, import and the end floor.

For any other feasible dispatch, its cumulative paid charge less the
forward rule's cumulative paid charge is nonnegative and bounds its
stock advantage. The free transition is monotone and 1-Lipschitz. If the
forward rule pays to reach the next reserve, the competing dispatch
must also reach it from its own stock. These facts propagate the bound
at each step, proving minimum total paid charge. Divide stored units by
the charge efficiency to report AC energy.

The independent audit reads the native source order separately. Its
backward value function is `k + max(0, t - stock)` on feasible stock,
so a single hinge and a constant suffice. A free increment shifts the
hinge by `-f`. A hinge above capacity contributes the excess to `k`
and clips to capacity. A hinge below zero clips to zero. The optional
paid increment limits feasibility via the backward reserve. This
recursion checks the cost without using the forward charging decisions.

Run `python3.12 -B run_budget.py seal`, then `capture --freeze-sha256 PIN`
once. Reproduce with `replay --freeze-sha256 PIN --study-sha256 HASH`
and independently check with `audit_budget.py` and both pins. The
usual `--thermal-root` and `--solar-root` arguments resolve producer
artifacts when the three repositories are staged away from their checkouts.
