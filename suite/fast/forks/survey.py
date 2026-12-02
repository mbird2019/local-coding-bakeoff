#!/usr/bin/env python3
"""Survey the old-bench runs' opencode.db files (read-only; only the session/message/part tables are touched, never the
credential or account tables).  Run on Warehouse:  python3 survey.py /srv/scratch/bakeoff/runs > survey.tsv"""
import json, os, sqlite3, sys, collections

root = sys.argv[1]
print("run\tmodel\tmsgs\ttools\terrors\tcompactions\ttext_final\tscore")
for run in sorted(os.listdir(root)):
    if "opencode" not in run:
        continue
    db = os.path.join(root, run, "home/.local/share/opencode/opencode.db")
    if not os.path.exists(db):
        continue
    try:
        c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
        sid = c.execute("select session_id from message order by time_created desc limit 1").fetchone()
        if not sid:
            continue
        sid = sid[0]  # the run's own session: the home template also carries an old "hi" session
        msgs = c.execute("select data from message where session_id=? order by time_created", (sid,)).fetchall()
        n_tools = n_err = n_comp = 0
        for (d,) in c.execute("select data from part where session_id=?", (sid,)):
            j = json.loads(d)
            if j.get("type") == "tool":
                n_tools += 1
                if j["state"].get("status") == "error" or "rror" in str(j["state"].get("output", ""))[:200]:
                    n_err += 1
            elif j.get("type") == "compaction":
                n_comp += 1
        model = ""
        for (d,) in msgs:
            j = json.loads(d)
            if j.get("role") == "assistant":
                model = j.get("modelID", "")
        score = ""
        sp = os.path.join(root, run, "score.txt")
        if os.path.exists(sp):
            lines = open(sp).read().strip().splitlines()
            score = lines[0][:40] if lines else ""
        print(f"{run}\t{model}\t{len(msgs)}\t{n_tools}\t{n_err}\t{n_comp}\t\t{score}")
    except Exception as e:
        print(f"{run}\tERR {e}", file=sys.stderr)
