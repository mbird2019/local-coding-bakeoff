#!/usr/bin/env python3
"""Run the reasoning suite: for each model x setting x prompt, ask the server, time it, count tokens, check the answer.

  SUITE_URL=http://127.0.0.1:8111  SUITE_OUT=/path/to/runs  python3 run.py --models a,b --settings off,low,medium
  options: --categories logic,math  --prompts id1,id2  --cap-min 20  --dry-list

Resumable: a (model, setting, prompt) cell already in results.tsv is skipped.  Stops (exit 5) between cells while
the pause flag file SUITE_PAUSE_FLAG exists.  Rubric prompts (reasoning, planner) are only stored here; they are
graded afterwards, blind, with tools/make_grading_packets.py + tools/apply_grades.py.
Server entries: <model>-su (budget 8192) for off/low/medium, <model>-sx (budget 20000) for xhigh.
"""
import argparse, glob, http.client, importlib.util, json, os, re, sys, time, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

URL = os.environ.get("SUITE_URL", "http://127.0.0.1:8111")
OUT = os.environ.get("SUITE_OUT", os.path.join(ROOT, "runs"))
PAUSE = os.environ.get("SUITE_PAUSE_FLAG", "")
CATS = ["reasoning", "coding", "logic", "math", "svg", "planner"]

SAMPLING = {  # one line per setting, the same for every model (Decided 2026-11-30)
    "off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "presence_penalty": 1.5},
    "think": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.0},
}
KWARGS = {
    "off": {"enable_thinking": False},
    "low": {"enable_thinking": True, "reasoning_effort": "low", "preserve_thinking": True},
    "medium": {"enable_thinking": True, "reasoning_effort": "medium", "preserve_thinking": True},
    "xhigh": {"enable_thinking": True, "reasoning_effort": "xhigh", "preserve_thinking": True},
}
# Per-run effort rename for models whose template lacks a level, e.g. SUITE_EFFORT_MAP="medium=high" for Qwen4
# (its template accepts only off/low/high/xhigh). Rows keep the suite's setting name. LOCALAI-QWEN4-AB-001.
for _pair in filter(None, os.environ.get("SUITE_EFFORT_MAP", "").split(",")):
    _k, _v = _pair.split("=")
    KWARGS[_k] = dict(KWARGS[_k], reasoning_effort=_v)
BUDGET = {"off": 0, "low": 8192, "medium": 8192, "xhigh": 20000}
HEADER = ["model", "setting", "prompt", "category", "status", "pass", "think_tok", "answer_tok", "secs", "tok_per_s", "budget_hit", "why"]


def log(msg):
    line = time.strftime("%F %T ") + msg
    print(line, flush=True)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a") as f:
        f.write(line + "\n")


def prompts(cats, only):
    out = []
    for c in CATS:
        if cats and c not in cats:
            continue
        for p in sorted(glob.glob(os.path.join(ROOT, "prompts", c, "*.md"))):
            pid = os.path.basename(p)[:-3]
            if only and pid not in only:
                continue
            out.append((c, pid, p))
    return out


def load_check(cat, pid):
    path = os.path.join(ROOT, "prompts", cat, pid + ".check.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("chk_" + pid.replace("-", "_"), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.check


def http_json(method, path, body=None, timeout=60):
    u = urllib.parse.urlparse(URL)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=timeout)
    c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
    r = c.getresponse(); data = r.read(); c.close()
    if r.status != 200:
        raise RuntimeError(f"HTTP {r.status} {data[:200]!r}")
    return json.loads(data)


def count_tokens(entry, text):
    if not text:
        return 0
    for path in (f"/upstream/{entry}/tokenize", "/tokenize"):  # second: bare llama-server (LOCALAI-QWEN4-AB-001)
        try:
            return len(http_json("POST", path, {"content": text, "add_special": False}, timeout=120)["tokens"])
        except Exception:
            pass
    return max(1, len(text) // 3)  # fallback estimate; flagged by why="est"


def ask(entry, setting, prompt, cap_s):
    """Stream one completion. Returns dict(reasoning, content, secs, status, finish)."""
    kind = "off" if setting == "off" else "think"
    body = {"model": entry, "stream": True, "seed": 7,
            "max_tokens": 26000 if setting == "xhigh" else 14000,
            "chat_template_kwargs": KWARGS[setting],
            "messages": [{"role": "user", "content": prompt}], **SAMPLING[kind]}
    u = urllib.parse.urlparse(URL)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=120)
    t0 = time.time()
    c.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
    r = c.getresponse()
    if r.status != 200:
        raise RuntimeError(f"HTTP {r.status} {r.read()[:200]!r}")
    reasoning, content, finish, status = [], [], None, "done"
    buf = b""
    c.sock.settimeout(10)
    ended = False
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
                for ch in j.get("choices", []):
                    dl = ch.get("delta", {})
                    if dl.get("reasoning_content"): reasoning.append(dl["reasoning_content"])
                    if dl.get("content"): content.append(dl["content"])
                    if ch.get("finish_reason"): finish = ch["finish_reason"]
    secs = time.time() - t0
    try:
        c.close()
    except Exception:
        pass
    return {"reasoning": "".join(reasoning), "content": "".join(content), "secs": secs, "status": status, "finish": finish}


def warm(entry):
    for _ in range(3):
        try:
            http_json("POST", "/v1/chat/completions", {"model": entry, "max_tokens": 1, "messages": [{"role": "user", "content": "hi"}],
                      "chat_template_kwargs": {"enable_thinking": False}}, timeout=900)
            return
        except Exception as e:
            log(f"warm {entry} failed: {e}; retry"); time.sleep(20)
    raise SystemExit(f"cannot load {entry}")


def done_cells():
    p = os.path.join(OUT, "results.tsv")
    s = set()
    if os.path.exists(p):
        for line in open(p).read().splitlines()[1:]:
            f = line.split("\t")
            if len(f) > 4 and f[4] in ("done", "cap", "len"):
                s.add((f[0], f[1], f[2]))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--settings", default="off,low,medium")
    ap.add_argument("--categories", default="")
    ap.add_argument("--prompts", default="")
    ap.add_argument("--cap-min", type=float, default=20)
    ap.add_argument("--dry-list", action="store_true")
    a = ap.parse_args()
    models = a.models.split(","); settings = a.settings.split(",")
    plist = prompts([x for x in a.categories.split(",") if x], [x for x in a.prompts.split(",") if x])
    if a.dry_list:
        for m in models:
            for s in settings:
                for c, pid, _ in plist:
                    print(m, s, pid)
        return
    os.makedirs(OUT, exist_ok=True)
    resf = os.path.join(OUT, "results.tsv")
    if not os.path.exists(resf):
        open(resf, "w").write("\t".join(HEADER) + "\n")
    done = done_cells()
    for m in models:
        for s in settings:
            todo = [(c, pid, p) for c, pid, p in plist if (m, s, pid) not in done]
            if not todo:
                continue
            entry = f"{m}-{'sx' if s == 'xhigh' else 'su'}"
            log(f"== {m} {s}: {len(todo)} cells, entry {entry}")
            warm(entry)
            for c, pid, ppath in todo:
                if PAUSE and os.path.exists(PAUSE):
                    log(f"PAUSED by {PAUSE}; next cell {m} {s} {pid} not run"); sys.exit(5)
                prompt = open(ppath).read()
                r = None
                for attempt in range(3):
                    try:
                        r = ask(entry, s, prompt, a.cap_min * 60); break
                    except Exception as e:
                        log(f"{m} {s} {pid} attempt {attempt + 1} failed: {str(e)[:160]}"); time.sleep(30); warm(entry)
                if r is None:
                    log("three failures in a row; stopping"); sys.exit(4)
                think = count_tokens(entry, r["reasoning"]); ans = count_tokens(entry, r["content"])
                status = r["status"]
                if status == "done" and r["finish"] == "length":
                    status = "len"
                bud = BUDGET[s]
                budget_hit = int(bud > 0 and think >= bud * 0.97)
                base = os.path.join(OUT, "cells", m, s)
                os.makedirs(base, exist_ok=True)
                open(os.path.join(base, pid + ".answer.txt"), "w").write(r["content"])
                open(os.path.join(base, pid + ".think.txt"), "w").write(r["reasoning"])
                chk = load_check(c, pid)
                ok, why = "", ""
                if status == "cap":
                    ok, why = 0, "cap: 20 minutes reached"
                elif chk is not None:
                    ctx = {"png": os.path.join(OUT, "png", m, s, pid + ".png")} if c == "svg" else {}
                    try:
                        res = chk(r["content"], ctx)
                        if res[0] is None:
                            raise RuntimeError(res[1])
                        ok, why = int(bool(res[0])), res[1]
                    except RuntimeError as e:
                        log(f"checker infra error on {m} {s} {pid}: {e}; stopping so the cell is retried"); sys.exit(4)
                    except Exception as e:
                        ok, why = 0, f"checker crashed: {e!r}"[:100]
                    if status == "len" and not ok:
                        why = "hit max_tokens; " + why
                else:
                    ok, why = "", "rubric: graded later"
                tps = (think + ans) / r["secs"] if r["secs"] else 0
                row = [m, s, pid, c, status, ok, think, ans, round(r["secs"], 1), round(tps, 1), budget_hit, why.replace("\t", " ").replace("\n", " ")[:160]]
                with open(resf, "a") as f:
                    f.write("\t".join(str(x) for x in row) + "\n")
                log(" ".join(str(x) for x in row[:11]) + " | " + row[11])
    log("all requested cells done")


if __name__ == "__main__":
    main()
