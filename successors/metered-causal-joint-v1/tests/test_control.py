from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

from control import Active, forecast, plan, profile, rollout, settle


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metered-joint-ev-storage-v1"))
try:
    from day import Session
    from frontier import session
finally:
    sys.path.pop(0)


class ControlTest(unittest.TestCase):
    physical = Q(2), Q(1), Q("0.9")
    grid = Q("0.001")

    def test_active_window_search_preserves_service_and_minimizes_forecast_cap(self):
        active = Active(2, Q(1), Q(1))
        v = list(map(Q, (0, 2)))
        result = plan(v, [Q(0)] * 2, active, Q(0), Q(0), self.physical, self.grid, session)
        fixed = plan(v, [Q(1, 2)] * 2, None, Q(0), Q(0), self.physical, self.grid, session)
        self.assertEqual(result, (Q(2), Q(1)))
        self.assertEqual(fixed, (Q(5, 2), Q(1, 2)))

    def test_planning_respects_accrued_peak_and_nonzero_stock(self):
        v = [Q(2)]
        result = plan(v, [Q(0)], None, Q(1), Q(0), self.physical, self.grid, session)
        self.assertEqual(result, (Q("1.1"), 0))
        result = plan(v, [Q(0)], None, Q(1), Q("1.2755"), self.physical, self.grid, session)
        self.assertEqual(result, (Q("1.276"), 0))

    def test_scheduled_power_uses_only_same_sign_protective_clips(self):
        net, estimated, stock, cap = map(Q, (2, -1, 1, 1))
        a = settle(net, estimated, stock, cap, self.physical, "scheduled")
        b = settle(net, estimated, stock, cap, self.physical, "tracking")
        self.assertEqual(a, (Q(0), Q(0), Q(1), Q(2)))
        self.assertEqual(b, (Q(0), Q("0.9"), Q(0), Q("1.1")))

    def test_forecast_fallback_and_median(self):
        self.assertEqual(forecast(None, [Q(2), Q(1)], 4), [Q(1)] * 2)
        known = profile([[Q(1), Q(3)], [Q(4), Q(2)]])
        self.assertEqual(forecast(known, [Q(5)], 2), [Q(5, 2)])

    def test_future_releases_and_realized_meter_do_not_change_first_command(self):
        release = Session(0, 2, Q(1), Q(1))
        same = {0: release}
        future = {0: release, 2: Session(2, 3, Q(1, 2), Q(1))}
        estimates = [[Q(0), Q(2), Q(3)], [Q(2), Q(3)], [Q(3)]]
        one = rollout([Q(1), Q(2), Q(3)], same, estimates, [], self.physical,
                      self.grid, session, True, "tracking")
        two = rollout([Q(3), Q(2), Q(1)], future, estimates, [], self.physical,
                      self.grid, session, True, "tracking")
        for field in ("ev_kWh", "cap_kW"):
            self.assertEqual(one["hours"][0][field], two["hours"][0][field])
