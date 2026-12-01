import os
from lib.common import python_block
from lib.sandbox import run_unittests

TESTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "c1-ratelimit.tests.py")

def check(answer, ctx=None):
    code = python_block(answer)
    if code is None:
        return False, "no fenced python block"
    return run_unittests(code, TESTS)
