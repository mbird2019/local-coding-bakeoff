import json, os
from lib.common import final_json

KEY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p2-knights.key.json")))["answer"]

def check(answer, ctx=None):
    got, why = final_json(answer)
    if got is None:
        return False, why
    return (got == KEY, "matches the unique solution" if got == KEY else "differs from the unique solution")
