#!/usr/bin/env python3
"""Merge grades.json files into results.tsv (pass = points >= pass_at).  usage: apply_grades.py RUNDIR
For --selftest dirs it only prints whether the right answer passed and the wrong one failed."""
import glob, json, os, sys

d = sys.argv[1]
selftest = not os.path.exists(os.path.join(d, "results.tsv"))
res = {}
for g in sorted(glob.glob(os.path.join(d, "grading", "*", "grades.json"))):
    pid = os.path.basename(os.path.dirname(g))
    km = json.load(open(os.path.join(d, "grading-keys", pid + ".map.json")))
    grades = json.load(open(g))
    for aid, key in km["map"].items():
        gr = grades.get(aid)
        if gr is None or len(gr["points"]) != km["points"]:
            print("MISSING/BAD", pid, aid); continue
        n = sum(1 for x in gr["points"] if int(x) == 1)
        res[(pid, key)] = (int(n >= km["pass_at"]), f"rubric {n}/{km['points']} " + "".join(str(int(x)) for x in gr["points"]) + " " + gr.get("notes", ""))
if selftest:
    bad = 0
    for (pid, key), (ok, why) in sorted(res.items()):
        good = (ok == 1) == (key == "right")
        bad += not good
        print(f"{pid:16s} {key:6s} -> {'pass' if ok else 'fail'}  {'ok' if good else 'WRONG'}  {why[:90]}")
    print(f"{len(res)} grader checks, {bad} failures"); sys.exit(1 if bad else 0)
p = os.path.join(d, "results.tsv")
lines = open(p).read().splitlines()
out = [lines[0]]
for l in lines[1:]:
    f = l.split("\t")
    k = (f[2], f"{f[0]}|{f[1]}")
    if k in res and f[3] in ("reasoning", "planner") and f[5] == "":
        f[5], f[11] = str(res[k][0]), res[k][1].replace("\t", " ")[:160]
    out.append("\t".join(f))
open(p, "w").write("\n".join(out) + "\n")
print("graded", len(res), "cells")
