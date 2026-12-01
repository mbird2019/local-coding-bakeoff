#!/usr/bin/env python3
"""Build blind grading packets for the rubric prompts (reasoning, planner).

  make_grading_packets.py RUNDIR            packets for every ungraded rubric cell in RUNDIR/results.tsv
  make_grading_packets.py --selftest OUTDIR the same, but from the hand-written <id>.right.txt / <id>.wrong.txt

For each prompt it writes   OUTDIR/grading/<id>/packet.md   (task, rubric, answers under random ids; no model names)
and, kept apart,            OUTDIR/grading-keys/<id>.map.json  (random id -> model|setting).
A grader (a Sonnet subagent) reads one packet and writes   OUTDIR/grading/<id>/grades.json.
"""
import glob, json, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUBRIC_CATS = ("reasoning", "planner")
INSTR = """# Grading packet

You are a strict, consistent grader. Below are a TASK, a RUBRIC of numbered points, and several ANSWERS to that task, each under a random id. You do not know who or what wrote them; do not try to guess.

How to grade:
1. For each rubric point, go through ALL answers before moving to the next point, so your standard stays the same.
2. A point is 1 only if the answer clearly satisfies it as worded; a vague or partly wrong statement is 0. Check numbers yourself (do the arithmetic) rather than trusting the answer.
3. Length, polish and confidence earn nothing by themselves.
4. Write the file named at the bottom as JSON: {"<answer id>": {"points": [1,0,1,...], "notes": "<=25 words on the decisive misses"}, ...} with exactly one 0/1 per rubric point, in rubric order, for every answer id.
"""


def packet(pid, cat, answers, outdir, keydir):
    task = open(os.path.join(ROOT, "prompts", cat, pid + ".md")).read()
    rub = json.load(open(os.path.join(ROOT, "prompts", cat, pid + ".rubric.json")))
    ids = list(answers)
    random.Random(f"{pid}-blind").shuffle(ids)
    mapping = {f"A{i + 1:02d}": k for i, k in enumerate(ids)}
    d = os.path.join(outdir, "grading", pid); os.makedirs(d, exist_ok=True)
    os.makedirs(keydir, exist_ok=True)
    out = [INSTR, "## TASK\n", task, "\n## RUBRIC (%d points)\n" % len(rub["points"])]
    out += [f"{i + 1}. {p}" for i, p in enumerate(rub["points"])]
    out.append("\n## ANSWERS\n")
    for aid, k in mapping.items():
        out.append(f"### {aid}\n\n{answers[k].strip() or '(empty answer)'}\n\n---\n")
    out.append(f"\nWrite your grades to: {os.path.abspath(os.path.join(d, 'grades.json'))}\n")
    open(os.path.join(d, "packet.md"), "w").write("\n".join(out))
    json.dump({"map": mapping, "points": len(rub["points"]), "pass_at": rub["pass_at"]},
              open(os.path.join(keydir, pid + ".map.json"), "w"), indent=1)
    return d, len(answers)


def main():
    if sys.argv[1] == "--selftest":
        outdir = sys.argv[2]
        for cat in RUBRIC_CATS:
            for rp in sorted(glob.glob(os.path.join(ROOT, "prompts", cat, "*.rubric.json"))):
                pid = os.path.basename(rp)[:-len(".rubric.json")]
                base = os.path.join(ROOT, "prompts", cat, pid)
                ans = {"right": open(base + ".right.txt").read(), "wrong": open(base + ".wrong.txt").read()}
                print(packet(pid, cat, ans, outdir, os.path.join(outdir, "grading-keys")))
        return
    rundir = sys.argv[1]
    rows = [l.split("\t") for l in open(os.path.join(rundir, "results.tsv")).read().splitlines()[1:]]
    by = {}
    for r in rows:
        if r[3] in RUBRIC_CATS and r[5] == "" and r[4] in ("done", "len"):
            ans = open(os.path.join(rundir, "cells", r[0], r[1], r[2] + ".answer.txt")).read()
            by.setdefault((r[3], r[2]), {})[f"{r[0]}|{r[1]}"] = ans
    for (cat, pid), answers in sorted(by.items()):
        print(pid, packet(pid, cat, answers, rundir, os.path.join(rundir, "grading-keys")))


main()
