from fractions import Fraction
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_debit import check_frontier, finite_certificate, forward, repeat_certificate
from carry import Stock
from debit import finite, finite_limit, repeatable, repeated_limit


class MidnightDebitTests(unittest.TestCase):
    def setUp(self):
        self.stock = {"a": Stock(0, 6, 2), "b": Stock(1, 10, 0), "c": Stock(5, 10, 1)}

    def test_multiple_midnights_and_lattice(self):
        run = [list(self.stock)]
        self.assertEqual(finite_limit(self.stock, run), {
            "max_debit_units": 0, "limiting_rate_units": Fraction(1, 2),
            "binding": {"earlier": "a", "later": "c", "midnight_links": 2},
        })
        self.assertTrue(forward(run[0], self.stock, 10, Fraction(1, 2)))
        for debit in range(11):
            self.assertEqual(finite(self.stock, run, debit), finite_certificate(self.stock, run, 10, debit))

    def test_no_debit_across_an_excluded_day(self):
        runs = [["a", "b"], ["c"]]
        self.assertEqual(finite_limit(self.stock, runs)["max_debit_units"], 5)
        status, reserves = finite(self.stock, runs, 5)
        self.assertTrue(status["feasible"])
        self.assertEqual(reserves, {"a": (4, 6), "b": (1, 0), "c": (5, 0)})

    def test_repeated_recharge_and_handoff_are_independent(self):
        self.assertEqual(repeated_limit(self.stock)["binding"], "recharge")
        for debit in range(11):
            self.assertEqual(repeatable(self.stock, debit), repeat_certificate(self.stock, 10, debit))
        other = {"a": Stock(1, 9, 4), "b": Stock(8, 10, 5)}
        self.assertEqual(repeated_limit(other), {"max_debit_units": 1, "handoff_margin_units": 1,
                                                "recharge_margin_units": 4, "binding": "handoff"})
        self.assertTrue(repeatable(other, 1)[0]["feasible"])
        self.assertFalse(repeatable(other, 2)[0]["feasible"])

    def test_audit_rejects_wrong_frontier(self):
        runs = [list(self.stock)]
        real = finite_limit(self.stock, runs) | {"max_debit_Wh": 0}
        check_frontier(real, "chronological", self.stock, runs, 10, 1)
        with self.assertRaisesRegex(ValueError, "adjacent lattice"):
            check_frontier(real | {"max_debit_units": 1, "max_debit_Wh": 1},
                           "chronological", self.stock, runs, 10, 1)
