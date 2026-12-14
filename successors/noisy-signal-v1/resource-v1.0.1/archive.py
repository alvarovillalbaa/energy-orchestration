"""Reopen exact first-attempt pools;write only missing weights within new cap."""
import hashlib
import lzma
import record


def source(name):
    if not name.startswith('weight-') or not name.endswith('.json.xz') or '/' in name or '..' in name:
        raise ValueError('unregistered certificate path')
    old = next((r for r in record.load(record.HERE / 'parent-binding.json')['certificates'] if r['file'] == name), None)
    return old, (record.PARENT if old is not None else record.HERE) / 'results' / name


def existing(name):
    old, path = source(name)
    return old is not None


def read(name, receipt=None):
    old, path = source(name)
    raw, pool, data = record.common.storage.read(path)
    assert len(raw) <= 2097152 and len(pool) <= 16777216
    for r in [old, receipt]:
        if r is not None:
            assert len(raw) == r['compressed_bytes'] and len(pool) == r['pool_bytes']
            assert hashlib.sha256(raw).hexdigest() == r['compressed_sha256'] and hashlib.sha256(pool).hexdigest() == r['pool_sha256']
    if receipt is not None:
        assert receipt['origin'] == ('FIRST_ATTEMPT_REOPENED' if old is not None else 'RESOURCE_SUCCESSOR_COMPUTED')
    return raw, pool, data


def store(name, data, replay=False):
    old, path = source(name)
    pool = record.common.storage.encode(data)
    if len(pool) > 16777216:
        raise ValueError('16MiB interned pool cap')
    if old is not None or replay:
        raw, previous, decoded = read(name)
        if pool != previous:
            raise ValueError('full first-attempt/replay pool differs')
    else:
        raw = lzma.compress(pool, preset=6)
        if len(raw) > 2097152:
            raise ValueError('2MiB individual compressed cap')
        existing_bytes = sum(p.stat().st_size for p in path.parent.glob('weight-*.json.xz'))
        if existing_bytes + len(raw) > 4194304:
            raise ValueError('4MiB missing-weight write cap')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    return {'file': name, 'compressed_sha256': hashlib.sha256(raw).hexdigest(), 'pool_sha256': hashlib.sha256(pool).hexdigest(),
        'compressed_bytes': len(raw), 'pool_bytes': len(pool), 'complete_quarter_edge_proof_retained': True,
        'origin': 'FIRST_ATTEMPT_REOPENED' if old is not None else 'RESOURCE_SUCCESSOR_COMPUTED'}
