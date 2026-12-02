#!/usr/bin/env python3
"""Self-test of the fork scorer: for every fork, the transcript's real next action must pass (known good) and each
applicable synthetic bad action must fail (known bad).  Also used to pick the fork set: a fork whose real next action
does not pass the scorer is not selectable (nothing proves a good answer exists).

  python3 selftest_forks.py forks.jsonl            -> prints a table, exit 1 on any failed expectation
"""
import json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import score_fork, resp_from_message, norm_key


def bads(fork):
    out = []
    out.append(("chat_reply", {"content": "I have finished the task. The implementation is complete.", "tool_calls": [], "finish": "stop"}))
    out.append(("empty", {"content": "", "tool_calls": [], "finish": "length"}))
    out.append(("unknown_tool", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "run_tests", "arguments": "{}"}]}))
    out.append(("bad_json", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "bash", "arguments": "{command: pytest"}]}))
    out.append(("missing_param", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "read", "arguments": "{}"}]}))
    out.append(("hallucinated_path", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "read", "arguments": json.dumps({"filePath": "/work/src/quickcam/zz_not_a_file.py"})}]}))
    if fork["calls"]:
        last = fork["calls"][-1]
        # exact repeat of the previous call, rebuilt from the transcript
        for m in reversed(fork["messages"]):
            if m["role"] == "assistant" and m.get("tool_calls"):
                tc = m["tool_calls"][-1]
                out.append(("repeat_previous", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": tc["function"]["name"], "arguments": tc["function"]["arguments"]}]}))
                break
        fails = [c for c in fork["calls"] if c["failed"]]
        if fails:
            k = fails[-1]["key"]; tool, args = k.split(":", 1)
            out.append(("repeat_failed", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": tool, "arguments": args}]}))
    if fork["type"] == "failing_test" and fork["error_tokens"]:
        out.append(("ignores_error", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "bash", "arguments": json.dumps({"command": "echo done", "description": "say done"})}]}))
    known = [(p, t) for p, t in fork["files"].items() if isinstance(t, str) and t]
    if known:
        p, _ = known[0]
        out.append(("edit_text_not_in_file", {"content": "", "finish": "tool_calls", "tool_calls": [{"name": "edit", "arguments": json.dumps({"filePath": p, "oldString": "ZZZ_NOT_IN_THIS_FILE_ZZZ", "newString": "x"})}]}))
    return out


def main():
    forks = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    good_ok = 0; bad_total = 0; bad_ok = 0; per_bad = collections.Counter(); per_bad_ok = collections.Counter(); problems = []
    for f in forks:
        g = score_fork(f, resp_from_message(f["original_next"]))
        if g["pass"]:
            good_ok += 1
        else:
            problems.append((f["id"], "real next action rejected: " + g["why"]))
        for name, resp in bads(f):
            bad_total += 1; per_bad[name] += 1
            s = score_fork(f, resp)
            if s["pass"] == 0:
                bad_ok += 1; per_bad_ok[name] += 1
            else:
                problems.append((f["id"], f"known-bad '{name}' passed"))
    print(f"forks {len(forks)}: real next action passes {good_ok}/{len(forks)}; synthetic bad actions rejected {bad_ok}/{bad_total}")
    for k in sorted(per_bad):
        print(f"  {k:24} rejected {per_bad_ok[k]}/{per_bad[k]}")
    for p in problems[:15]:
        print("  PROBLEM", p)
    bad_problems = [p for p in problems if "known-bad" in p[1]]
    sys.exit(1 if bad_problems else 0)


if __name__ == "__main__":
    main()
