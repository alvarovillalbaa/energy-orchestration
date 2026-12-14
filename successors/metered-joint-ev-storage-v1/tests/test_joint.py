from fractions import Fraction as Q
import unittest

from day import bracket, infer_sessions, Session, traverse
from frontier import options, session


class TestDispatch(unittest.TestCase):
    def test_session_uses_surplus_then_preserves_enough_battery(self):
        physical = (Q(1), Q(1), Q(1))
        w = [Session(0, 2, Q("1/2"), Q(1))]
        net = [Q(-1), Q("3/2")]
        for rev in (False, True):
            self.assertFalse(traverse(net, w, Q("999/1000"), *physical, reverse=rev)[0])
            self.assertTrue(traverse(net, w, Q(1), *physical, reverse=rev)[0])
        r = bracket(net, w, physical, Q("3/2"), Q("1/2"), Q(1), 1000)
        self.assertEqual(r["attained_upper_kW"], 1)
        self.assertEqual(r["infeasible_grid_W"], 999)

    def test_surplus_and_import_plateau_take_different_slopes(self):
        o = options(Q("-1/2"), Q(2), Q("1/2"), Q(1), Q("9/10"))
        self.assertEqual([p.slope for p in o], [Q("-9/10"), Q(0), Q("-10/9")])
        self.assertEqual(o[-1].hi, 2)
        self.assertEqual(o[0].at(Q("1/2")), 0)

    def test_nonuniform_ev_placement_preserves_more_stock(self):
        # The highest stock over the full window comes from placing all EV energy
        # in the import plateau; fractional spreading uses some surplus.
        stock, ev = session([Q("-1/2"), Q(0)], Q("1/2"), Q(1), Q(0), Q("1/2"),
                            Q(1), Q(1), Q("9/10"), True)
        self.assertEqual(stock, Q("9/20"))
        self.assertEqual(ev, [0, Q("1/2")])

    def test_next_release_clips_first_window(self):
        sessions = infer_sessions(list(map(Q, (0, 1, 0, 2, 0))), 2)
        self.assertEqual(sessions, [Session(1, 3, 1, 1), Session(3, 5, 2, 2)])
