"""New complete pools only;old proofs remain in their canonical source paths."""
import hashlib
import lzma
import record


def path(name):
    if '/' in name or '..' in name or not name.startswith('weight-') or not name.endswith('.json.xz'):
        raise ValueError('new certificate path')
    return record.HERE/'results'/name


def written_bytes():
    return sum(p.stat().st_size for p in (record.HERE/'results').glob('weight-*.json.xz'))


def may_start(used, settings):
    if type(used) is not int or used < 0:
        raise ValueError('nonnegative resource watermark')
    return used+settings['single_compressed_pool_cap'] <= settings['new_compressed_pool_cap']


def store(name, data, settings, replay=False):
    target = path(name)
    pool = record.common.storage.encode(data)
    if len(pool) > settings['single_pool_bytes_cap']:
        raise ValueError('interned pool cap')
    if replay:
        raw, old, restored = read(name)
        if pool != old:
            raise ValueError('complete new pool replay differs')
    else:
        raw = lzma.compress(pool, preset=6)
        if len(raw) > settings['single_compressed_pool_cap'] or written_bytes()+len(raw) > settings['new_compressed_pool_cap']:
            raise ValueError('registered new-pool byte cap')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
    return {'file': name, 'compressed_bytes': len(raw), 'pool_bytes': len(pool),
        'compressed_sha256': hashlib.sha256(raw).hexdigest(), 'pool_sha256': hashlib.sha256(pool).hexdigest(),
        'complete_quarter_edge_proof_retained': True, 'origin': 'POSTERIOR_CLOSURE_COMPUTED'}


def read(name, receipt=None):
    raw, pool, data = record.common.storage.read(path(name))
    if len(raw) > 2097152 or len(pool) > 16777216:
        raise ValueError('new pool decode cap')
    if receipt is not None:
        if receipt != {'file': name, 'compressed_bytes': len(raw), 'pool_bytes': len(pool),
            'compressed_sha256': hashlib.sha256(raw).hexdigest(), 'pool_sha256': hashlib.sha256(pool).hexdigest(),
            'complete_quarter_edge_proof_retained': True, 'origin': 'POSTERIOR_CLOSURE_COMPUTED'}:
            raise ValueError('new pool external identity')
    return raw, pool, data
