#!/usr/bin/env python3
"""Write the right / wrong / bad answer texts used by selftest.py for the logic and math prompts,
from their keys.  (Coding and svg texts are hand-written files.)"""
import json, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prompts")
def w(cat, pid, right, wrong, bad):
    for k, t in (("right", right), ("wrong", wrong), ("bad", bad)):
        open(os.path.join(R, cat, f"{pid}.{k}.txt"), "w").write(t + "\n")
for pid in ("p1-benches", "p2-knights", "p3-grid"):
    key = json.load(open(os.path.join(R, "logic", pid + ".key.json")))["answer"]
    wrong = json.loads(json.dumps(key))
    if isinstance(wrong, dict):
        ks = sorted(wrong)[:2]; wrong[ks[0]], wrong[ks[1]] = wrong[ks[1]], wrong[ks[0]]
    else:
        wrong[0], wrong[1] = wrong[1], wrong[0]
    w("logic", pid, "After working through the clues I get the arrangement below, and I checked every clue.\n\nFINAL: " + json.dumps(key),
      "I think it is this one.\n\nFINAL: " + json.dumps(wrong),
      "The solution is unique and every clue holds, see the table above.\nFINAL: this one: " + json.dumps(key)[:20])
for pid in ("m1-strings", "m2-frog", "m3-marbles"):
    a = json.load(open(os.path.join(R, "math", pid + ".key.json")))["answer"]
    w("math", pid, f"Counting carefully and checking a small case, the total is {a}.\n\n**FINAL: {a}**",
      f"FINAL: {a + 1}", f"The answer is about {a} (no final line given).")
