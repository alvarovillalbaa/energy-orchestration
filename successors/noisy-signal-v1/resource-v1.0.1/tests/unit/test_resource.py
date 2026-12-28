import importlib.util
from pathlib import Path
import sys
import unittest
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import record
import archive
sys.path.insert(0, str(record.PARENT))
spec = importlib.util.spec_from_file_location('_noisy_original_controls', record.PARENT / 'tests/unit/test_information.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
InformationTests = original.InformationTests


class ResourceTests(unittest.TestCase):
    def test_first_attempt_pools_pinned(self):
        b = record.load(HERE / 'parent-binding.json')
        self.assertEqual(len(b['certificates']), 10)
        for r in b['certificates']:
            self.assertEqual(record.sha(record.PARENT / 'results' / r['file']), r['compressed_sha256'])

    def test_scientific_rules_unchanged(self):
        old, new = record.load(record.PARENT / 'protocol.json'), record.load(HERE / 'protocol.json')
        for key in ['reliabilities','maximum_new_oracle_weights','battery_domains','grid_limits_kw','channel','hard_support','posterior_value','discovery']:
            self.assertEqual(old[key],new[key])


if __name__=='__main__': unittest.main()
