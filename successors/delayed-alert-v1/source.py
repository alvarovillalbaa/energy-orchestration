"""Admit exact source layers without copying the existing certificate tapes."""

from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LEAD = HERE.parent/'lead-time-v1'
NOISE = HERE.parent/'noisy-signal-v1'
RESOURCE = NOISE/'resource-v1.0.1'
CLOSURE = HERE.parent/'posterior-closure-v1.0.1'
ARMS = ('continuous_inventory','quarter_kwh_lattice')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def checked(pin):
    path = HERE/'freeze.json'
    if sha(path)!=pin:
        raise ValueError('frozen protocol digest mismatch')
    freeze = json.loads(path.read_bytes())
    for base, files in ((HERE,freeze['files_sha256']),(OWNER,freeze['source_files_sha256'])):
        for name, expected in files.items():
            if sha(base/name)!=expected:
                raise ValueError(f'frozen file changed: {name}')
    p = json.loads((HERE/'protocol.json').read_bytes())
    if p['version']!=freeze['version'] or p['source_files_sha256']!=freeze['source_files_sha256']:
        raise ValueError('protocol identity')
    return p


@cache
def lead_module():
    spec = importlib.util.spec_from_file_location('_delay_lead_source',LEAD/'record.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def accepted(directory):
    common = lead_module().common
    path = directory/'results/study.json'
    study,audit = common.load(path),common.load(directory/'results/audit.json')
    if study['status']!=audit['status'] or study['status']!='PASS' or audit['study_sha256']!=sha(path):
        raise ValueError(f'unaccepted source: {directory.name}')
    return study


def tape(oracle, directory):
    common = lead_module().common
    mark = oracle['certificate']
    name = mark['file']
    if Path(name).name!=name or not name.startswith('weight-') or not name.endswith('.json.xz'):
        raise ValueError('unregistered posterior payload')
    compressed,pool,data = common.storage.read(directory/'results'/name)
    if (len(compressed)!=mark['compressed_bytes'] or len(pool)!=mark['pool_bytes'] or
            sha256(compressed).hexdigest()!=mark['compressed_sha256'] or sha256(pool).hexdigest()!=mark['pool_sha256']):
        raise ValueError('posterior payload differs from accepted certificate')
    if (data['grid_limit_kw'],data['cold_weight'])!=(4,oracle['cold_weight']):
        raise ValueError('posterior tape role')
    result = common.records.restore_result(data['result'])
    if any(common.scalar(result,domain)!=oracle['values'][domain] for domain in ARMS):
        raise ValueError('posterior root differs from accepted optimum')
    return result


def layers(result):
    if len(result['layers'])<25 or len(result['lattice'])<25:
        raise ValueError('complete prefix state layers required')
    return list(zip(result['layers'][:25],result['lattice'][:25],strict=True))


def intake(p):
    lead = lead_module()
    pin = p['source_files_sha256']['successors/lead-time-v1/freeze.json']
    settings = lead.checked(pin)
    by,_,_,admission,prefix = lead.sources(settings)
    study = accepted(LEAD)
    noise,closure = accepted(RESOURCE),accepted(CLOSURE)
    if study['composition_admission']!=admission or noise['composition_admission']!=admission:
        raise ValueError('parent dispatch trees differ')
    if not closure['all_posterior_weights_globally_resolved']:
        raise ValueError('incomplete accepted posterior cover')
    cold = layers(prefix[4,'heating-cold'])
    warm = layers(prefix[4,'heating-warm'])
    if any(lead.common.scalar(prefix[2,'heating-cold'],arm) is not None for arm in ARMS):
        raise ValueError('2 kW cold support differs')
    silent = {Q(0): warm, Q(1,2): layers(prefix[4,'causal'])}
    for oracle in noise['oracles']:
        q = oracle['cold_weight']
        if not 0<q<Q(1,2):
            continue
        origin = oracle['certificate']['origin']
        directory = {'FIRST_ATTEMPT_REOPENED':NOISE,'RESOURCE_SUCCESSOR_COMPUTED':RESOURCE}[origin]
        silent[q] = layers(tape(oracle,directory))
    for oracle in closure['additional_oracles']:
        q = oracle['cold_weight']
        if 0<q<Q(1,2):
            if q in silent or oracle['certificate']['origin']!='POSTERIOR_CLOSURE_COMPUTED':
                raise ValueError('duplicate or incorrect posterior tape role')
            silent[q] = layers(tape(oracle,CLOSURE))
    if len(silent)!=p['expected_channels']:
        raise ValueError('registered alert channel population differs')
    return by['heating-mild',4]['blocks'][:24],cold,silent,study['frontier']
