"""Complete independent Bellman and inherited exact/Decimal witness audit."""

from fractions import Fraction as Q
import gzip
import importlib.util
import json
from pathlib import Path
import sys
import time

import checker
import inputs
import records

HERE = Path(__file__).resolve().parent


def witness_checker():
    relative = 'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py'
    path = inputs.OWNER / relative
    if inputs.sha(path) != inputs.PINS[relative]: raise ValueError('independent inherited witness checker changed')
    spec = importlib.util.spec_from_file_location('_en03_inherited_exact_witness_audit', path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module


def legacy_witness(record):
    def rational(v): return {'numerator': str(v.numerator), 'denominator': str(v.denominator)}
    w = record['witness']
    adapted = dict(w)
    adapted['battery_energy_kwh'] = [rational(v) for v in w['battery_energy_kwh']]
    adapted['quarters'] = [{**q, 'action': {k: rational(v) for k, v in q['action'].items()}} for q in w['quarters']]
    return {'witness': adapted, 'non_lattice_boundary_states': sum((v * 4).denominator != 1 for v in w['battery_energy_kwh']),
            'thermal_replay': record['thermal_replay']}


def audit(logical_time):
    primary_paths = {HERE / 'optimizer.py', HERE / 'value.py'}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and Path(filename).resolve() in primary_paths:
            raise RuntimeError('independent audit process imported a primary optimization module')
    start = time.monotonic()
    conditions, binding = inputs.load(logical_time)
    manifest_raw = (HERE / 'results/manifest.json').read_bytes()
    manifest = records.decode(manifest_raw)
    if manifest['status'] != 'PASS': raise ValueError('first study has errors or incomplete conditions')
    if manifest['input_binding'] != binding: raise ValueError('input binding changed')
    prior = json.loads((inputs.OWNER / 'successors/continuous-battery-feasibility-v1/results/study.json').read_text())
    prior_status = {(r['scenario_id'], r['grid_limit_kw']): r['status'] for r in prior['rows']}
    checked, qtransforms, groups, quarters, hours = 0, 0, 0, 0, 0
    cost_comparisons, lower_differences = [], []
    inherited = witness_checker()
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0,
             'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    if len(manifest['conditions']) != 6: raise ValueError('complete condition matrix required')
    for index, (condition, receipt) in enumerate(zip(conditions, manifest['conditions'], strict=True)):
        began = time.monotonic()
        if receipt['file'] != f'condition-{index}.json.gz': raise ValueError('unregistered condition file locator')
        path = HERE / 'results' / receipt['file']
        if path.stat().st_size > 8 * 1024 ** 2: raise ValueError('compressed condition exceeds artifact budget')
        raw = path.read_bytes()
        if records.sha(raw) != receipt['compressed_sha256']: raise ValueError('condition bytes changed')
        with gzip.open(path, 'rb') as stream: expanded = stream.read(64 * 1024 ** 2 + 1)
        if len(expanded) > 64 * 1024 ** 2: raise ValueError('expanded condition exceeds artifact budget')
        if records.sha(expanded) != receipt['canonical_sha256']: raise ValueError('canonical condition bytes changed')
        data = records.decode(expanded)
        if (data['scenario_id'], data['grid_limit_kw']) != (condition['scenario_id'], condition['grid_limit_kw']):
            raise ValueError('condition order or identity changed')
        result = records.restore_result(data['result'])
        checked_result = checker.verify_condition(result, condition['blocks'])
        qtransforms += checked_result['verified_quarter_transforms']; groups += checked_result['grouped_exact_checks']
        continuous, finite = result['continuous_optimum_kwh'], result['lattice_optimum_kwh']
        if (continuous is not None) != (prior_status[condition['scenario_id'], condition['grid_limit_kw']] == 'continuous_battery_feasible'):
            raise AssertionError('prior exact reachability parity failed')
        if finite is not None:
            if continuous is None or continuous > finite: raise AssertionError('continuous/lattice subset bound failed')
            lower_differences.append(finite - continuous)
        for name, optimum in [('continuous_inventory', continuous), ('quarter_kwh_lattice', finite)]:
            record = data['arms'][name]
            if optimum is None:
                if record['status'] != 'infeasible' or record['witness'] is not None: raise AssertionError('invalid negative result')
                continue
            if record['status'] != 'optimal': raise AssertionError('missing optimal witness')
            inherited.witness(legacy_witness(record), condition['case'], condition['base_frames'], tally)
            w = record['witness']
            energy = sum((q['action']['imported_kw'] / 4 for q in w['quarters']), Q(0))
            if energy != optimum or energy != w['imported_energy_kwh']: raise AssertionError('witness does not attain global lower bound')
            if name == 'quarter_kwh_lattice' and any((e * 4).denominator != 1 for e in w['battery_energy_kwh']):
                raise AssertionError('lattice arm contains off-grid state')
            quarters += 192; hours += 48; cost_comparisons.append({'scenario_id': data['scenario_id'],
                'grid_limit_kw': data['grid_limit_kw'], 'arm': name, 'optimal_import_kwh': optimum})
        checked += 1
        checker.finite_matrix.cache_clear()
        if time.monotonic() - began > 120: raise TimeoutError('independent condition 120 s budget')
        if time.monotonic() - start > 900: raise TimeoutError('independent phase 900 s budget')
    return {'status': 'PASS', 'manifest_sha256': records.sha(manifest_raw), 'conditions_checked': checked,
            'verified_quarter_transforms': qtransforms, 'grouped_exact_checks': groups,
            'optimal_witness_quarters': quarters, 'optimal_witness_thermal_hours': hours,
            'inherited_witness_audit': tally, 'optimal_costs': cost_comparisons,
            'matched_exact_lattice_minus_continuous_kwh': lower_differences,
            'primary_optimizer_imported': False, 'physical_validation': False,
            'optimality_scope': 'Finite admitted thermal graph and time-discrete exact-coefficient battery model only'}
