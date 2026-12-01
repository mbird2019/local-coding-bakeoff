import json, os
from lib.common import final_int

KEY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "m3-marbles.key.json")))["answer"]

def check(answer, ctx=None):
    got, why = final_int(answer)
    if got is None:
        return False, why
    return (got == KEY, "correct" if got == KEY else f"wrong number ({got})")
