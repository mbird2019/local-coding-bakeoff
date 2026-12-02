#!/usr/bin/env python3
"""Step 3: turn old-bench agent transcripts into checkpoint forks.

A fork freezes a transcript at a hard moment and asks a model for its next action.  Reads each run's opencode.db
read-only (only the session/message/part tables), rebuilds the OpenAI-style message list the model saw, and writes
candidate fork points with everything the script scorer needs (earlier calls and their results, file contents it can
reconstruct, paths seen, the run's final file tree) and the transcript's real next action.

  python3 build_forks.py RUNS_DIR OUT_DIR [--seed 7] [--n 36]      (runs on Warehouse; stdlib only)
  -> OUT_DIR/candidates.jsonl (all), OUT_DIR/forks.jsonl (the selected set)

Hard moments (one primary type per fork):  failing_test (the last tool result was a failing test run),
tool_error (the last result was an error), nudge (the last message is the harness's 'Continue if you have next steps'),
deep (prefix >= 9000 estimated tokens).  Transcripts are off-policy: a fork tests 'can it continue from here', not 'would it get here'.
Limits written down: earlier reasoning is not replayed (shorter prefix); after a compaction the history is rebuilt as
[first prompt, summary, later messages], which is our reading of opencode, not a capture.
"""
import argparse, hashlib, json, os, random, re, sqlite3, sys

EST = lambda s: len(s) / 3.2
FAIL_RE = re.compile(r"(\d+ failed|\bFAILED\b|Traceback \(most recent|AssertionError|^E  )", re.M)
ERR_RE = re.compile(r"(Error:|ModuleNotFoundError|SyntaxError|NameError|command not found|No such file|not found|ripgrep execution failed|Permission denied)")
PATH_RE = re.compile(r"/work/[A-Za-z0-9_./\-]+")
NUDGE = "Continue if you have next steps"


def norm_args(tool, a):
    return tool + ":" + json.dumps(a, sort_keys=True, ensure_ascii=False)


def strip_read(out):
    """File text from an opencode `read` result (<content> with 'N: ' line prefixes); None if partial or not a file."""
    m = re.search(r"<content>\n(.*)\n?</content>", out, re.S)
    if not m or "(File has more lines" in out or "(Output truncated" in out or "<type>directory" in out:
        return None
    lines = m.group(1).split("\n")
    if lines and lines[-1].startswith("(End of file"):
        lines = lines[:-1]
    res = []
    for l in lines:
        mm = re.match(r"^(\d+): ?(.*)$", l)
        if not mm:
            return None
        res.append(mm.group(2))
    return "\n".join(res)


def load_run(root, run):
    db = os.path.join(root, run, "home/.local/share/opencode/opencode.db")
    c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
    sid = c.execute("select session_id from message order by time_created desc limit 1").fetchone()[0]
    out = []
    for mid, d in c.execute("select id,data from message where session_id=? order by time_created", (sid,)).fetchall():
        j = json.loads(d)
        parts = [json.loads(x) for (x,) in c.execute("select data from part where message_id=? order by time_created,id", (mid,))]
        out.append((j, parts))
    return out


def rebuild(session, lo=1500, hi=15000):
    """Returns (final message list, cuts, post_compaction); a cut is (prefix copy, the real next assistant message) at every
    point whose prefix is lo..hi estimated tokens."""
    msgs, calls, files, seen, first_user = [], [], {}, set(), None
    post_compaction = False
    cuts = []
    n = len(session)
    for i, (j, parts) in enumerate(session):
        role = j["role"]
        if role == "user":
            if any(p["type"] == "compaction" for p in parts):
                continue
            text = "".join(p.get("text", "") for p in parts if p["type"] == "text")
            if not text:
                continue
            if first_user is None:
                first_user = text
            msgs.append({"role": "user", "content": text})
            continue
        if j.get("summary") or j.get("mode") == "compaction":
            text = "".join(p.get("text", "") for p in parts if p["type"] == "text")
            if text:
                msgs[:] = [{"role": "user", "content": first_user}, {"role": "assistant", "content": text}]
                post_compaction = True
            continue
        tools = [p for p in parts if p["type"] == "tool"]
        text = "".join(p.get("text", "") for p in parts if p["type"] == "text")
        if any(p["state"].get("status") not in ("completed", "error") for p in tools):
            break  # interrupted step: stop rebuilding
        am = {"role": "assistant", "content": text or None}
        if tools:
            am["tool_calls"] = [{"id": p["callID"], "type": "function", "function": {"name": p["tool"], "arguments": json.dumps(p["state"]["input"], ensure_ascii=False)}} for p in tools]
        # a cut BEFORE this assistant message, with this message as the real next action
        if tools and msgs and msgs[-1]["role"] in ("tool", "user"):
            tok = sum(EST(m.get("content") or "") + EST(json.dumps(m.get("tool_calls", ""))) for m in msgs)
            if lo <= tok <= hi:
                cuts.append((list(msgs), am))
        msgs.append(am)
        for p in tools:
            st = p["state"]
            out = st.get("output") if st.get("status") == "completed" else st.get("error", "")
            msgs.append({"role": "tool", "tool_call_id": p["callID"], "content": out if isinstance(out, str) else json.dumps(out)})
    return msgs, cuts, post_compaction


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs"); ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--n", type=int, default=36)
    ap.add_argument("--max-tok", type=int, default=15000); ap.add_argument("--min-tok", type=int, default=1500)
    ap.add_argument("--per-run", type=int, default=3)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cands = []
    for run in sorted(os.listdir(a.runs)):
        if "opencode" not in run or not os.path.exists(os.path.join(a.runs, run, "home/.local/share/opencode/opencode.db")):
            continue
        try:
            session = load_run(a.runs, run)
            msgs, cuts, post = rebuild(session, a.min_tok, a.max_tok)
        except Exception as e:
            print("skip", run, repr(e)[:80], file=sys.stderr); continue
        tree = []
        repo = os.path.join(a.runs, run, "repo")
        for dp, dn, fn in os.walk(repo):
            dn[:] = [d for d in dn if d not in (".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache")]
            for f in fn:
                tree.append("/work/" + os.path.relpath(os.path.join(dp, f), repo))
        model = next((j.get("modelID") for j, _ in session if j["role"] == "assistant"), "")
        model = [j.get("modelID") for j, _ in session if j["role"] == "assistant"][-1] if session else model
        # replay to recompute per-cut state
        for pre, nxt in cuts:
            pos = len(pre)
            tok = sum(EST(m.get("content") or "") + EST(json.dumps(m.get("tool_calls", ""))) for m in pre)
            last_tools = []
            k = pos - 1
            while k >= 0 and pre[k]["role"] == "tool":
                last_tools.append(pre[k]["content"]); k -= 1
            last_out = "\n".join(reversed(last_tools))
            if pre[-1]["role"] == "user" and NUDGE in pre[-1]["content"]:
                ftype = "nudge"
            elif last_tools and FAIL_RE.search(last_out) and re.search(r"pytest|\d+ (passed|failed)|FAILED", last_out):
                ftype = "failing_test"
            elif last_tools and ERR_RE.search(last_out[:600]):
                ftype = "tool_error"
            elif tok >= 9000:
                ftype = "deep"
            else:
                continue
            # state for the scorer: earlier calls with outcome, file contents, paths seen
            calls, files, seen = [], {}, set()
            idx = {}
            for m in pre:
                for tc in m.get("tool_calls", []) or []:
                    idx[tc["id"]] = tc
            for m in pre:
                if m["role"] == "assistant":
                    pass
                if m["role"] == "tool":
                    tc = idx.get(m["tool_call_id"])
                    if not tc:
                        continue
                    name = tc["function"]["name"]; args = json.loads(tc["function"]["arguments"])
                    bad = bool(ERR_RE.search(m["content"][:300])) or (name == "bash" and bool(FAIL_RE.search(m["content"])))
                    calls.append({"tool": name, "key": norm_args(name, args), "failed": bad})
                    seen.update(PATH_RE.findall(m["content"])); seen.update(PATH_RE.findall(json.dumps(args)))
                    fp = args.get("filePath")
                    if name == "read" and fp and not bad:
                        t = strip_read(m["content"])
                        if t is not None and not args.get("offset") and not args.get("limit"):
                            files[fp] = t
                    elif name == "write" and fp:
                        files[fp] = args.get("content", "")
                    elif name == "edit" and fp and files.get(fp) is not None and not bad:
                        o, nw = args.get("oldString", ""), args.get("newString", "")
                        if o in files[fp]:
                            files[fp] = files[fp].replace(o, nw) if args.get("replaceAll") else files[fp].replace(o, nw, 1)
                        else:
                            files[fp] = None
                    elif name in ("edit", "write") and fp:
                        files.setdefault(fp, None)
            # error identifiers the next call should touch (failing test / tool error forks)
            toks = set()
            if ftype in ("failing_test", "tool_error"):
                for p in PATH_RE.findall(last_out) + re.findall(r"[\w./-]+\.py", last_out):
                    toks.add(os.path.basename(p))
                for w in re.findall(r"(?:Error|Exception)[:\s]+['\"`]?([A-Za-z_][\w.]{3,})", last_out):
                    toks.add(w)
                for w in re.findall(r"\b(test_\w+)", last_out):
                    toks.add(w)
                for w in re.findall(r"[`'\"]([A-Za-z_]\w{3,})[`'\"]", last_out[:1500]):
                    toks.add(w)
                toks -= {"Error", "None", "True", "False", "self", "work", "src", "tests", "string", "ripgrep", "assert", "right", "left", "down", "up"}
                toks = {t for t in toks if len(re.sub(r"[^A-Za-z0-9]", "", t)) >= 5 and not re.fullmatch(r"[_\W]+", t)}
            fid = hashlib.sha1((run + str(pos)).encode()).hexdigest()[:8]
            cands.append({"id": f"{run[:11]}-{pos}-{fid}", "run": run, "model": model, "type": ftype, "post_compaction": post, "depth": pos,
                          "est_tokens": int(tok), "messages": pre, "calls": calls, "files": files, "seen": sorted(seen), "tree": tree,
                          "error_tokens": sorted(toks), "original_next": nxt})
    open(os.path.join(a.out, "candidates.jsonl"), "w").write("\n".join(json.dumps(c, ensure_ascii=False) for c in cands) + "\n")
    # selection: round-robin over runs, quota per type, at most per-run per run, deterministic
    rnd = random.Random(a.seed)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from score import score_fork, resp_from_message
    # a fork is selectable only if the transcript's real next action passes the scorer: a good answer provably exists
    solvable = [c for c in cands if score_fork(c, resp_from_message(c["original_next"]))["pass"]]
    print("real next action passes the scorer:", len(solvable), "of", len(cands))
    cands_all, cands = cands, solvable
    quota = {"failing_test": 10, "tool_error": 10, "nudge": 6, "deep": 10}
    chosen, per_run = [], {}
    by_type = {t: [c for c in cands if c["type"] == t] for t in quota}
    for t in by_type:
        rnd.shuffle(by_type[t])
    for t, q in quota.items():
        got = 0
        for c in by_type[t]:
            if got >= q or per_run.get(c["run"], 0) >= a.per_run:
                continue
            chosen.append(c); per_run[c["run"]] = per_run.get(c["run"], 0) + 1; got += 1
    chosen.sort(key=lambda c: (c["run"], c["depth"]))  # same transcript together, increasing depth: the server's prompt cache reuses the prefix
    open(os.path.join(a.out, "forks.jsonl"), "w").write("\n".join(json.dumps(c, ensure_ascii=False) for c in chosen) + "\n")
    import collections
    print("candidates", len(cands), dict(collections.Counter(c["type"] for c in cands)))
    print("selected", len(chosen), dict(collections.Counter(c["type"] for c in chosen)), "runs", len(per_run), "models", sorted({c["model"] for c in chosen}))


if __name__ == "__main__":
    main()
