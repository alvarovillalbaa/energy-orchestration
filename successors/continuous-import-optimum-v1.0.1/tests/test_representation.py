from fractions import Fraction as Q
import gzip
from pathlib import Path
import random
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import bindings
import certify
import storage


class RepresentationControls(unittest.TestCase):
    def test_both_retained_payloads_have_exact_round_trip(self):
        for index in (0, 1):
            raw = gzip.decompress((bindings.PARENT / f'results/condition-{index}.json.gz').read_bytes())
            data = storage.records.decode(raw)
            pooled = storage.encode(data)
            self.assertEqual(storage.records.encoded(storage.decode(pooled)), raw)

    def test_denominator_pool_is_positive(self):
        data = {'status': 'error', 'error': {'reason': 'manufactured'}}
        self.assertEqual(storage.decode(storage.encode(data)), data)

    def test_invalid_pool_reference_is_rejected(self):
        pooled = {'format': storage.FORMAT, 'denominators': ['1'], 'rationals': [['1', -1]],
                  'pieces': [], 'functions': [], 'grids': [], 'layers': [], 'lattice': [], 'proof': [], 'data': {'result': {}}}
        with self.assertRaises(ValueError): storage.decode(storage.records.encoded(pooled))

    def test_nonpositive_denominator_is_rejected(self):
        pooled = {'format': storage.FORMAT, 'denominators': ['0'], 'rationals': [],
                  'pieces': [], 'functions': [], 'grids': [], 'layers': [], 'lattice': [], 'proof': [], 'data': {'result': {}}}
        with self.assertRaises(ValueError): storage.decode(storage.records.encoded(pooled))

    def test_clipped_polygons_match_independent_line_intersections(self):
        value = bindings.module('value')
        rng = random.Random(9173)
        for _ in range(80):
            pieces = []
            for _ in range(3):
                lo, hi = sorted(Q(rng.randrange(9), 4) for _ in range(2))
                pieces.append((lo, hi, Q(rng.randrange(-2, 3)), Q(rng.randrange(4))))
            future = value.envelope(pieces)
            frame = tuple(Q(rng.randrange(5), 2) for _ in range(4))
            costs = certify.inherited.cost_pieces(frame)
            old = value.envelope(certify.inherited.polygon_candidates(future, costs))
            new = value.envelope(certify.polygons(future, costs))
            self.assertEqual(new, old)
            certify.verify_envelope(new, certify.polygons(future, costs))

    def test_indexed_envelope_check_keeps_point_and_interval_obligations(self):
        good = ((Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0)))
        certify.verify_envelope(good, good)
        for bad, candidates in [(((Q(0), Q(2), Q(0), Q(-1)),), ((Q(0), Q(2), Q(0), Q(0)),)),
                                ((), ((Q(1), Q(1), Q(0), Q(0)),)),
                                (((Q(0), Q(2), Q(0), Q(1)),), good)]:
            with self.assertRaises(AssertionError): certify.verify_envelope(bad, candidates)

    def test_clipping_retains_degenerate_line_and_point(self):
        value = bindings.module('value')
        for future in [((Q(1), Q(1), Q(0), Q(0)),),
                       ((Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0)))]:
            costs = certify.inherited.cost_pieces((0, 0, 0, 0))
            self.assertEqual(value.envelope(certify.polygons(future, costs)), value.envelope(future))

    def test_all_primary_source_pins_match(self):
        for filename, expected in bindings.PINS.items():
            self.assertEqual(bindings.sha(bindings.PARENT / filename), expected)


if __name__ == '__main__': unittest.main()
