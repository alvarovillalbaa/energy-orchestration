# Battery sizing on metered import and export profiles

This study asks how much storage would reduce a household's daily
peak hourly net import by 20%. It uses the published CoSSMic
household counters as fixed inputs and an authored battery with
empty initial and terminal daily inventory. Each day uses only
that day's net export as charging supply. The full day's measurements
give an offline sizing bound. [Source package](https://data.open-power-system-data.org/household_data/2020-04-15)

At a proposed import cap, each deficit hour requires a minimum
withdrawal and each surplus hour sets a charge limit in stored kWh.
Starting at zero required terminal stock, work backwards. Add the
mandatory withdrawal, subtract possible charging, and floor at zero.
If the required initial stock is positive, same-day surplus occurs
too late or is insufficient. The largest required stock determines
minimum capacity when the power and initial-stock checks pass.

The independent audit computes cumulative deficits over every
contiguous interval and then checks the resulting exact energy path.
Meter differences and modeled flows use the hourly net boundary.
Reported interpolation markers and unusable days remain visible.
[Protocol](protocol.json) · [Acquisition](acquisition.json)

Replay locally with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
