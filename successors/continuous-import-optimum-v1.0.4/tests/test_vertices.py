from fractions import Fraction as Q
from pathlib import Path
import random
import sys
import unittest

STAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STAGE.parent / 'continuous-import-optimum-v1.0.1'))
sys.path.insert(0, str(STAGE))
import verification as v
import bindings


class DirectVertexControls(unittest.TestCase):
    def test_vertices_match_both_independent_constructions(self):
        value = bindings.module('value'); rng = random.Random(9173)
        for _ in range(160):
            pieces = []
            for _ in range(3):
                a, b = sorted(Q(rng.randrange(9), 4) for _ in range(2))
                pieces.append((a, b, Q(rng.randrange(-2, 3)), Q(rng.randrange(4))))
            future = value.envelope(pieces)
            frame = tuple(Q(rng.randrange(5), 2) for _ in range(4)); costs = v.inherited.cost_pieces(frame)
            direct = value.envelope(v.polygons(future, costs))
            self.assertEqual(direct, value.envelope(v.inherited.polygon_candidates(future, costs)))
            self.assertEqual(direct, value.envelope(v.certify.polygons(future, costs)))
            v.verify_envelope(direct, v.polygons(future, costs))

    def test_degenerate_line_point_and_lower_atom(self):
        value = bindings.module('value')
        for future in [((Q(1), Q(1), Q(0), Q(0)),),
                       ((Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0)))]:
            costs = v.inherited.cost_pieces((0, 0, 0, 0))
            self.assertEqual(value.envelope(v.polygons(future, costs)), value.envelope(future))

    def test_complete_lower_bound_domain_and_point_attainment_are_required(self):
        good = ((Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0)))
        v.verify_envelope(good, good)
        for bad, candidates in [(((Q(0), Q(2), Q(0), Q(-1)),), ((Q(0), Q(2), Q(0), Q(0)),)),
                                ((), ((Q(1), Q(1), Q(0), Q(0)),)),
                                (((Q(0), Q(2), Q(0), Q(1)),), good)]:
            with self.assertRaises(AssertionError): v.verify_envelope(bad, candidates)


if __name__ == '__main__': unittest.main()
