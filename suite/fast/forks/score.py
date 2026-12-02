#!/usr/bin/env python3
"""Script scorer for one fork: is the model's next action a sound move from this frozen point?

score_fork(fork, resp) -> dict(pass, acts, valid, grounded, no_loop, addresses, why)
  resp = {"content": str, "tool_calls": [{"name": str, "arguments": str (JSON)}], "finish": str}

Checks (all by script, no model):
  acts       it called a tool (a chat reply or an empty/cut-off answer is the usual small-model failure)
  valid      tool name exists in opencode's set, arguments parse, required parameters present with the right type
  grounded   paths it names exist in the run's file tree or were seen in the transcript; an edit's oldString occurs once
             in the file as last read (when the file's text is known)
  no_loop    not an exact repeat of the previous call, or of an earlier call that had failed
  addresses  failing_test forks only: the call mentions a file, test or identifier named in the failing output
pass = acts and valid and grounded and no_loop and (addresses for failing_test).
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
_REQ = json.load(open(os.path.join(HERE, "opencode_request.json")))
TOOLS = {t["function"]["name"]: t["function"]["parameters"] for t in _REQ["tools"]}
TYPE_OK = {"string": lambda v: isinstance(v, str), "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
           "integer": lambda v: isinstance(v, int) and not isinstance(v, bool), "boolean": lambda v: isinstance(v, bool),
           "array": lambda v: isinstance(v, list), "object": lambda v: isinstance(v, dict)}


def norm_key(tool, a):
    if tool == "bash" and isinstance(a.get("command"), str):
        a = {"command": " ".join(a["command"].split()), "workdir": a.get("workdir")}
    return tool + ":" + json.dumps(a, sort_keys=True, ensure_ascii=False)


def _dirs(tree):
    d = {"/work"}
    for p in tree:
        q = os.path.dirname(p)
        while q.startswith("/work") and q not in d:
            d.add(q); q = os.path.dirname(q)
    return d


def check_valid(name, args):
    if name not in TOOLS:
        return f"unknown tool {name!r}"
    sch = TOOLS[name]
    if not isinstance(args, dict):
        return "arguments are not an object"
    for r in sch.get("required", []):
        if r not in args:
            return f"{name}: missing required {r}"
    for k, v in args.items():
        spec = sch.get("properties", {}).get(k)
        if spec and spec.get("type") in TYPE_OK and not TYPE_OK[spec["type"]](v):
            return f"{name}: {k} should be {spec['type']}"
    return ""


def check_grounded(name, args, fork):
    tree, seen = set(fork["tree"]), set(fork["seen"])
    dirs = _dirs(tree)
    fp = args.get("filePath")
    if name == "read" and isinstance(fp, str):
        if fp not in tree and fp not in seen and fp.rstrip("/") not in dirs:
            return f"read of unknown path {fp}"
    if name in ("edit", "write") and isinstance(fp, str):
        if not fp.startswith("/work/"):
            return f"{name} outside /work: {fp}"
        if name == "edit":
            if fp not in tree and fp not in seen and fp not in fork["files"]:
                return f"edit of unknown file {fp}"
            if fp not in fork["files"] and not fork.get("post_compaction"):
                return f"edit of {fp} that was never read or written"
            txt = fork["files"].get(fp)
            old = args.get("oldString", "")
            if txt is not None and isinstance(old, str):
                n = txt.count(old) if old else 0
                if n == 0:
                    return f"edit oldString not found in {fp}"
                if n > 1 and not args.get("replaceAll"):
                    return f"edit oldString matches {n} times in {fp}"
        else:
            d = os.path.dirname(fp)
            if d not in dirs and fp not in tree:
                return f"write into unknown directory {d}"
    if name in ("grep", "glob") and isinstance(args.get("path"), str):
        p = args["path"].rstrip("/") or "/"
        if p not in dirs and p not in tree and p not in seen:
            return f"{name} in unknown path {p}"
    return ""


def score_fork(fork, resp):
    r = dict(pass_=0, acts=0, valid=0, grounded=0, no_loop=0, addresses=1, why="")
    calls = resp.get("tool_calls") or []
    if not calls:
        r["why"] = "chat instead of a tool call" if (resp.get("content") or "").strip() else "no answer (empty or cut off)"
        r["pass"] = 0; r.pop("pass_"); return r
    r["acts"] = 1
    def renorm(k):
        t, a = k.split(":", 1)
        try:
            return norm_key(t, json.loads(a))
        except Exception:
            return k
    prev = renorm(fork["calls"][-1]["key"]) if fork["calls"] else None
    failed = {renorm(c["key"]) for c in fork["calls"] if c["failed"]}
    parsed = []
    for c in calls:
        try:
            a = json.loads(c["arguments"]) if isinstance(c["arguments"], str) else c["arguments"]
        except Exception:
            r["why"] = f"{c['name']}: arguments are not JSON"; r["pass"] = 0; r.pop("pass_"); return r
        bad = check_valid(c["name"], a)
        if bad:
            r["why"] = bad; r["pass"] = 0; r.pop("pass_"); return r
        parsed.append((c["name"], a))
    r["valid"] = 1
    for name, a in parsed:
        bad = check_grounded(name, a, fork)
        if bad:
            r["why"] = bad; r["pass"] = 0; r.pop("pass_"); return r
    r["grounded"] = 1
    for name, a in parsed:
        k = norm_key(name, a)
        if k == prev or k in failed:
            r["why"] = "repeats " + ("the previous call" if k == prev else "an earlier failed call") + f" ({name})"
            r["pass"] = 0; r.pop("pass_"); return r
    r["no_loop"] = 1
    if fork["type"] == "failing_test" and fork["error_tokens"]:
        blob = " ".join(json.dumps(a, ensure_ascii=False) for _, a in parsed)
        if not any(t in blob for t in fork["error_tokens"]):
            r["addresses"] = 0; r["why"] = "does not mention anything the failing output names"
            r["pass"] = 0; r.pop("pass_"); return r
    r["pass"] = 1; r["why"] = "ok"; r.pop("pass_")
    return r


def resp_from_message(m):
    """An OpenAI-style assistant message (as in fork['original_next']) -> resp."""
    return {"content": m.get("content") or "", "finish": "tool_calls" if m.get("tool_calls") else "stop",
            "tool_calls": [{"name": t["function"]["name"], "arguments": t["function"]["arguments"]} for t in m.get("tool_calls", []) or []]}
