"""Exact records and read-only admission of the accepted two-branch tree."""
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'shared-prefix-dispatch-v1'
sys.path.insert(0, str(PARENT))
import common
sys.path.insert(0, str(HERE))

VERSION = 'en03/perfect-signal-lead-time/1.0.0'
OWNER, ROOT = common.OWNER, common.ROOT
load, sha, digest, encoded, write = common.load, common.sha, common.digest, common.encoded, common.write
HOURS = tuple(range(25))


def checked(expected):
    if sha(HERE / 'freeze.json') != expected:
        raise ValueError('external freeze mismatch')
    common.check_files(HERE, load(HERE / 'freeze.json')['files_sha256'])
    source = load(HERE / 'source-binding.json')
    common.check_files(OWNER, source['owner_files'])
    common.check_files(ROOT, source['workspace_artifacts'])
    return load(HERE / 'protocol.json')


def sources(settings):
    by, tails, cases, admission = common.source_data(settings)
    report = load(PARENT / 'results/study.json')
    audit = load(PARENT / 'results/independent.json')
    if audit['status'] != report['status'] or audit['status'] != 'PASS' or audit['study_sha256'] != sha(PARENT / 'results/study.json'):
        raise ValueError('unaccepted parent')
    prefixes = {}
    for receipt in report['prefix_certificates']:
        raw, pool, data = common.storage.read(PARENT / 'results' / receipt['file'])
        import hashlib
        if (hashlib.sha256(raw).hexdigest() != receipt['compressed_sha256'] or
                hashlib.sha256(pool).hexdigest() != receipt['pool_sha256'] or digest(data) != receipt['canonical_sha256']):
            raise ValueError('parent payload mismatch')
        prefixes[data['grid_limit_kw'], data['kind']] = common.records.restore_result(data['result'])
    return by, tails, cases, admission, prefixes


def card(result, hour):
    return result['layers'][hour], result['lattice'][hour]


def compact(witness):
    return {key: witness[key] for key in ('thermal_states', 'edge_ids', 'battery_energy_kwh', 'imported_energy_kwh')}


def expand(witness, condition):
    """Reconstruct actions from inventories using the inherited action constructor.

    This constructor is shared with capture. The separate witness audit checks
    its exact bus equations, power limits and independent Decimal thermal path.
    """
    w = dict(witness, quarters=[])
    if (len(w['thermal_states']), len(w['edge_ids']), len(w['battery_energy_kwh'])) != (49, 48, 193):
        raise AssertionError('compact witness dimensions')
    inherited = common.inputs.inherited()
    for hour, edge_id in enumerate(w['edge_ids']):
        item = next(e for e in condition['blocks'][hour] if e['edge']['edge_id'] == edge_id)
        edge = item['edge']
        if (edge['source_state'], edge['target_state']) != tuple(w['thermal_states'][hour:hour+2]):
            raise AssertionError('edge stocks differ')
        for q, full in enumerate(item['full_frames']):
            slot = 4*hour+q
            action = inherited.selected_action(inherited.predecessor().Frame(**full), *w['battery_energy_kwh'][slot:slot+2])
            w['quarters'].append({'slot': slot, 'thermal_edge_id': edge_id, 'frame': full,
                                  'action': {k: Q(v) for k, v in action.items()}})
    if sum((q['action']['imported_kw']/4 for q in w['quarters']), Q(0)) != w['imported_energy_kwh']:
        raise AssertionError('compact import differs')
    return w


def same_prefix(a, b, hour):
    for key, count in [('thermal_states', hour+1), ('edge_ids', hour), ('battery_energy_kwh', 4*hour+1), ('quarters', 4*hour)]:
        if a[key][:count] != b[key][:count]:
            raise AssertionError('information prefix differs: '+key)


def frontier(rows):
    values = []
    for grid in (4, 2):
        for arm in common.ARMS:
            pairs = [[r for r in rows if (r['grid_limit_kw'], r['arm'], r['reveal_hour']) == (grid, arm, h)] for h in HOURS]
            costs = [None if any(r['witness'] is None for r in pair) else sum((r['witness']['imported_energy_kwh']/2 for r in pair), Q(0)) for pair in pairs]
            if grid == 4 and any(v is None for v in costs):
                raise AssertionError('missing attaining pair')
            if grid == 2 and any(v is not None for v in costs):
                raise AssertionError('infeasible support lost')
            for hour, value in enumerate(costs):
                if value is not None and hour and value < costs[hour-1]:
                    raise AssertionError('information monotonicity')
                values.append({'grid_limit_kw': grid, 'arm': arm, 'reveal_hour': hour,
                    'status': 'ATTAINED' if value is not None else 'INFEASIBLE_SUPPORT',
                    'expected_import_kwh': value,
                    'remaining_perfect_information_value_kwh': None if value is None else value-costs[0],
                    'benefit_vs_hour24_kwh': None if value is None else costs[-1]-value,
                    'next_hour_delay_penalty_kwh': None if value is None or hour == 24 else costs[hour+1]-value})
    return values
