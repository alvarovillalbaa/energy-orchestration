"""Explicit immutable module reuse; no source copy or parent modification."""

import hashlib
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER / 'successors/continuous-import-optimum-v1'
PINS = {'value.py': 'f4b225b88936629f0f14384bbefc4948fa49d41c6fa4ad116bee29b29de88799',
        'optimizer.py': '876ada6b1d7e700f484fccf45d30e2db1dfab82bbfe246b06d3cd9c5f24335e9',
        'checker.py': 'c27c2cc180b252543ad6d3f0e70f102d76c25fd46bd82ffc771bd121ac1a83ea',
        'inputs.py': 'bd6074a9b621d3b1e8c39910a109a34ef22b22181fd0baa4c6dddfa2434ce7bc',
        'records.py': 'ea8bc3f29a6fe3205fb84240d13d684ed4c988063a61388744f48e6c3d125cd8',
        'freeze.json': '782a87b3aaef27852dd37ae4de4bb5029958acf5b8d5740b9d7ae5d8620a6490'}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def module(name):
    filename = name + '.py'
    if filename not in PINS or sha(PARENT / filename) != PINS[filename]: raise ValueError('unregistered parent module')
    alias = name if name in ('value', 'inputs', 'records') else '_en03_v1_' + name
    if alias in sys.modules:
        loaded = sys.modules[alias]
        if Path(loaded.__file__).resolve() != PARENT / filename: raise ValueError('foreign module name collision')
        return loaded
    if name == 'optimizer': module('value')
    spec = importlib.util.spec_from_file_location(alias, PARENT / filename)
    result = importlib.util.module_from_spec(spec); sys.modules[alias] = result; spec.loader.exec_module(result)
    return result
