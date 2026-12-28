"""Unchanged independent semantic audit,with versioned read-only tape routing."""
import importlib.util
from pathlib import Path
import runpy
import sys
import record
import archive
sys.path.insert(0, str(record.PARENT))
if __name__ == '__main__':
    runpy.run_path(str(record.PARENT / 'audit.py'), run_name='__main__')
else:
    spec = importlib.util.spec_from_file_location('_noisy_resource_independent_audit', record.PARENT / 'audit.py')
    original = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = original
    spec.loader.exec_module(original)
    verify, validate_report = original.verify, original.validate_report
