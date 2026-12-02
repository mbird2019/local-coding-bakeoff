"""Step 2: stop a candidate early when it can no longer catch the current pick. A plain bound, no statistics.

A candidate with `passes` so far (rubric cells not yet graded count as passes: the optimistic side, so we never stop a
candidate that might still tie) and `left` prompts still to run, against a pick that finishes on `pick_total`:
stop when passes + left < pick_total, i.e. even winning every remaining prompt leaves it behind.
Ties are not stopped: ties go to the forks and the minutes (PRUNED.md).
"""


def should_stop(passes, left, pick_total):
    return passes + left < pick_total


def decide(order, results, pick_results):
    """order: prompt ids in run order. results/pick_results: {prompt: 1|0|None} (None = ungraded rubric cell).
    Returns (stop: bool, after_prompt, reason). pick_results must hold every prompt in `order`."""
    pick_total = sum(1 for p in order if pick_results.get(p) in (1, None))
    got = 0
    for i, p in enumerate(order):
        if p not in results:
            break
        got += 1 if results[p] in (1, None) else 0
        left = len(order) - i - 1
        if should_stop(got, left, pick_total):
            return True, p, f"{got} passes after {i + 1} prompts + {left} left < pick's {pick_total}"
    return False, None, "within reach"
