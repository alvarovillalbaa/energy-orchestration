"""Open canonical source records from the accepted half-prior study."""
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'forecast-channel-v1'
VERSION = 'en03/prior-accuracy/1.0.0'
PINS = {'freeze.json':'21e41da2e308cfedf29c9d0e8a6464542c8b9a88965bf15653e240c48a866720',
        'protocol.json':'f2fe7add83f6391cf0b5dcdc85229b945f96114bbe5ea21666f0f90848232bd9',
        'results/study.json':'92d0c1cd412c3228539af41b64aa18521b03841eac6862ee7aa94e7bc127109e',
        'results/audit.json':'3291c01716e91448f4e2bf936e6e5448c262f56d4f9628817aa0a0d21b7abc41'}


def load_parent_module(name):
    spec = importlib.util.spec_from_file_location('_prior_accuracy_parent_'+name, PARENT/(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old = load_parent_module('record')
load,write,encoded,sha,need = old.load,old.write,old.encoded,old.sha,old.need
ARMS = old.ARMS


def digest(value):
    return sha256(encoded(value)).hexdigest()


def checked(pin):
    path = HERE/'freeze.json'
    need(sha(path) == pin, 'external freeze identity')
    frozen = load(path)
    need(frozen['version'] == VERSION and frozen['before_first_complete_matrix'], 'frozen local study')
    old.verify_files(HERE,frozen['files_sha256'])
    old.verify_files(OWNER,load(HERE/'source-binding.json')['owner_files'])
    protocol = load(HERE/'protocol.json')
    need(protocol['version'] == VERSION and protocol['grid_limit_kw'] == 4 and
         tuple(protocol['battery_domains']) == ARMS, 'fixed domain')
    return protocol


def sources():
    old.verify_files(PARENT,PINS)
    old.checked(PINS['freeze.json'])
    half, audit = [load(PARENT/f'results/{phase}.json') for phase in ('study','audit')]
    need(half['status'] == audit['status'] == 'PASS' and half['freeze_sha256'] == audit['freeze_sha256'] ==
         PINS['freeze.json'] and audit['study_sha256'] == PINS['results/study.json'], 'audited half-prior source')
    need(half['counts'] == audit['counts'] and len(half['closed_frontier']) == 13, 'complete half-prior cover')
    closure = old.parent()
    need(half['source_oracle_roles'] == closure['source_branch_oracle_roles'] and
         half['two_kW_positive_cold_prior_status'] == closure['two_kW_positive_support'], 'source support identity')
    return half,closure


def reconstruct_source_curves(closure):
    # The frozen ancestor imports its own record by its short script name.
    previous = sys.modules['record']
    sys.modules['record'] = old
    try:
        module = load_parent_module('audit')
    finally:
        sys.modules['record'] = previous
    return module.source_curves(closure)


def header(pin,protocol,half):
    return {'version':VERSION,'status':'PASS','freeze_sha256':pin,'parent_pins':PINS,
            'posterior_producer_pins':old.PINS,'grid_limit_kw':protocol['grid_limit_kw'],
            'units':protocol['units'],'limits':protocol['limits'],'source_oracles':half['source_oracle_roles'],
            'two_kw_positive_cold_status':half['two_kW_positive_cold_prior_status'],
            'source_support_endpoint':half['source_support_endpoint'],
            'new_dispatch_solves':0,'physical_validation':False,'empirical_forecast_calibration':False,
            'new_measurements':0,'operating_authority':'none'}
