# Battery inventory across consecutive metered days

This successor keeps the meter admissions and the 20% daily peak
target from the [daily-empty study](../metered-peak-shaving-v1/README.md).
The battery can retain inventory across midnight inside each run of
complete days. The run starts and ends empty. A missing day breaks the
run. The study compares three capacity cards at 1 kW with 90% efficiency
in each direction. [Frozen design](protocol.json)

For each possible number of completed target days, the forward
optimizer keeps the greatest reachable state of charge. A higher
state can mimic a lower one for this objective, since surplus
charging is optional and all future requirements are lower
bounds on withdrawals. A backward traversal supplies an attaining
path that omits unneeded charge and finishes empty. The independent
audit uses minimum required starting inventory instead of maximum
reachable ending inventory.

The comparison includes a separate optimum that preserves every
day served by the daily-empty calculation, and two rules using
current net flow. The previous-day rule sets its threshold from
the preceding completed day's peak. These simulations use the
hourly net rate as an ideal current observation. Their scores use
the same realized daily target as the offline optimum.
[Original meter release](https://data.open-power-system-data.org/household_data/2020-04-15)

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
