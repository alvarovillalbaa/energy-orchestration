"""Read-only source admission, exact records and the new composed scenario tree."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
SOURCE = HERE.parent / 'continuous-import-optimum-v1.0.1'
VERSION = 'en03/shared-prefix-dispatch/1.0.0'
BRANCHES = ('heating-cold', 'heating-warm')
ARMS = ('continuous_inventory', 'quarter_kwh_lattice')
sys.path.insert(0, str(SOURCE))
import bindings
import storage
records = bindings.module('records')
inputs = bindings.module('inputs')

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); sys.modules[name] = value
    spec.loader.exec_module(value); return value

def pairs(items):
    value = {}
    for key, item in items:
        if key in value: raise ValueError('duplicate JSON key')
        value[key] = item
    return value

def load(path):
    def invalid(value): raise ValueError('nonfinite JSON: ' + value)
    return records.unpack(json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid))

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value): return hashlib.sha256(records.encoded(value)).hexdigest()
def encoded(value): return (json.dumps(records.pack(value), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()

def write(path, value):
    raw = encoded(value)
    if len(raw) > 4 * 1024 ** 2: raise ValueError('report cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)

def check_files(base, files):
    for name, expected in files.items():
        path = base / name
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(base):
            raise ValueError('unconfined source')
        if sha(path) != expected: raise ValueError('source differs: ' + name)

def checked(expected):
    if sha(HERE / 'freeze.json') != expected: raise ValueError('external freeze mismatch')
    check_files(HERE, load(HERE / 'freeze.json')['files_sha256'])
    source = load(HERE / 'source-binding.json')
    check_files(OWNER, source['owner_files']); check_files(ROOT, source['workspace_artifacts'])
    return load(HERE / 'protocol.json')

def composed_case(mild, branch):
    """Admit a new composition; the producer did not certify this new case."""
    keys = ('plant', 'plant_configuration_sha256', 'physical_asset_id', 'control_owner', 'control_variable')
    for key in keys:
        if mild[key] != branch[key]: raise ValueError('incompatible composition: ' + key)
    a = {k: v for k, v in mild['scenario'].items() if k not in ('scenario_id', 'intervals')}
    b = {k: v for k, v in branch['scenario'].items() if k not in ('scenario_id', 'intervals')}
    if a != b or len(mild['hours']) != 48 or len(branch['hours']) != 48:
        raise ValueError('incompatible static state model or horizon')
    for first, second in zip(mild['hours'], branch['hours'], strict=True):
        for key in ('start_utc', 'end_utc'):
            if first[key] != second[key]: raise ValueError('incompatible chronology')
        if len(first['edges']) != 49 or len(second['edges']) != 49: raise ValueError('incomplete thermal graph')
    case = dict(mild)
    case['scenario_id'] = 'mild-prefix-then-' + branch['scenario_id']
    case['scenario'] = dict(mild['scenario'], scenario_id=case['scenario_id'])
    case['hours'] = mild['hours'][:24] + branch['hours'][24:]
    case['scenario']['intervals'] = mild['scenario']['intervals'][:24] + branch['scenario']['intervals'][24:]
    case['source_forcing_sha256'] = [mild['forcing_sha256'], branch['forcing_sha256']]
    case['forcing_sha256'] = digest(case['scenario']['intervals'])
    if case['hours'][23]['end_utc'] != case['hours'][24]['start_utc']: raise ValueError('composition clock gap')
    # Forecast fields are source provenance only; observations never use them.
    return case

def source_data(settings):
    conditions, binding = inputs.load(settings['logical_research_time'])
    by = {(c['scenario_id'], int(c['grid_limit_kw'])): c for c in conditions}
    manifest = load(SOURCE / 'results/manifest.json')
    audit = load(HERE.parent / 'continuous-import-optimum-v1.0.4/results/audit.json')
    if manifest['status'] != audit['status'] or audit['status'] != 'PASS' or manifest['input_binding'] != binding:
        raise ValueError('unaccepted source evidence')
    if audit['manifest_sha256'] != sha(SOURCE / 'results/manifest.json'): raise ValueError('source audit mismatch')
    tails = {}; compositions = {}; admission = []
    for grid in (4, 2):
        mild = by['heating-mild', grid]
        for branch in BRANCHES:
            condition = by[branch, grid]
            if mild['base_frames'] != condition['base_frames']: raise ValueError('electric prefix/site tape differs')
            case = composed_case(mild['case'], condition['case'])
            compositions[grid, branch] = {**condition, 'case': case,
                'blocks': mild['blocks'][:24] + condition['blocks'][24:]}
            receipt = next(r for r in manifest['conditions'] if r['scenario_id'] == branch and r['grid_limit_kw'] == grid)
            raw, pool, data = storage.read(SOURCE / 'results' / receipt['file'])
            if hashlib.sha256(raw).hexdigest() != receipt['compressed_sha256'] or hashlib.sha256(pool).hexdigest() != receipt['pool_sha256']:
                raise ValueError('source payload differs')
            if digest(data) != receipt['canonical_scientific_sha256']: raise ValueError('source scientific values differ')
            tails[grid, branch] = records.restore_result(data['result'])
            admission.append({'grid_limit_kw': grid, 'branch': branch, 'composed_case_sha256': digest(case),
                              'prefix_blocks_sha256': digest(mild['blocks'][:24]),
                              'source_tail_file': receipt['file'], 'source_tail_sha256': receipt['compressed_sha256']})
        cold, warm = (compositions[grid, b] for b in BRANCHES)
        if observations(cold)[:24] != observations(warm)[:24]: raise ValueError('exogenous prefix leak')
        if observations(cold)[24] == observations(warm)[24]: raise ValueError('branch not observable at reveal')
    return by, tails, compositions, admission

def observations(condition):
    """Exogenous hourly information only; source IDs/forecasts are unavailable."""
    return [{'start_utc': h['start_utc'], 'end_utc': h['end_utc'], 'outdoor_c': h['outdoor_c'],
             'internal_kw': h['internal_kw'], 'base_frames': condition['base_frames'][4*i:4*i+4]}
            for i, h in enumerate(condition['case']['hours'])]

def tail_card(result): return result['layers'][24], result['lattice'][24]

def scalar(result, arm, hour=0, state=0, energy=Q(1)):
    if arm == 'quarter_kwh_lattice': return result['lattice'][hour][state][int(energy * 4)]
    values = [m*energy+b for lo, hi, m, b in result['layers'][hour][state] if lo <= energy <= hi]
    return min(values) if values else None

def same_prefix(first, second):
    for key, count in [('thermal_states', 25), ('edge_ids', 24), ('battery_energy_kwh', 97), ('quarters', 96)]:
        if first[key][:count] != second[key][:count]: raise AssertionError('nonanticipation violated: ' + key)

def adapt(witness, thermal):
    def exact(value):
        q = Q(value); return {'numerator': str(q.numerator), 'denominator': str(q.denominator)}
    return {'witness': {**witness,
                'battery_energy_kwh': [exact(v) for v in witness['battery_energy_kwh']],
                'quarters': [{**v, 'action': {k: exact(q) for k, q in v['action'].items()}} for v in witness['quarters']]},
            'thermal_replay': thermal,
            'non_lattice_boundary_states': sum((Q(e)*4).denominator != 1 for e in witness['battery_energy_kwh'])}
