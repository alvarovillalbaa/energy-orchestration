"""Pinned source-only admission and strict records for a new signal channel."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
VERSION = 'en03/noisy-signal/1.0.0'
SOURCE = HERE.parent / 'shared-prefix-dispatch-v1'
PINS = {'common.py': 'cc9b804aa54963e0eb2e70cd43bdadc8027ee7923cf5875c2c8266b8b070b1c2',
    'planner.py': '7cbc2d780d1f85169c6a3d0c34bbbaff1d469b6e8dcf6e39145f67603b6b229b',
    'verification.py': 'dbf34d5d22eed1bce4fcd3eab1dc68cd3edb96161ca002d4c82518cb6ff43edf'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if sha(SOURCE / 'common.py') != PINS['common.py']:
    raise ValueError('parent intake identity')
sys.path.insert(0, str(SOURCE))
import common
sys.path.insert(0, str(HERE))
ARMS, BRANCHES = common.ARMS, common.BRANCHES
load, encoded, digest = common.load, common.encoded, common.digest


def write(p, value):
    data = encoded(value)
    if len(data) > 4194304:
        raise ValueError('4MiB report cap')
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(data)


def checked(pin):
    if sha(HERE / 'freeze.json') != pin:
        raise ValueError('external freeze')
    common.check_files(HERE, load(HERE / 'freeze.json')['files_sha256'])
    binding = load(HERE / 'source-binding.json')
    common.check_files(OWNER, binding['owner_files'])
    common.check_files(ROOT, binding['workspace_artifacts'])
    return load(HERE / 'protocol.json')


def parent_module(name):
    if name + '.py' not in PINS or sha(SOURCE / (name + '.py')) != PINS[name + '.py']:
        raise ValueError('parent module identity')
    return common.module('_noisy_source_' + name, SOURCE / (name + '.py'))


def lead():
    path = HERE.parent / 'lead-time-v1/record.py'
    if sha(path) != '6c6adb8def0fee92bb843eaf31efb24440c9911c32c13b8edc04e6e3e973d6fb':
        raise ValueError('compact source reader identity')
    return common.module('_noisy_source_records', path)


def compact(w):
    return {k: w[k] for k in ['thermal_states', 'edge_ids', 'battery_energy_kwh', 'imported_energy_kwh']}


def restore(data):
    return common.records.restore_result(data)


def line(policy, p):
    cold, warm = policy['branch_cost_kwh']
    return Q(p) * Q(cold) + (1 - Q(p)) * Q(warm)
