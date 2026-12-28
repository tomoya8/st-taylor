import unittest

import sympy as sp

from src.app import parse_expression


class ParseExpressionTests(unittest.TestCase):
    def setUp(self):
        self.x = sp.Symbol("x")

    def test_supports_caret_exponent(self):
        expression = parse_expression("1/(x-1)^2", self.x)

        self.assertEqual(expression, 1 / (self.x - 1) ** 2)

    def test_rejects_unknown_symbols(self):
        with self.assertRaises(ValueError):
            parse_expression("x + y", self.x)

    def test_rejects_invalid_function_arguments(self):
        with self.assertRaisesRegex(ValueError, "関数の引数が正しくありません"):
            parse_expression("sin(x, x)", self.x)

    def test_rejects_large_exponents(self):
        with self.assertRaises(ValueError):
            parse_expression("x^101", self.x)

    def test_rejects_overly_long_expressions(self):
        with self.assertRaises(ValueError):
            parse_expression("x" * 201, self.x)


if __name__ == "__main__":
    unittest.main()
