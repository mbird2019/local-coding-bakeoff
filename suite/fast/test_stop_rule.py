import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stop_rule import should_stop, decide
order = ["a", "b", "c", "d", "e"]
pick = dict(a=1, b=1, c=1, d=1, e=1)
assert should_stop(0, 4, 5) and not should_stop(0, 5, 5) and not should_stop(3, 2, 5)
# against a 5/5 pick one miss means the candidate can at best tie only if it passes all that is left: 0+4 < 5 -> stop at once
assert decide(order, dict(a=0), pick) == (True, "a", "0 passes after 1 prompts + 4 left < pick's 5")
# against a 3/5 pick a first miss is survivable: 0+4 >= 3; a second: 0+3 >= 3; a third: 0+2 < 3 -> stop at c
pick3 = dict(a=1, b=1, c=1, d=0, e=0)
assert decide(order, dict(a=0, b=0, c=0), pick3) == (True, "c", "0 passes after 3 prompts + 2 left < pick's 3")
assert decide(order, dict(a=0, b=0), pick3)[0] is False
# ungraded rubric cells (None) count as passes, so a candidate is never stopped on cells nobody has graded
assert decide(order, dict(a=None, b=None), pick)[0] is False
# a clear winner is never stopped
assert decide(order, dict(a=1, b=1, c=1, d=1, e=1), pick)[0] is False
print("stop_rule tests ok")
