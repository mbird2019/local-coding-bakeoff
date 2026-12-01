Write a Python 3.12 module, standard library only, that defines

```
def evaluate(expr: str) -> fractions.Fraction
```

It evaluates an arithmetic expression exactly, with no floating point anywhere.

Grammar and rules:

1. Numbers are written as digits, optionally followed by a dot and more digits: `7`, `3.25`. Forms like `.5`, `5.` and `1e3` are errors. A decimal number is converted exactly (`0.1` is the fraction 1/10).
2. Binary operators `+ - * / ^`, unary `+` and `-`, and parentheses. Spaces and tabs between tokens are ignored; spaces inside a number are not allowed (`1 2` is an error).
3. Precedence, from loosest to tightest: `+ -` (left to right); `* /` (left to right); unary `+ -`; `^`. So `-2^2` is `-(2^2) = -4`. `^` is right-associative: `2^3^2` is `2^(3^2) = 512`. The right operand of `^` may itself carry a unary sign: `2^-2` is 1/4, and `2^-3^2` is `2^(-(3^2))`.
4. The exponent must evaluate to an integer value (`2^(4/2)` is fine and gives 4, `2^0.5` is an error). `0^0` is 1. A negative exponent is the reciprocal of the power.
5. Division by zero, including `0^-1`, raises `ZeroDivisionError`. Any other bad input (empty text, unbalanced parentheses, a missing operand, a stray character, a non-integer exponent) raises `ValueError`.

Your reply must contain exactly one fenced code block, tagged `python`, with the complete module. No tests, no example usage, no other fenced code blocks. Explain nothing after the block.
