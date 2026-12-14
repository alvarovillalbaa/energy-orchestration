"""Complete interned Bellman tapes;bound pool bytes without full JSON expansion."""
import hashlib
import lzma
import record


def store(name, data, replay=False):
    pool = record.common.storage.encode(data)
    if len(pool) > 16777216:
        raise ValueError('16MiB interned pool cap')
    path = record.HERE / 'results' / name
    if replay:
        raw, old, decoded = read(name)
        if old != pool:
            raise ValueError('complete Bellman pool replay')
    else:
        raw = lzma.compress(pool, preset=6)
        if len(raw) > 2097152:
            raise ValueError('2MiB per-certificate compressed cap')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    return {'file': name, 'compressed_sha256': hashlib.sha256(raw).hexdigest(), 'pool_sha256': hashlib.sha256(pool).hexdigest(),
        'compressed_bytes': len(raw), 'pool_bytes': len(pool), 'complete_quarter_edge_proof_retained': True}


def read(name, receipt=None):
    if not name.startswith('weight-') or not name.endswith('.json.xz') or '/' in name or '..' in name:
        raise ValueError('unregistered certificate path')
    raw, pool, data = record.common.storage.read(record.HERE / 'results' / name)
    if len(raw) > 2097152 or len(pool) > 16777216:
        raise ValueError('certificate bound')
    if receipt is not None:
        if len(raw) != receipt['compressed_bytes'] or len(pool) != receipt['pool_bytes'] or hashlib.sha256(raw).hexdigest() != receipt['compressed_sha256'] or hashlib.sha256(pool).hexdigest() != receipt['pool_sha256']:
            raise ValueError('certificate identity')
    return raw, pool, data
