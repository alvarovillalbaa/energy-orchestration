"""Strict records and pinned accepted dispatch evidence."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'posterior-closure-v1.0.1'
VERSION = 'en03/forecast-channel/1.0.0'
ARMS = ('continuous_inventory', 'quarter_kwh_lattice')
PINS = {'freeze.json': 'b789c0f1c0902b6199e1536343164aa5a54edf54afddb7303a0898585201d6a2',
    'protocol.json': 'c1de57be3b4a19b23d4468dbf7976688b6b760f34944e88421ba92dd616042ae',
    'results/study.json': 'cc7dbb8ed6b414b2a72b3c24a895e14948341d14c7ac8cd1355644432ed52942',
    'results/audit.json': '7738a9436577520b760f8818ab8ec4695084539b3b92683d0125115d18258535'}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    def distinct(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), 'duplicate JSON key')
        return result

    def reject(value):
        raise ValueError('nonfinite JSON: '+value)

    return json.loads(path.read_bytes(), object_pairs_hook=distinct, parse_constant=reject)


def encoded(obj):
    def convert(value):
        if isinstance(value, Q):
            return str(value)
        raise TypeError(type(value).__name__)

    return (json.dumps(obj, default=convert, allow_nan=False, sort_keys=True, separators=(',', ':'))+'\n').encode()


def write(path, obj):
    raw = encoded(obj)
    need(len(raw) <= 1048576, '1 MiB scientific record cap')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def numeric(source):
    need(type(source) is dict and set(source) == {'$q'} and type(source['$q']) is str, 'source rational tag')
    value = Q(source['$q'])
    need(str(value) == source['$q'], 'canonical source rational')
    return value


def verify_files(base, files):
    for name, expected in files.items():
        path = base/name
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and path.resolve().is_relative_to(base), 'confined evidence')
        need(sha(path) == expected, 'bound file differs: '+name)


def checked(pin):
    need(sha(HERE/'freeze.json') == pin, 'external freeze identity')
    frozen = load(HERE/'freeze.json')
    need(frozen['version'] == VERSION and frozen['before_first_complete_matrix'] is True, 'freeze version')
    verify_files(HERE, frozen['files_sha256'])
    verify_files(OWNER, load(HERE/'source-binding.json')['owner_files'])
    return load(HERE/'protocol.json')


def parent():
    verify_files(PARENT, PINS)
    s, audit = (load(PARENT/'results'/name) for name in ['study.json', 'audit.json'])
    need(s['status'] == audit['status'] == 'PASS' and s['freeze_sha256'] == audit['freeze_sha256'] == PINS['freeze.json'], 'accepted parent status')
    need(audit['study_sha256'] == PINS['results/study.json'] and audit['counts'] == s['counts'], 'accepted parent audit linkage')
    need(s['all_posterior_weights_globally_resolved'] is True and len(s['posterior_cover']) == 59, 'complete posterior cover')
    need(len(s['source_branch_oracle_roles']) == 8 and len(s['channel_roles']) == len(s['summary']) == 24, 'complete inherited roles')
    return s


def header(pin, protocol, source):
    return {'version': VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': PINS,
        'domain': protocol['primary_domain'], 'units': protocol['units'], 'limits': protocol['limits'],
        'source_oracle_roles': source['source_branch_oracle_roles'], 'source_support_endpoint': source['support_endpoint'],
        'two_kW_positive_cold_prior_status': source['two_kW_positive_support'],
        'registered_symmetric_roles_retained': len(source['summary']), 'registered_joint_mass_roles_retained': len(source['channel_roles']),
        'new_dispatch_solves': 0, 'reused_parent_proofs': True, 'physical_validation': False,
        'empirical_forecast_calibration': False, 'native_or_consumer_admission': False, 'new_measurements': 0,
        'operating_authority': 'none'}
