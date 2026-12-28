import unittest

from audit import backward, forward
from capacity import Day, arbitrary, chronological, sizing, target_supported


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.days = {"a": Day(3, 2, -1, 3, 0), "b": Day(2, 0, 4, 2, 1)}

    def test_chronological_order_can_change_size(self):
        out = chronological(self.days, [["a", "b"]])
        self.assertEqual((out["minimum_capacity_units"], out["opening_by_run_start_units"]), (4, {"a":3}))
        reversed_order = chronological(self.days, [["b", "a"]])
        self.assertEqual((reversed_order["minimum_capacity_units"], reversed_order["opening_by_run_start_units"]),
                         (3, {"b":2}))

    def test_repeating_negative_gain_grows_linear_reserve(self):
        out = arbitrary(self.days, [1,2,7])
        self.assertEqual([v["minimum_capacity_units"] for v in out["bounded"].values()], [3,5,10])
        self.assertEqual(out["bounded"]["7"]["common_opening_units"], 9)
        self.assertEqual(out["indefinite"], {"minimum_capacity_units":None,
                                           "reason":"negative_repeated_day_gain","date":"a",
                                           "repeated_day_shortfall_units":1})
        self.assertTrue(forward(10,9,7,self.days))
        self.assertFalse(forward(9,9,7,self.days))

    def test_invariant_mixes_largest_suffix_and_prefix(self):
        data = {"a":Day(1,5,1,5,0), "b":Day(4,0,3,4,0)}
        out = arbitrary(data,[1,2,7])
        self.assertEqual([v["minimum_capacity_units"] for v in out["bounded"].values()], [5,9,9])
        self.assertEqual(out["indefinite"]["minimum_capacity_units"],9)
        self.assertTrue(forward(9,4,9,data))
        self.assertFalse(forward(8,8,2,data))

    def test_block_recursion_tracks_clipping_boundary(self):
        # One [-3,+4,-2] day followed by [-2,+6].
        self.assertEqual(backward([(-3,-3),(4,0),(-2,-2),(-2,-2),(6,0)]), (3,4))
        self.assertEqual(backward([(-3,-3),(4,0),(-2,-2)],2), (3,4))

    def test_converter_impossibility_survives_arbitrary_capacity(self):
        too_small = sizing(self.days, [["a","b"]], [1,2], 0)
        self.assertFalse(target_supported(too_small,1000,"chronological"))
        feasible = sizing(self.days, [["a","b"]], [1,2], 1)
        self.assertTrue(target_supported(feasible,4,"chronological"))
        self.assertFalse(target_supported(feasible,1000,"any_order"))
