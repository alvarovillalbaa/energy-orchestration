"""Descriptive readback of frozen, independently checked EN-03 optima."""

import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/continuous-import-optimum-v1.0.4'
SOURCE = OWNER / 'successors/continuous-import-optimum-v1.0.1'
OUT = OWNER / 'docs/results/2026/11-18'
PINS = {'freeze.json': '4e879f7221e5d5aea2ed367360249616e661ad8489add333bb23d289118b26f8'}
SOURCE_PINS = {'freeze.json': 'd00a7cde67999cbcb38e5b02272f5c392e6cd846bed8d5414ec72ba7bfc28061',
               'results/manifest.json': 'b943cc73e83cc797c1c3f7969e89c3e6249ccd7483d554aa6d36b76a007cc1d3'}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze():
    for name, digest in PINS.items(): assert sha(STAGE / name) == digest, name
    for name, digest in SOURCE_PINS.items(): assert sha(SOURCE / name) == digest, name
    sys.path.insert(0, str(STAGE))
    import study
    storage = study.storage
    study.check_freeze()
    manifest = storage.records.decode((SOURCE / 'results/manifest.json').read_bytes())
    audit = storage.records.decode((STAGE / 'results/audit.json').read_bytes())
    assert audit['status'] == manifest['status'] == 'PASS'
    assert audit['manifest_sha256'] == SOURCE_PINS['results/manifest.json'] and audit['conditions_checked'] == 6
    costs = {(r['scenario_id'], r['grid_limit_kw'], r['arm']): r['optimal_import_kwh'] for r in audit['optimal_costs']}
    rows = []; certificates = 0
    for receipt in manifest['conditions']:
        raw, pool, data = storage.read(SOURCE / 'results' / receipt['file'])
        assert hashlib.sha256(raw).hexdigest() == receipt['compressed_sha256']
        assert hashlib.sha256(pool).hexdigest() == receipt['pool_sha256']
        assert hashlib.sha256(storage.records.encoded(data)).hexdigest() == receipt['canonical_scientific_sha256']
        result = data['result']; certificates += sum(4 * len(hour) for hour in result['proof'])
        c, f = result['continuous_optimum_kwh'], result['lattice_optimum_kwh']
        gap = f - c if f is not None else None
        off_lattice = []
        for name, optimum in [('continuous_inventory', c), ('quarter_kwh_lattice', f)]:
            arm = data['arms'][name]
            assert (arm['status'] == 'optimal') == (optimum is not None)
            if optimum is None: off_lattice.append(None); continue
            assert costs[data['scenario_id'], data['grid_limit_kw'], name] == optimum
            witness = arm['witness']
            assert len(witness['quarters']) == 192 and len(witness['battery_energy_kwh']) == 193
            assert witness['battery_energy_kwh'][0] == witness['battery_energy_kwh'][-1] == 1
            assert witness['thermal_states'][0] == witness['thermal_states'][-1] == 0
            assert study.energy_total(witness) == optimum
            off_lattice.append(sum((e * 4).denominator != 1 for e in witness['battery_energy_kwh']))
        if gap is not None: assert gap >= 0
        rows.append({'scenario_id': data['scenario_id'], 'grid_limit_kw': data['grid_limit_kw'],
                     'continuous_status': data['arms']['continuous_inventory']['status'],
                     'lattice_status': data['arms']['quarter_kwh_lattice']['status'],
                     'continuous_import_kwh_exact': None if c is None else str(c),
                     'lattice_import_kwh_exact': None if f is None else str(f),
                     'lattice_minus_continuous_kwh_exact': None if gap is None else str(gap),
                     'continuous_import_kwh': None if c is None else float(c),
                     'lattice_import_kwh': None if f is None else float(f),
                     'lattice_minus_continuous_kwh': None if gap is None else float(gap),
                     'relative_to_lattice_percent': None if gap is None else float(100 * gap / f),
                     'continuous_off_lattice_boundary_states': off_lattice[0],
                     'lattice_off_lattice_boundary_states': off_lattice[1]})
    assert certificates == audit['verified_quarter_transforms']
    paired = [r for r in rows if r['lattice_import_kwh'] is not None]
    summary = {'conditions': len(rows), 'continuous_optimal': sum(r['continuous_status'] == 'optimal' for r in rows),
               'lattice_optimal': len(paired), 'paired_conditions': len(paired),
               'continuous_only_feasible': sum(r['continuous_status'] == 'optimal' and r['lattice_status'] == 'infeasible' for r in rows),
               'both_infeasible': sum(r['continuous_status'] == r['lattice_status'] == 'infeasible' for r in rows),
               'largest_lattice_minus_continuous_kwh': max(r['lattice_minus_continuous_kwh'] for r in paired),
               'largest_relative_to_lattice_percent': max(r['relative_to_lattice_percent'] for r in paired)}
    result = {'status': 'PASS', 'version': audit['version'], 'source_version': manifest['version'],
              'pins': {**PINS, 'results/audit.json': sha(STAGE / 'results/audit.json')}, 'source_pins': SOURCE_PINS,
              'summary': summary, 'rows': rows, 'verified_quarter_transforms': certificates,
              'inherited_witness_audit': audit['inherited_witness_audit'],
              'compressed_scientific_bytes': manifest['compressed_scientific_bytes'],
              'physical_validation': False, 'new_measurements': 0, 'new_untouched_holdout': False,
              'control_authority': 'none', 'formal_proof_checker': False,
              'interpretation': 'Exact minimum of the registered finite thermal graph with quarter-hour real-coefficient battery dynamics and known invented forcing. Matched lattice uses identical coefficients. Rounded display values are descriptive; full exact fractions remain in every row. No continuous-thermal or physical plant optimum follows.'}
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return result, stream.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    result, table = analyze()
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    for name, data in [('continuous-import-optimum-analysis.json', raw), ('continuous-import-optimum-conditions.csv', table)]:
        path = OUT / name
        if args.check: assert path.read_bytes() == data, path
        else:
            with path.open('xb') as handle: handle.write(data)
    print(json.dumps(result['summary'], sort_keys=True))
