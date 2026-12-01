#!/usr/bin/env python3
"""Write the three math prompts and their keys.  Every key is found by brute force
and cross-checked by a second, independent method (a DP or a closed form)."""
import itertools, json, os
from fractions import Fraction
from functools import lru_cache
from math import comb

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prompts", "math")
CONTRACT = ("\n\nWork it out however you like, and check your result on a smaller case or by a second method. "
            "Your reply must END with one line in exactly this form (the line is read by a program): "
            "`FINAL: <integer>`, for example `FINAL: 1234`. Write the integer in plain digits, no commas, no units.\n")

# m1: 6-digit strings over {1,2,3,4}, neighbours differ, digit sum divisible by 3
n1 = sum(1 for d in itertools.product([1, 2, 3, 4], repeat=6)
         if all(d[i] != d[i + 1] for i in range(5)) and sum(d) % 3 == 0)
dp = {(d, d % 3): 1 for d in [1, 2, 3, 4]}
for _ in range(5):
    nd = {}
    for (last, r), c in dp.items():
        for d in [1, 2, 3, 4]:
            if d != last:
                nd[(d, (r + d) % 3)] = nd.get((d, (r + d) % 3), 0) + c
    dp = nd
assert n1 == sum(c for (l, r), c in dp.items() if r == 0)
m1 = ("Let S be the set of all 6-digit strings made only of the digits 1, 2, 3 and 4 (digits may repeat, "
      "and no digit is 0) such that\n\n1. no two neighbouring digits are equal, and\n2. the sum of the six digits is divisible by 3.\n\n"
      "How many strings are in S?" + CONTRACT)

# m2: frog on a number line (explicit recursion vs memoised DP)
def frog(target, forbidden, maxrun):
    def rec(pos, run3):
        if pos == target:
            return 1
        t = 0
        for j in (1, 2, 3):
            q = pos + j
            if q > target or q in forbidden:
                continue
            r = run3 + 1 if j == 3 else 0
            if r > maxrun:
                continue
            t += rec(q, r)
        return t
    return rec(0, 0)
n2 = frog(20, {7, 13}, 1)

@lru_cache(None)
def f(pos, run):
    if pos == 20:
        return 1
    return sum(f(pos + j, (run + 1) if j == 3 else 0) for j in (1, 2, 3)
               if pos + j <= 20 and pos + j not in (7, 13) and ((run + 1) if j == 3 else 0) <= 1)
assert f(0, 0) == n2
m2 = ("A frog starts on cell 0 of a row of cells numbered 0, 1, 2, ... and wants to reach cell 20 exactly. "
      "Each jump moves it forward by 1, 2 or 3 cells. Two rules apply:\n\n"
      "1. It may never land on cell 7 or on cell 13 (they are flooded).\n"
      "2. It may never make two jumps of length 3 in a row.\n\n"
      "Different sequences of jump lengths count as different routes. How many routes are there from cell 0 to cell 20?" + CONTRACT)

# m3: bag probability, reduced fraction, answer p+q (closed form vs enumeration)
R, B, G, k = 5, 4, 3, 4
tot = comb(R + B + G, k)
fav = sum(comb(R, r) * comb(B, b) * comb(G, g) for r in range(1, R + 1) for b in range(1, B + 1) for g in range(1, G + 1) if r + b + g == k)
cells = ["R"] * R + ["B"] * B + ["G"] * G
bf = sum(1 for c in itertools.combinations(range(len(cells)), k) if {cells[i] for i in c} == {"R", "B", "G"})
assert bf == fav and tot == len(list(itertools.combinations(range(len(cells)), k)))
fr = Fraction(fav, tot)
n3 = fr.numerator + fr.denominator
m3 = ("A bag holds 5 red, 4 blue and 3 green marbles, identical except for colour. "
      "Four marbles are drawn at random from the bag without replacement.\n\n"
      "The probability that all three colours appear among the four marbles drawn is a fraction p/q in lowest terms. "
      "What is p + q?" + CONTRACT)

os.makedirs(OUT, exist_ok=True)
for name, text, ans in (("m1-strings", m1, n1), ("m2-frog", m2, n2), ("m3-marbles", m3, n3)):
    open(os.path.join(OUT, name + ".md"), "w").write(text)
    json.dump({"answer": ans}, open(os.path.join(OUT, name + ".key.json"), "w"))
print(n1, n2, fr, n3)
