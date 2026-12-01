import unittest
from fractions import Fraction as F
from solution import evaluate

class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(evaluate("1+2*3"), 7)
        self.assertEqual(evaluate("(1+2)*3"), 9)
        self.assertEqual(evaluate(" 10 / 4 "), F(5, 2))
        self.assertEqual(evaluate("\t2\t+\t2"), 4)

    def test_left_assoc(self):
        self.assertEqual(evaluate("10-3-2"), 5)
        self.assertEqual(evaluate("100/10/5"), 2)
        self.assertEqual(evaluate("2-3+4"), 3)

    def test_exact_decimals(self):
        r = evaluate("0.1+0.2")
        self.assertIsInstance(r, F)
        self.assertEqual(r, F(3, 10))
        self.assertEqual(evaluate("3.25*4"), 13)

    def test_unary_vs_power(self):
        self.assertEqual(evaluate("-2^2"), -4)
        self.assertEqual(evaluate("(-2)^2"), 4)
        self.assertEqual(evaluate("2*-3"), -6)
        self.assertEqual(evaluate("--3"), 3)
        self.assertEqual(evaluate("+-3"), -3)
        self.assertEqual(evaluate("-2*3^2"), -18)

    def test_power_right_assoc_and_neg_exponent(self):
        self.assertEqual(evaluate("2^3^2"), 512)
        self.assertEqual(evaluate("2^-2"), F(1, 4))
        self.assertEqual(evaluate("2^-3^2"), F(1, 512))
        self.assertEqual(evaluate("(2/3)^-2"), F(9, 4))
        self.assertEqual(evaluate("0^0"), 1)

    def test_integer_valued_exponent(self):
        self.assertEqual(evaluate("2^(4/2)"), 4)
        self.assertEqual(evaluate("2^(1/2+1/2)"), 2)
        with self.assertRaises(ValueError):
            evaluate("2^0.5")
        with self.assertRaises(ValueError):
            evaluate("4^(1/2)")

    def test_return_type(self):
        self.assertIsInstance(evaluate("6/3"), F)
        self.assertEqual(evaluate("6/3"), F(2))

    def test_zero_division(self):
        for e in ("1/0", "1/(2-2)", "0^-1", "3/(1-1)^2"):
            with self.assertRaises(ZeroDivisionError, msg=e):
                evaluate(e)

    def test_value_errors(self):
        for e in ("", "   ", "(", ")", "(1", "1)", "1+", "*2", "2 3", "1 2", "1..2", ".5", "5.", "1e3", "2**3", "abc", "1+a", "()", "2^", "1 + * 2", "3 $ 4", "1_0"):
            with self.assertRaises(ValueError, msg=repr(e)):
                evaluate(e)

    def test_zero_division_is_not_value_error_confusion(self):
        try:
            evaluate("1/0")
        except ValueError:
            self.fail("ZeroDivisionError expected")
        except ZeroDivisionError:
            pass

    def test_long_expression(self):
        self.assertEqual(evaluate("+".join(["1"] * 500)), 500)
        self.assertEqual(evaluate("(" * 50 + "7" + ")" * 50), 7)

if __name__ == "__main__":
    unittest.main()
