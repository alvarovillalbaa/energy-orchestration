"""Lossless shared pools for complete Bellman certificates."""

from fractions import Fraction as Q
import lzma
import bindings

records = bindings.module('records')
FORMAT = 'en03/interned-bellman-certificate/1.0.1'
MAX_COMPRESSED = 16 * 1024 ** 2


def encode(data):
    if data.get('status') == 'error':
        return records.encoded({'format': FORMAT + '/error', 'data': data})
    rationals, denominators, pieces, functions, grids = [], [], [], [], []
    qi, di, si, fi, gi = {}, {}, {}, {}, {}
    def rational(x):
        x = Q(x)
        if x not in qi:
            if x.denominator not in di:
                di[x.denominator] = len(denominators); denominators.append(str(x.denominator))
            qi[x] = len(rationals); rationals.append((str(x.numerator), di[x.denominator]))
        return qi[x]
    def piece(values):
        key = tuple(rational(x) for x in values)
        if key not in si: si[key] = len(pieces); pieces.append(key)
        return si[key]
    def function(values):
        key = tuple(piece(p) for p in values)
        if key not in fi: fi[key] = len(functions); functions.append(key)
        return fi[key]
    def grid(values):
        key = tuple(None if x is None else rational(x) for x in values)
        if key not in gi: gi[key] = len(grids); grids.append(key)
        return gi[key]
    result = data['result']
    layers = [[function(f) for f in layer] for layer in result['layers']]
    lattice = [[grid(f) for f in layer] for layer in result['lattice']]
    proof = [[{'edge_id': e['edge_id'], 'continuous_quarters': [function(f) for f in e['continuous_quarters']],
               'lattice_quarters': [grid(f) for f in e['lattice_quarters']]} for e in hour] for hour in result['proof']]
    outer = {k: v for k, v in data.items() if k != 'result'}
    outer['result'] = {k: v for k, v in result.items() if k not in ('layers', 'lattice', 'proof')}
    return records.encoded({'format': FORMAT, 'rationals': rationals, 'denominators': denominators, 'pieces': pieces,
                            'functions': functions, 'grids': grids, 'layers': layers,
                            'lattice': lattice, 'proof': proof, 'data': outer})


def decode(raw):
    pooled = records.decode(raw)
    if pooled['format'] == FORMAT + '/error': return pooled['data']
    if pooled['format'] != FORMAT: raise ValueError('unsupported certificate pool format')
    def lookup(values, index):
        if type(index) is not int or not 0 <= index < len(values): raise ValueError('invalid pool reference')
        return values[index]
    denominators = [int(s) for s in pooled['denominators']]
    if any(d <= 0 for d in denominators): raise ValueError('nonpositive rational denominator')
    numbers = [Q(int(n), lookup(denominators, d)) for n, d in pooled['rationals']]
    pieces = [tuple(lookup(numbers, i) for i in values) for values in pooled['pieces']]
    if any(len(piece) != 4 for piece in pieces): raise ValueError('invalid affine piece')
    functions = [tuple(lookup(pieces, i) for i in values) for values in pooled['functions']]
    grids = [tuple(None if i is None else lookup(numbers, i) for i in values) for values in pooled['grids']]
    if any(len(grid) != 9 for grid in grids): raise ValueError('invalid lattice table')
    data = pooled['data']; result = data['result']
    result['layers'] = [[lookup(functions, i) for i in layer] for layer in pooled['layers']]
    result['lattice'] = [[lookup(grids, i) for i in layer] for layer in pooled['lattice']]
    result['proof'] = [[{'edge_id': e['edge_id'], 'continuous_quarters': [lookup(functions, i) for i in e['continuous_quarters']],
                        'lattice_quarters': [lookup(grids, i) for i in e['lattice_quarters']]} for e in hour] for hour in pooled['proof']]
    return data


def compressed(data):
    canonical = records.encoded(data)
    pooled = encode(data)
    if max(len(canonical), len(pooled)) > 64 * 1024 ** 2: raise RuntimeError('expanded condition artifact budget exceeded')
    return canonical, pooled, lzma.compress(pooled, preset=6)


def read(path):
    if path.stat().st_size > MAX_COMPRESSED: raise ValueError('compressed artifact budget exceeded')
    raw = path.read_bytes()
    decoder = lzma.LZMADecompressor(memlimit=64 * 1024 ** 2)
    pooled = decoder.decompress(raw, max_length=64 * 1024 ** 2 + 1)
    if len(pooled) > 64 * 1024 ** 2 or not decoder.eof or decoder.unused_data:
        raise ValueError('expanded or trailing-data artifact bound failed')
    return raw, pooled, decode(pooled)
