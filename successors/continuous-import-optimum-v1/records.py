"""Deterministic rational certificate records; no optimizer imports."""

from fractions import Fraction as Q
import gzip
import hashlib
import json


def pack(value):
    if isinstance(value, Q): return {'$q': str(value)}
    if isinstance(value, dict): return {str(k): pack(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)): return [pack(v) for v in value]
    return value


def unpack(value):
    if isinstance(value, dict):
        if set(value) == {'$q'}: return Q(value['$q'])
        return {k: unpack(v) for k, v in value.items()}
    if isinstance(value, list): return [unpack(v) for v in value]
    return value


def encoded(value):
    return (json.dumps(pack(value), sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def decode(raw):
    return unpack(json.loads(raw))


def restore_result(value):
    value['layers'] = [[tuple(tuple(p) for p in function) for function in layer] if layer is not None else None
                       for layer in value['layers']]
    value['lattice'] = [[tuple(costs) for costs in layer] if layer is not None else None for layer in value['lattice']]
    for hour in value['proof']:
        if hour is None: continue
        for edge in hour:
            edge['continuous_quarters'] = [tuple(tuple(p) for p in function) for function in edge['continuous_quarters']]
            edge['lattice_quarters'] = [tuple(v) for v in edge['lattice_quarters']]
    return value


def compressed(value):
    raw = encoded(value)
    if len(raw) > 64 * 1024 ** 2: raise RuntimeError('expanded condition artifact budget exceeded')
    data = gzip.compress(raw, mtime=0)
    return raw, data


def sha(raw): return hashlib.sha256(raw).hexdigest()
