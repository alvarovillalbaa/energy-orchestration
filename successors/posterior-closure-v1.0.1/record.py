"""Pinned inherited signal model with a separately frozen refinement scope."""
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NOISY = HERE.parent/'noisy-signal-v1'
RESOURCE = NOISY/'resource-v1.0.1'
spec = importlib.util.spec_from_file_location('_posterior_source_record', NOISY/'record.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
sys.path.insert(0, str(HERE))
VERSION = 'en03/posterior-closure/1.0.1'
OWNER, ROOT, common = original.OWNER, original.ROOT, original.common
ARMS, BRANCHES = original.ARMS, original.BRANCHES
sha, load, encoded, digest, write = original.sha, original.load, original.encoded, original.digest, original.write
parent_module, lead, compact, restore, line = original.parent_module, original.lead, original.compact, original.restore, original.line
PINS = {'freeze.json': 'de4ad9886e965d22b28ba9433b13a5b5c4ddfbf8de08afd89005d8603bd10998',
    'results/study.json': '7810189777cd0687d344dd4f48f4a64ae29be5f4693faff2588a213a4adcb1a7',
    'results/audit.json': 'ff6fc0a3bfbf0614e58f2711b38f4f2dcf335f7a5f26b36e21ade0803ed80460'}


SOURCE_FREEZE = '8382213f2618c977bbd34f2b4e47b063e30b4c4eb87e5fd0de59f678e10eba41'


def checked(pin):
    original.checked(SOURCE_FREEZE)
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external closure freeze')
    common.check_files(HERE, load(HERE/'freeze.json')['files_sha256'])
    common.check_files(OWNER, load(HERE/'source-binding.json')['owner_files'])
    for name, value in PINS.items():
        if sha(RESOURCE/name) != value:
            raise ValueError('accepted resource parent identity:'+name)
    settings = load(RESOURCE/'protocol.json')
    settings.update(load(HERE/'protocol.json'))
    return settings


def accepted():
    for name, value in PINS.items():
        if sha(RESOURCE/name) != value:
            raise ValueError('accepted source identity:'+name)
    report = load(RESOURCE/'results/study.json')
    assert report['status'] == 'PASS' and report['counts']['posterior_oracle_weights'] == 13
    assert report['counts']['feasible_affine_policy_vectors'] == 16 and report['counts']['exact_cover_intervals'] == 49
    return report


def frontier():
    return common.module('_posterior_source_frontier', NOISY/'frontier.py')


def source_audit():
    return common.module('_posterior_source_audit', NOISY/'audit.py')


def old_payload(oracle):
    receipt = oracle['certificate']
    if receipt is None:
        shared = original.SOURCE
        source = load(shared/'results/study.json')
        receipt = next(r for r in source['prefix_certificates'] if r['grid_limit_kw'] == 4 and r['kind'] == 'causal')
        raw, pool, data = common.storage.read(shared/'results'/receipt['file'])
        import hashlib
        assert len(raw) == receipt['compressed_bytes'] and hashlib.sha256(raw).hexdigest() == receipt['compressed_sha256']
        assert hashlib.sha256(pool).hexdigest() == receipt['pool_sha256'] and digest(data) == receipt['canonical_sha256']
        result = restore(data['result'])
        assert oracle['cold_weight'] == Q(1, 2) and data['kind'] == 'causal' and data['grid_limit_kw'] == 4
        assert all(common.scalar(result, arm) == oracle['values'][arm] for arm in ARMS)
        return {'compressed_bytes': len(raw), 'pool_bytes': len(pool), 'compressed_sha256': receipt['compressed_sha256'],
            'pool_sha256': receipt['pool_sha256'], 'path': str((shared/'results'/receipt['file']).relative_to(OWNER))}
    name = receipt['file']
    if '/' in name or '..' in name or not name.startswith('weight-') or not name.endswith('.json.xz'):
        raise ValueError('old pool path')
    if receipt['origin'] not in ['FIRST_ATTEMPT_REOPENED', 'RESOURCE_SUCCESSOR_COMPUTED']:
        raise ValueError('old pool origin')
    base = NOISY if receipt['origin'] == 'FIRST_ATTEMPT_REOPENED' else RESOURCE
    raw, pool, data = common.storage.read(base/'results'/name)
    import hashlib
    if len(raw) != receipt['compressed_bytes'] or len(pool) != receipt['pool_bytes'] or hashlib.sha256(raw).hexdigest() != receipt['compressed_sha256'] or hashlib.sha256(pool).hexdigest() != receipt['pool_sha256']:
        raise ValueError('old compressed/canonical pool identity')
    assert len(raw) <= 2097152 and len(pool) <= 16777216 and data['cold_weight'] == oracle['cold_weight']
    assert data['grid_limit_kw'] == 4 and set(data) == {'grid_limit_kw', 'cold_weight', 'result'}
    result = restore(data['result'])
    assert all(common.scalar(result, arm) == oracle['values'][arm] for arm in ARMS)
    return {'compressed_bytes': len(raw), 'pool_bytes': len(pool), 'compressed_sha256': receipt['compressed_sha256'],
        'pool_sha256': receipt['pool_sha256'], 'path': str((base/'results'/name).relative_to(OWNER))}
