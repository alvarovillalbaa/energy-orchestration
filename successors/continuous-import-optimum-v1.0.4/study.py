"""Complete audit with direct polygon vertices and no rational-key memoization."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SOURCE = HERE.parent / 'continuous-import-optimum-v1.0.1'
TYPED = HERE.parent / 'continuous-import-optimum-v1.0.2'
RESOURCE = HERE.parent / 'continuous-import-optimum-v1.0.3'
sys.path.insert(0, str(SOURCE))
import bindings
import storage
import auditor as inherited
sys.path.insert(0, str(HERE))
import verification

spec = importlib.util.spec_from_file_location('_en03_typed_witness_total', TYPED / 'study.py')
typed = importlib.util.module_from_spec(spec); spec.loader.exec_module(typed)
energy_total = typed.energy_total
records = bindings.module('records')
VERSION = 'en03/continuous-import-optimum/1.0.4'


def write_new(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle: handle.write(raw)


def freeze():
    parent = json.loads((RESOURCE / 'freeze.json').read_text()); files = dict(parent['owner_files'])
    for folder in (RESOURCE, HERE):
        for path in folder.rglob('*'):
            if path.is_file() and not (folder == HERE and (path.name == 'freeze.json' or 'results' in path.relative_to(HERE).parts)):
                files[str(path.relative_to(OWNER))] = bindings.sha(path)
    write_new(HERE / 'freeze.json', records.encoded({'version': VERSION, 'owner_files': files,
                                                   'workspace_artifacts': parent['workspace_artifacts']}))


def check_freeze():
    frozen = json.loads((HERE / 'freeze.json').read_text())
    for path, digest in frozen['owner_files'].items():
        if bindings.sha(OWNER / path) != digest: raise ValueError('frozen owner source/result changed: ' + path)
    for path, digest in frozen['workspace_artifacts'].items():
        if bindings.sha(OWNER.parent / path) != digest: raise ValueError('frozen producer changed: ' + path)
    source = json.loads((HERE / 'source-binding.json').read_text())
    for kind in ('freeze', 'manifest'):
        if bindings.sha(OWNER / source['source_' + kind + '_path']) != source['source_' + kind + '_sha256']:
            raise ValueError('source binding changed')


def audit(logical_time):
    primary_paths = {bindings.PARENT / 'value.py', bindings.PARENT / 'optimizer.py'}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and Path(filename).resolve() in primary_paths: raise RuntimeError('independent audit imported primary kernel')
    inputs = bindings.module('inputs'); conditions, binding = inputs.load(logical_time)
    raw_manifest = (SOURCE / 'results/manifest.json').read_bytes(); manifest = records.decode(raw_manifest)
    if manifest['status'] != 'PASS' or manifest['input_binding'] != binding or len(manifest['conditions']) != 6:
        raise ValueError('complete matching source capture required')
    prior = json.loads((OWNER / 'successors/continuous-battery-feasibility-v1/results/study.json').read_text())
    statuses = {(r['scenario_id'], r['grid_limit_kw']): r['status'] for r in prior['rows']}
    witness_checker = inherited.witness_module(inputs)
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0,
             'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    checks, costs, gaps = [], [], []; began = time.monotonic()
    for index, (condition, receipt) in enumerate(zip(conditions, manifest['conditions'], strict=True)):
        if receipt['file'] != f'condition-{index}.json.xz': raise ValueError('unregistered certificate locator')
        raw, pooled, data = storage.read(SOURCE / 'results' / receipt['file'])
        if records.sha(raw) != receipt['compressed_sha256'] or records.sha(pooled) != receipt['pool_sha256']:
            raise ValueError('source payload hashes differ')
        if records.sha(records.encoded(data)) != receipt['canonical_scientific_sha256']: raise ValueError('decoded scientific hash differs')
        if (data['scenario_id'], data['grid_limit_kw']) != (condition['scenario_id'], condition['grid_limit_kw']):
            raise ValueError('condition identity/order differs')
        result = records.restore_result(data['result']); checks.append(verification.verify_condition(result, condition['blocks']))
        continuous, finite = result['continuous_optimum_kwh'], result['lattice_optimum_kwh']
        if (continuous is not None) != (statuses[condition['scenario_id'], condition['grid_limit_kw']] == 'continuous_battery_feasible'):
            raise AssertionError('previous exact reachability parity failed')
        if finite is not None:
            if continuous is None or continuous > finite: raise AssertionError('continuous/lattice subset bound failed')
            gaps.append(finite - continuous)
        for name, optimum in [('continuous_inventory', continuous), ('quarter_kwh_lattice', finite)]:
            arm = data['arms'][name]
            if optimum is None:
                if arm['status'] != 'infeasible' or arm['witness'] is not None: raise AssertionError('negative outcome differs')
                continue
            if arm['status'] != 'optimal': raise AssertionError('attaining witness missing')
            witness_checker.witness(inherited.adapt(arm), condition['case'], condition['base_frames'], tally)
            witness = arm['witness']; energy = energy_total(witness)
            if energy != optimum or energy != witness['imported_energy_kwh']: raise AssertionError('global lower bound not attained')
            if name == 'quarter_kwh_lattice' and any((e * 4).denominator != 1 for e in witness['battery_energy_kwh']):
                raise AssertionError('off-lattice finite arm')
            costs.append({'scenario_id': data['scenario_id'], 'grid_limit_kw': data['grid_limit_kw'], 'arm': name,
                          'optimal_import_kwh': optimum})
        print(json.dumps({'condition': index, 'audit': 'PASS'}), flush=True)
        if time.monotonic() - began > 900: raise TimeoutError('independent phase 900 s budget')
    return {'status': 'PASS', 'version': VERSION, 'source_version': manifest['version'],
            'manifest_sha256': records.sha(raw_manifest), 'conditions_checked': len(checks),
            **{key: sum(row[key] for row in checks) for key in ('verified_quarter_transforms', 'grouped_exact_applications', 'polygon_queries_computed', 'memoized_polygon_queries')},
            'counter_scope': 'Logical verification applications and uncached polygon computations, not distinct physical samples or mathematical subproblems.',
            'optimal_costs': costs, 'matched_exact_lattice_minus_continuous_kwh': gaps,
            'inherited_witness_audit': tally, 'primary_optimizer_imported': False,
            'exact_integer_or_rational_objective_sum': True, 'independent_condition_wall_s': 240,
            'physical_validation': False, 'control_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('freeze', 'audit', 'replay-audit'))
    parser.add_argument('--logical-time'); args = parser.parse_args()
    if args.mode == 'freeze': freeze(); print(bindings.sha(HERE / 'freeze.json')); return
    if args.logical_time is None: parser.error('explicit logical research timestamp required')
    check_freeze()
    try:
        result = audit(args.logical_time); raw = records.encoded(result); path = HERE / 'results/audit.json'
        if args.mode == 'replay-audit':
            if path.read_bytes() != raw: raise AssertionError('corrected audit replay differs')
        else: write_new(path, raw)
    except Exception as error:
        path = HERE / 'results' / (args.mode + '-first-failure.json')
        if not path.exists(): write_new(path, records.encoded({'phase': args.mode, 'type': type(error).__name__, 'reason': str(error)}))
        raise
    print(json.dumps({'mode': args.mode, 'status': result['status']}), flush=True)


if __name__ == '__main__': main()
