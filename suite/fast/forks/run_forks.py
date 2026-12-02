#!/usr/bin/env python3
"""Ask a model for its next action at every fork and score it by script (step 3).   NOT YET RUN AGAINST A SERVER.

  SUITE_URL=http://127.0.0.1:8111 python3 run_forks.py --model swift15-mtp --forks forks.jsonl --out DIR [--limit 3] [--cap-min 8]

The request is opencode's own: its system prompt and 9 tool schemas (opencode_request.json, captured with capture_stub.py),
the fork's messages, the suite's `medium` thinking line, max_tokens 16384.  Forks are sent in file order (same transcript,
increasing depth) so the server's prompt cache reuses the prefix.  One row per fork in DIR/forks.tsv; resumable.
Records prompt tokens, thinking/answer tokens, seconds and the server's prompt/decode tok/s (for sizing: forks per hour).
A fork whose prompt does not fit the context is status 'ctx' and is left out of the rate (it would be left out for any model).
"""
import argparse, http.client, json, os, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
from score import score_fork

URL = os.environ.get("SUITE_URL", "http://127.0.0.1:8111")
REQ = json.load(open(os.path.join(HERE, "opencode_request.json")))
THINK = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.0}
HEADER = ["model", "fork", "type", "status", "pass", "acts", "valid", "grounded", "no_loop", "addresses", "prompt_tok", "think_tok", "answer_tok", "secs", "prompt_tps", "decode_tps", "why"]


def ask(entry, fork, cap_s, setting="medium"):
    body = {"model": entry, "stream": True, "stream_options": {"include_usage": True}, "seed": 7, "max_tokens": 16384,
            "tools": REQ["tools"], "tool_choice": "auto",
            "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": setting, "preserve_thinking": True},
            "messages": [REQ["messages"][0]] + fork["messages"], **THINK}
    u = urllib.parse.urlparse(URL)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=120)
    t0 = time.time()
    c.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
    r = c.getresponse()
    if r.status != 200:
        return {"status": "http" + str(r.status), "text": r.read()[:300].decode("utf8", "replace")}
    reasoning, content, calls, finish, usage, timings, status = [], [], {}, None, {}, {}, "done"
    buf = b""; c.sock.settimeout(10); ended = False
    while not ended:
        if time.time() - t0 > cap_s:
            status = "cap"; break
        try:
            chunk = r.read1(65536)
        except (TimeoutError, OSError) as e:
            if "timed out" in str(e):
                continue
            raise
        if not chunk:
            break
        buf += chunk
        while b"\n\n" in buf:
            ev, buf = buf.split(b"\n\n", 1)
            for line in ev.split(b"\n"):
                if not line.startswith(b"data:"):
                    continue
                d = line[5:].strip()
                if d == b"[DONE]":
                    ended = True; continue
                try:
                    j = json.loads(d)
                except Exception:
                    continue
                if j.get("usage"): usage = j["usage"]
                if j.get("timings"): timings = j["timings"]
                for ch in j.get("choices", []):
                    dl = ch.get("delta", {})
                    if dl.get("reasoning_content"): reasoning.append(dl["reasoning_content"])
                    if dl.get("content"): content.append(dl["content"])
                    for tc in dl.get("tool_calls", []) or []:
                        e = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                        f = tc.get("function", {})
                        e["name"] += f.get("name") or ""; e["arguments"] += f.get("arguments") or ""
                    if ch.get("finish_reason"): finish = ch["finish_reason"]
    try: c.close()
    except Exception: pass
    return {"status": status, "secs": time.time() - t0, "reasoning": "".join(reasoning), "content": "".join(content),
            "tool_calls": [calls[k] for k in sorted(calls)], "finish": finish, "usage": usage, "timings": timings}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--forks", default=os.path.join(HERE, "forks.jsonl"))
    ap.add_argument("--out", required=True); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--cap-min", type=float, default=8)
    ap.add_argument("--setting", default="medium")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tsv = os.path.join(a.out, "forks.tsv")
    done = set()
    if os.path.exists(tsv):
        done = {l.split("\t")[1] for l in open(tsv).read().splitlines()[1:] if l.split("\t")[0] == a.model}
    else:
        open(tsv, "w").write("\t".join(HEADER) + "\n")
    forks = [json.loads(l) for l in open(a.forks) if l.strip()]
    if a.limit: forks = forks[:a.limit]
    entry = a.model + "-su"
    for f in forks:
        if f["id"] in done:
            continue
        r = ask(entry, f, a.cap_min * 60, a.setting)
        st = r["status"]
        if st.startswith("http"):
            ctx = "context" in r.get("text", "").lower() or "exceed" in r.get("text", "").lower()
            row = [a.model, f["id"], f["type"], "ctx" if ctx else st, "", "", "", "", "", "", "", "", "", "", "", "", r.get("text", "")[:120].replace("\t", " ").replace("\n", " ")]
        else:
            s = score_fork(f, {"content": r["content"], "tool_calls": r["tool_calls"], "finish": r["finish"]}) if st == "done" else \
                {"pass": 0, "acts": 0, "valid": 0, "grounded": 0, "no_loop": 0, "addresses": 1, "why": "cap: no answer in time"}
            u, t = r["usage"], r["timings"]
            think = max(0, (u.get("completion_tokens", 0) - 0)) if u else 0  # server reports total completion; split by chars below
            tot_chars = len(r["reasoning"]) + len(r["content"]) + sum(len(c["arguments"]) + len(c["name"]) for c in r["tool_calls"])
            think_tok = round(think * len(r["reasoning"]) / tot_chars) if tot_chars else 0
            row = [a.model, f["id"], f["type"], st, s["pass"], s["acts"], s["valid"], s["grounded"], s["no_loop"], s["addresses"],
                   u.get("prompt_tokens", ""), think_tok, think - think_tok, round(r["secs"], 1), round(t.get("prompt_per_second", 0), 1), round(t.get("predicted_per_second", 0), 1), s["why"].replace("\t", " ")[:120]]
            open(os.path.join(a.out, f"{a.model}.{f['id']}.json"), "w").write(json.dumps({"reasoning": r["reasoning"], "content": r["content"], "tool_calls": r["tool_calls"], "finish": r["finish"]}))
        open(tsv, "a").write("\t".join(str(x) for x in row) + "\n")
        print(" ".join(str(x) for x in row[:5]), row[-1], flush=True)


if __name__ == "__main__":
    main()
