"""Independent whole-model verification of the pooled successor certificates."""

from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import sys
import time

import bindings
import certify
import storage

HERE = Path(__file__).resolve().parent
records = bindings.module('records')


def witness_module(inputs):
    relative = 'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py'
    path = bindings.OWNER / relative
    if bindings.sha(path) != inputs.PINS[relative]: raise ValueError('inherited witness auditor changed')
    spec = importlib.util.spec_from_file_location('_en03_preserved_witness_checker', path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module


def adapt(record):
    def exact(q): return {'numerator': str(q.numerator), 'denominator': str(q.denominator)}
    w = record['witness']; adapted = dict(w)
    adapted['battery_energy_kwh'] = [exact(q) for q in w['battery_energy_kwh']]
    adapted['quarters'] = [{**q, 'action': {k: exact(v) for k, v in q['action'].items()}} for q in w['quarters']]
    return {'witness': adapted, 'thermal_replay': record['thermal_replay'],
            'non_lattice_boundary_states': sum((q * 4).denominator != 1 for q in w['battery_energy_kwh'])}


def audit(logical_time):
    primary_paths = {bindings.PARENT / 'value.py', bindings.PARENT / 'optimizer.py'}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and Path(filename).resolve() in primary_paths: raise RuntimeError('independent process imported primary optimizer')
    inputs = bindings.module('inputs'); conditions, binding = inputs.load(logical_time)
    raw_manifest = (HERE / 'results/manifest.json').read_bytes(); manifest = records.decode(raw_manifest)
    if manifest['status'] != 'PASS' or manifest['input_binding'] != binding or len(manifest['conditions']) != 6:
        raise ValueError('complete matching first capture required')
    prior = json.loads((bindings.OWNER / 'successors/continuous-battery-feasibility-v1/results/study.json').read_text())
    statuses = {(r['scenario_id'], r['grid_limit_kw']): r['status'] for r in prior['rows']}
    inherited = witness_module(inputs)
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0,
             'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    costs, differences, checks = [], [], []
    start = time.monotonic()
    for index, (condition, receipt) in enumerate(zip(conditions, manifest['conditions'], strict=True)):
        if receipt['file'] != f'condition-{index}.json.xz': raise ValueError('unregistered certificate locator')
        raw, pooled, data = storage.read(HERE / 'results' / receipt['file'])
        if records.sha(raw) != receipt['compressed_sha256'] or records.sha(pooled) != receipt['pool_sha256']:
            raise ValueError('certificate payload hashes differ')
        if records.sha(records.encoded(data)) != receipt['canonical_scientific_sha256']:
            raise ValueError('lossless decoded scientific hash differs')
        if (data['scenario_id'], data['grid_limit_kw']) != (condition['scenario_id'], condition['grid_limit_kw']):
            raise ValueError('condition identity/order differs')
        result = records.restore_result(data['result'])
        report = certify.verify_condition(result, condition['blocks']); checks.append(report)
        continuous, finite = result['continuous_optimum_kwh'], result['lattice_optimum_kwh']
        if (continuous is not None) != (statuses[condition['scenario_id'], condition['grid_limit_kw']] == 'continuous_battery_feasible'):
            raise AssertionError('previous exact reachability parity failed')
        if finite is not None:
            if continuous is None or continuous > finite: raise AssertionError('continuous/finite subset bound failed')
            differences.append(finite - continuous)
        for name, optimum in [('continuous_inventory', continuous), ('quarter_kwh_lattice', finite)]:
            arm = data['arms'][name]
            if optimum is None:
                if arm['status'] != 'infeasible' or arm['witness'] is not None: raise AssertionError('negative outcome differs')
                continue
            if arm['status'] != 'optimal': raise AssertionError('attaining witness missing')
            inherited.witness(adapt(arm), condition['case'], condition['base_frames'], tally)
            w = arm['witness']; energy = sum((q['action']['imported_kw'] / 4 for q in w['quarters']), Q(0))
            if energy != optimum or energy != w['imported_energy_kwh']: raise AssertionError('global lower bound not attained')
            if name == 'quarter_kwh_lattice' and any((e * 4).denominator != 1 for e in w['battery_energy_kwh']):
                raise AssertionError('off-lattice finite arm')
            costs.append({'scenario_id': data['scenario_id'], 'grid_limit_kw': data['grid_limit_kw'], 'arm': name,
                          'optimal_import_kwh': optimum})
        print(json.dumps({'condition': index, 'audit': 'PASS', 'quarter_transforms': report['verified_quarter_transforms']}), flush=True)
        if time.monotonic() - start > 900: raise TimeoutError('independent phase 900 s budget')
    return {'status': 'PASS', 'version': 'en03/continuous-import-optimum/1.0.1',
            'manifest_sha256': records.sha(raw_manifest), 'conditions_checked': 6,
            'verified_quarter_transforms': sum(c['verified_quarter_transforms'] for c in checks),
            'unique_polygon_queries': sum(c['unique_polygon_queries'] for c in checks),
            'memoized_polygon_queries': sum(c['memoized_polygon_queries'] for c in checks),
            'grouped_exact_applications': sum(c['grouped_exact_applications'] for c in checks),
            'counter_scope': 'Logical verification applications include cached identical subproblems; not independent physical proofs.',
            'optimal_costs': costs, 'matched_exact_lattice_minus_continuous_kwh': differences,
            'inherited_witness_audit': tally, 'primary_optimizer_imported': False,
            'physical_validation': False, 'control_authority': 'none'}
