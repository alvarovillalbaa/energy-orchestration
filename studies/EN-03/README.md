# EN-03 · Supply diversity and storage under matched demand

**The [capacity-allocation follow-up](allocation/README.md) met demand with all 10 families in 10 of 18 modeled windows.** It redistributed the same nameplate capacity and changed dispatch. It reuses the original conditions and needs an independent test.

The initial equal-capacity experiment below found up to 10 distinct families, but only 9 in windows where all demand was met. At a 1% minimum share, one system can count 14 technologies only by counting related variants separately. Every 10-family window for the selected broad option had unmet demand. Source counts should always be read alongside the service result.

Each portfolio shares 5.2 kW of nameplate capacity equally among its technologies. The table shows the top option from each portfolio, selected by complete service, then unmet energy, diversity and losses. Figures are means per 48-hour event over the same 18 requests. All figures below are outputs of hypothetical equipment and resource profiles.

| Portfolio | Complete windows | Mean unmet kWh | Mean spill kWh | Mean conversion loss kWh | Mean families at 1% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gas and coal reference | 9/18 | 1.31 | 0.00 | 0.00 | 1.50 |
| Solar PV and wind | 0/18 | 43.45 | 17.34 | 0.33 | 2.00 |
| PV, wind, reservoir and gas | 4/18 | 14.07 | 2.63 | 0.15 | 4.00 |
| Twelve nonfossil technologies | 8/18 | 7.66 | 13.05 | 0.26 | 7.94 |
| All fourteen technologies | 7/18 | 5.87 | 8.15 | 0.16 | 9.17 |

In the broad mix, flexible generation before lithium-ion discharge completed seven windows, versus five when the store discharged first and four without storage. The first strategy spilled 8.15 kWh on average against 6.33 for storage first. Its 1% family count ranged from 7 to 10, falling to 4–6 at a 10% cutoff. The six other storage cards each completed six windows with flexible generation first. These relative outcomes depend on assumed efficiencies and identical stock and power budgets. They cannot establish a chemistry ranking. The fossil comparison excludes emissions, costs and upstream losses.

## Method and evidence

The 1,440 deterministic windows cross five portfolios, eight storage options including no storage, two policies, three resource regimes and six thermal profiles. The [input projection](project.py) checks EN-04's thermal producer and EN-05's offers against pinned digests, including eligibility and units. It keeps both trajectories for every weather case over all 48 hours, including recovery. These are one plant's alternative synthetic schedules. Their heating requirements are requests. A curtailed window cannot establish that the original heating service was delivered. Run `python3.12 -B project.py` to compare against the original local EN-04 and EN-05 archives.

PV and concentrated solar share one family, as do the two wind, hydro and bioenergy technologies. Geothermal, nuclear, tidal, wave, gas and coal each count separately. Proportional attribution follows each generator through charging, withdrawal and spill. Storage is excluded from generation counts. The model honors state and converter limits, upward ramps and resource budgets for dispatchable supplies. Both policies begin and finish empty, with any forced terminal excess counted as spill. Every window checks the source, stock and bus balances. Demand is identical across arms within each operating condition.

The supply model has no equipment sizing optimization, regional siting, start-up dynamics, transmission limits or empirical dispatch assurance. EN-06 tests network constraints separately. Further work should vary capacity shares while fixing budget, weather, emissions and service. The [EN-02 retimed recharge transfer](../../docs/results/2026/12-13/solar-hakadi-retimed-clock-findings.md) is a separate archive result. Its cell traces do not calibrate these storage assumptions. Run `python3.12 -B check_handoff.py` here for the independent interval audit.

## Reproduction

Run `python3.12 -B run.py --verify` in this directory. It checks [frozen inputs](freeze.json), recomputes the [registered study](protocol.json) offline, runs the checks and requires byte-identical [results](result.json). The local freeze records identity without independent preregistration. A changed model or cohort needs a successor version.
