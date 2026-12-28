"""Read-only pinned admission gate and unchanged coefficient schedules."""

from functools import lru_cache
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
sys.path.insert(0, str(OWNER / 'src'))
PINS = {
    'successors/continuous-battery-feasibility-v1/reachability.py': '2f6ec5d0206530d332e8d07a34bdb28570f0272ae9fcdc7c78d607859dacd837',
    'successors/continuous-battery-feasibility-v1/site-inputs.json': 'fee0399cc3f40c087185816d17de0d397c1445e69ca048df536dedd57f07568a',
    'successors/continuous-battery-feasibility-v1/results/study.json': '6e1334bf5024004815a627594fd276ab7049aae70be74454a0cf47ff23f965ee',
    'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py': 'e5f31928f0d2a9efd33685a4638ae3b2b42655be478ca0ec77e9511ce11ab33a',
}
ADMISSION = 'demand-flexibility/successors/thermal-transition-admission-v1/results/admission.json'
ADMISSION_SHA = '934e7d074f9fa29bf32d0ba1d9c728e27f7173fbbc0d9050e04d964f1fd71ec2'
SEAL = 'successors/joint-thermal-dispatch-v1/input-seal.json'
SEAL_CANONICAL_SHA = '3355880868f03baed70cca2d52287540080bd32f7e20eea4d783f3fc85b32898'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def inherited():
    for relative, expected in PINS.items():
        if sha(OWNER / relative) != expected: raise ValueError('inherited bytes changed: ' + relative)
    path = OWNER / 'successors/continuous-battery-feasibility-v1/reachability.py'
    spec = importlib.util.spec_from_file_location('_en03_continuous_feasibility_parent', path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module


def load(logical_time):
    parent = inherited(); old = parent.predecessor()
    raw = (WORKSPACE / ADMISSION).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ADMISSION_SHA: raise ValueError('admission bytes changed')
    seal = old.strict_json((OWNER / SEAL).read_bytes())
    admitted = old.load_input(raw, seal, SEAL_CANONICAL_SHA, logical_time)
    site = old.strict_json((OWNER / 'successors/continuous-battery-feasibility-v1/site-inputs.json').read_bytes())
    schedules = {(row['scenario_id'], row['grid_limit_kw']): row['base_frames'] for row in site['conditions']}
    if len(schedules) != 6: raise ValueError('complete six-condition site matrix required')
    conditions = []
    for case in admitted['cases']:
        for grid in (4., 2.):
            schedule = schedules[case['scenario_id'], grid]
            if len(schedule) != 192: raise ValueError('complete quarter schedule required')
            blocks = []
            for index, hour in enumerate(case['hours']):
                base = schedule[4 * index:4 * index + 4]
                if not all(f['grid'] == grid and f['buy'] == hour['price_eur_kwh'] for f in base):
                    raise ValueError('grid/tariff frame mismatch')
                edges = []
                for edge in hour['edges']:
                    if not edge['valid']: continue
                    frames = [dict(f, load=f['load'] + edge['electrical_kw']) for f in base]
                    edges.append({'edge': edge, 'frames': [tuple(f[k] for k in ('load', 'pv', 'wind', 'grid')) for f in frames],
                                  'full_frames': frames})
                blocks.append(edges)
            conditions.append({'scenario_id': case['scenario_id'], 'grid_limit_kw': grid, 'case': case, 'blocks': blocks})
            conditions[-1]['base_frames'] = schedule
    return conditions, {'admission_sha256': ADMISSION_SHA, 'admission_id': admitted['admission_id'],
                        'seal_canonical_sha256': SEAL_CANONICAL_SHA, 'logical_time': logical_time,
                        'site_inputs_sha256': PINS['successors/continuous-battery-feasibility-v1/site-inputs.json']}
