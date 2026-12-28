"""Post-hoc separation of the audited initial-stock obstructions."""

from collections import Counter
from datetime import date
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[3]/'successors/metered-peak-shaving-v1'
sys.path.insert(0, str(STAGE))
from independent import increment, observations
from meters import ONE_HOUR, cohort, encoded, parse, release, window
sys.path.pop(0)


def main():
    p, receipt = [json.loads((STAGE/name).read_bytes()) for name in ('protocol.json','acquisition.json')]
    study_path = STAGE/'results/study.json'
    study = json.loads(study_path.read_bytes())
    raw = release(p, receipt)
    primary, _, tape = cohort(p, *parse(raw, p))
    separate, _ = observations(raw, p)
    assert study['source_tape_sha256'] == tape
    start, _ = window(p)
    results = {}
    for power, eta in product(p['battery_power_kW'], p['charge_and_discharge_efficiency']):
        tag = f'{power}kW_eta{eta}'
        adm = Counter()
        sites = {name: Counter() for name in p['sites']}
        for (site, day, _, values), old in zip(primary, study['days'], strict=True):
            assert (site, day) == (old['site'], old['day_utc'])
            if values is None:
                continue
            if Q(old['baseline_peak_kW']) == 0:
                status = 'zero_baseline'
            else:
                day_origin = start+(date.fromisoformat(day)-start.date())
                paired = [increment(separate, day_origin+h*ONE_HOUR,
                                    [site+'_grid_import', site+'_grid_export'])[1] for h in range(24)]
                assert values == paired
                peak = Q(old['target_peak_kW'])
                net = [a-b for a,b in values]
                available = sum(min(Q(power), max(Q(0), -v))*Q(eta) for v in net)
                required = sum(max(Q(0), v-peak)/Q(eta) for v in net)
                original = old['models'][tag]['status']
                if original == 'power_obstruction':
                    status = original
                elif original == 'feasible':
                    assert available >= required
                    status = 'feasible'
                elif available < required:
                    assert original == 'chronology_obstruction'
                    status = 'insufficient_even_if_reordered'
                else:
                    assert original == 'chronology_obstruction'
                    status = 'enough_total_but_too_late'
            adm[status] += 1
            sites[site][status] += 1
        assert sum(adm.values()) == study['counts']['complete_days']
        results[tag] = {'all_sites': adm, 'by_site': sites}
    output = {'status': 'PASS', 'classification': 'post_hoc_decomposition',
              'study_sha256': sha256(study_path.read_bytes()).hexdigest(), 'results': results}
    path = HERE/'metered-peak-shaving-timing.json'
    if '--check' in sys.argv:
        assert path.read_bytes() == encoded(output)
    else:
        with path.open('xb') as stream:
            stream.write(encoded(output))
    print(json.dumps(output, sort_keys=True))


if __name__ == '__main__':
    main()
