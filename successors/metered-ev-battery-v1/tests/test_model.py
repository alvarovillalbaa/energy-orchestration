from fractions import Fraction as Q
import unittest

from audit import required_initial, verify_dispatch, verify_optimum
from inputs import clock_schedule
from model import battery_step, dispatch, metrics, optimum


class PeakStudyTests(unittest.TestCase):
    def test_initial_energy_and_rate(self):
        for net, expected, kind in (([2, -1], 2, "energy"), ([-1, 3], 2, "rate")):
            with self.subTest(net=net):
                net = list(map(Q, net))
                result = optimum(net, Q(2), Q(1), Q(1))
                self.assertEqual(result["peak_kW"], expected)
                self.assertEqual(result["certificate"]["kind"], kind)
                verify_optimum(net, result, max(net), Q(2), Q(1), Q(1))

    def test_surplus_before_clipping_cannot_support_later_hours(self):
        net = list(map(Q, [-1, -1, 2, 2]))
        result = optimum(net, Q(1), Q(1), Q(1))
        self.assertEqual(result["peak_kW"], Q(3, 2))
        self.assertEqual(result["certificate"], {"kind": "energy", "start": 2, "end": 3, "count": 2})
        self.assertIsNone(required_initial(net, Q(3, 2) - Q(1, 1000), Q(1), Q(1), Q(1)))
        verify_optimum(net, result, Q(2), Q(1), Q(1), Q(1))

    def test_hourly_state_loss_and_daily_reset(self):
        event = [1]
        capacity, rate, eta, target = Q(2), Q(1), Q(9, 10), Q(4, 5)
        net = list(map(Q, [-1, 1, 0]))
        step = battery_step()
        action = dispatch(net, capacity, rate, eta, target, step)
        self.assertEqual(action["discharge_kWh"], [0, Q(1, 5), 0])
        self.assertEqual(action["conversion_loss_kWh"], Q(11, 90))
        verify_dispatch(net, action, metrics(net, event, action), event, capacity, rate, eta, target)
        self.assertEqual(dispatch([Q(1)], capacity, rate, eta, target, step)["discharge_kWh"], [0])

    def test_clock_keeps_each_offer_separate(self):
        ev = list(map(Q, [0, 1, 1, 0, 1, 0, 0]))
        shifted, count = clock_schedule(ev, 2, [1, 2, 4])
        self.assertEqual(count, 2)
        self.assertEqual(shifted, [0, Q(1, 2), Q(1, 2), 1, 0, Q(1, 2), Q(1, 2)])
        self.assertEqual(clock_schedule([Q(0)] * 3, 2, [1]), ([0, 0, 0], 0))


if __name__ == "__main__":
    unittest.main()
