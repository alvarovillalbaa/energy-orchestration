"""Bound old evidence and decode only the necessary witness views in memory."""

from fractions import Fraction as Q
import hashlib
import importlib.util
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
SOURCE = HERE.parent / 'continuous-import-optimum-v1.0.1'
VERSION = 'en03/finite-support-causal/1.0.0'
sys.path.insert(0, str(OWNER / 'src'))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path); value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value; spec.loader.exec_module(value); return value


inputs = module('_finite_support_source_admission', HERE.parent / 'continuous-import-optimum-v1/inputs.py')


def pairs(items):
    result = {}
    for key, value in items:
        if key in result: raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def parse(raw):
    def invalid(value): raise ValueError('nonfinite JSON: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def unpack(value):
    if isinstance(value, dict):
        if set(value) == {'$q'}: return Q(value['$q'])
        return {key: unpack(item) for key, item in value.items()}
    if isinstance(value, list): return [unpack(item) for item in value]
    return value


def pack(value):
    if isinstance(value, Q): return {'$q': str(value)}
    if isinstance(value, dict): return {key: pack(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)): return [pack(item) for item in value]
    return value


def load(path): return unpack(parse(Path(path).read_bytes()))
def encoded(value): return (json.dumps(pack(value), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value): return hashlib.sha256(encoded(value)).hexdigest()


def write(path, value):
    raw = encoded(value)
    if len(raw) > load(HERE / 'protocol.json')['max_report_bytes']: raise ValueError('report byte cap')
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('xb') as stream: stream.write(raw)


def check_files(base, bindings):
    base = Path(base).resolve()
    for name, expected in bindings.items():
        path = base / name
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(base): raise ValueError('unconfined source')
        if sha(path) != expected: raise ValueError('changed bound file: ' + name)


def checked(expected):
    if sha(HERE / 'freeze.json') != expected: raise ValueError('external freeze mismatch')
    check_files(HERE, load(HERE / 'freeze.json')['files_sha256'])
    source = load(HERE / 'source-binding.json'); check_files(OWNER, source['owner_files']); check_files(ROOT, source['workspace_artifacts'])
    return load(HERE / 'protocol.json')


def source_views(settings):
    conditions, binding = inputs.load(settings['logical_research_time'])
    manifest = load(SOURCE / 'results/manifest.json')
    accepted = load(HERE.parent / 'continuous-import-optimum-v1.0.4/results/audit.json')
    assert manifest['status'] == accepted['status'] == 'PASS' and manifest['input_binding'] == binding and len(conditions) == 6
    assert accepted['manifest_sha256'] == sha(SOURCE / 'results/manifest.json')
    costs = {(row['scenario_id'], row['grid_limit_kw'], row['arm']): row['optimal_import_kwh'] for row in accepted['optimal_costs']}
    result = []
    for condition, receipt in zip(conditions, manifest['conditions'], strict=True):
        path = SOURCE / 'results' / receipt['file']; assert sha(path) == receipt['compressed_sha256']
        decoder = lzma.LZMADecompressor(memlimit=settings['source_payload_expanded_byte_cap'])
        raw = decoder.decompress(path.read_bytes(), max_length=settings['source_payload_expanded_byte_cap'] + 1)
        assert len(raw) <= settings['source_payload_expanded_byte_cap'] and decoder.eof and not decoder.unused_data
        assert hashlib.sha256(raw).hexdigest() == receipt['pool_sha256']
        pooled = parse(raw); view = unpack(pooled['data'])
        assert (view['scenario_id'], view['grid_limit_kw']) == (condition['scenario_id'], condition['grid_limit_kw'])
        for arm in settings['arms']:
            item = view['arms'][arm]; key = (condition['scenario_id'], condition['grid_limit_kw'], arm)
            if item['witness'] is None: assert item['status'] == 'infeasible' and key not in costs
            else: assert item['status'] == 'optimal' and item['witness']['imported_energy_kwh'] == costs[key]
        result.append((condition, view))
    return result
