"""Versioned resource correction;original source and failed attempt stay frozen."""
import importlib.util
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
spec = importlib.util.spec_from_file_location('_noisy_original_record', PARENT / 'record.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
sys.path.insert(0, str(HERE))
VERSION = 'en03/noisy-signal/1.0.1'
OWNER, ROOT, SOURCE = original.OWNER, original.ROOT, original.SOURCE
ARMS, BRANCHES = original.ARMS, original.BRANCHES
common = original.common
sha, load, encoded, digest, write = original.sha, original.load, original.encoded, original.digest, original.write
parent_module, lead, compact, restore, line = original.parent_module, original.lead, original.compact, original.restore, original.line


def checked(pin):
    original.checked('8382213f2618c977bbd34f2b4e47b063e30b4c4eb87e5fd0de59f678e10eba41')
    if sha(HERE / 'freeze.json') != pin:
        raise ValueError('external resource freeze')
    common.check_files(HERE, load(HERE / 'freeze.json')['files_sha256'])
    b = load(HERE / 'parent-binding.json')
    assert sha(OWNER / b['failed_execution']['path']) == b['failed_execution']['sha256']
    for row in b['certificates']:
        assert sha(PARENT / 'results' / row['file']) == row['compressed_sha256']
    return load(HERE / 'protocol.json')
