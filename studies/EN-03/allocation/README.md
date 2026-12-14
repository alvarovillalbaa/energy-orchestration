# EN-03 follow-up · Fixed capacity, revised allocation

**Ten of 18 modeled windows met every electrical request while receiving at least 1% of served energy from each of ten primary families.** Nine also crossed the threshold for each of the 14 technologies. The earlier broad portfolio with equal nameplate shares and priority dispatch achieved neither outcome.

The first study exposed shortfalls in every 10-family window under the selected policy. This successor asks whether those failures persist when redistributing the same 5.2 kW total nameplate and sharing dispatch among available flexible resources. It retains the same 2 kWh lithium-ion sensitivity, converter limit, 48 hourly requests, power budgets and terminal stock. A separate ledger reuses the parent resource functions and matches all 18 parent service, diversity, loss and spill outcomes on the reference setting.

| Nameplate weights per technology, variable / steady / flexible | Dispatch | All service | Service with 10 families | Mean unmet kWh | Mean spill kWh |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 / 1 / 1 | Priority | 7 | 0 | 5.87 | 8.15 |
| 1 / 1 / 1 | Proportional | 8 | 4 | 4.86 | 8.27 |
| 1 / 2 / 3 | Priority | 7 | 0 | 4.03 | 2.30 |
| 1 / 2 / 3 | Proportional | 11 | 10 | 2.25 | 2.36 |

For the selected case, each variable source gets 0.2 kW, each steady source 0.4 kW and each flexible source 0.6 kW. Residual requests are split in proportion to currently available flexible output after ramp and fuel or water limits. All six cold cases and the mild treatment under low renewable availability remain short. No candidate completed more than 11 windows.

The grid covers 40 configurations and 720 evaluations of already exposed windows. Its best sizing lies at the upper boundaries of both weight ranges. The operating point is an exploratory result. A new demand and resource cohort is needed for confirmation. Flexible capacity includes natural gas and coal, and the study does not optimize emissions, cost, space or minimum physical unit size.

## Reproduction

Run `python3.12 -B run.py --verify` in this directory. It checks [frozen inputs](freeze.json), recomputes the [registered study](protocol.json) offline, runs the checks and requires byte-identical [results](result.json). The local freeze records identity without independent preregistration. A changed model or cohort needs a successor version.
