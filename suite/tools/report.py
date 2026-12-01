#!/usr/bin/env python3
"""Aggregate results.tsv into tables.   report.py RUNDIR  >  results/<date>.md
Cell codes in the per-category tables:  Y pass, n fail, C cap (20 min), L hit max_tokens, ? rubric not graded yet;
a trailing * means the thinking budget was used up.  Numbers: thinking tokens / minutes."""
import collections, csv, os, sys

CATS = [("reasoning", "1 General reasoning (rubric)"), ("coding", "2 Coding (hidden tests)"), ("logic", "3 Logic puzzles (unique key)"),
        ("math", "4 Multi-step math (exact)"), ("svg", "5 SVG drawing (renders; judge the gallery)"), ("planner", "6 Planner: NEED.md to plan (rubric)")]
SET_ORDER = ["off", "low", "medium", "xhigh"]


def load(rundir):
    with open(os.path.join(rundir, "results.tsv")) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def code(r):
    if r["status"] == "cap": c = "C"
    elif r["pass"] == "": c = "?"
    elif r["pass"] == "1": c = "Y"
    else: c = "L" if r["status"] == "len" else "n"
    return c + ("*" if r["budget_hit"] == "1" else "")


def main(rundir):
    rows = load(rundir)
    models = list(dict.fromkeys(r["model"] for r in rows))
    sets = sorted({r["setting"] for r in rows}, key=SET_ORDER.index)
    cells = {(r["model"], r["setting"], r["prompt"]): r for r in rows}
    prompts = collections.OrderedDict()
    for cat, _ in CATS:
        prompts[cat] = sorted({r["prompt"] for r in rows if r["category"] == cat})
    out = []
    # summary
    out.append("## Summary: passes, thinking tokens and minutes over all prompts of that setting\n")
    out.append("| model | setting | prompts | passed | caps | budget hit | thinking tok (mean) | answer tok (mean) | minutes (total) | min per prompt |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for m in models:
        for s in sets:
            rs = [r for r in rows if r["model"] == m and r["setting"] == s]
            if not rs: continue
            n = len(rs); ok = sum(1 for r in rs if r["pass"] == "1"); un = sum(1 for r in rs if r["pass"] == "")
            caps = sum(1 for r in rs if r["status"] == "cap"); bh = sum(int(r["budget_hit"]) for r in rs)
            th = sum(int(r["think_tok"]) for r in rs) / n; an = sum(int(r["answer_tok"]) for r in rs) / n
            mins = sum(float(r["secs"]) for r in rs) / 60
            out.append(f"| {m} | {s} | {n} | {ok}{' (+%d ungraded)' % un if un else ''} | {caps} | {bh} | {th:.0f} | {an:.0f} | {mins:.0f} | {mins / n:.1f} |")
    for cat, title in CATS:
        ps = prompts[cat]
        if not ps: continue
        out.append(f"\n## {title}\n")
        out.append("| model | setting | " + " | ".join(ps) + " | passed |")
        out.append("|---|---|" + "---|" * (len(ps) + 1))
        for m in models:
            for s in sets:
                cs = [cells.get((m, s, p)) for p in ps]
                if not any(cs): continue
                parts = []
                for c in cs:
                    parts.append("-" if c is None else f"{code(c)} {c['think_tok']}t {float(c['secs']) / 60:.1f}m")
                ok = sum(1 for c in cs if c and c["pass"] == "1")
                out.append(f"| {m} | {s} | " + " | ".join(parts) + f" | {ok}/{len(ps)} |")
    print("\n".join(out))


main(sys.argv[1])
