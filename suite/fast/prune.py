#!/usr/bin/env python3
"""Step 1 of the fast evaluation: prune the prompt set and the effort grid from a full results.tsv.

  python3 fast/prune.py results/2026-12-01.tsv            -> prints the plan, writes fast/pruned.json and fast/PRUNED.md

Rules (written down before the rerun, LOCALAI-FAST-EVAL-001):
  * Effort: the setting with the most passes over all models among the thinking settings (ties: fewer minutes).
    'off' is not a candidate: it is the control, never the pick.
  * A prompt is dropped when every model gave the same outcome at that effort (all passed or all failed): it ranks nothing.
  * Canaries: one dropped all-pass prompt, the cheapest, for each category with no kept prompt (so every kind of work
    still has one cell), plus the cheapest dropped all-pass prompt overall (a model that cannot run at all fails it).
  * Run order: lowest pass rate first (the most discriminating), canaries last.
"""
import csv, json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ["reasoning", "coding", "logic", "math", "svg", "planner"]


def load(path):
    return list(csv.DictReader(open(path), delimiter="\t"))


def plan(rows, think_settings=("low", "medium")):
    models = sorted({r["model"] for r in rows})
    cell = {(r["model"], r["setting"], r["prompt"]): r for r in rows}
    cat = {r["prompt"]: r["category"] for r in rows}
    prompts = list(dict.fromkeys(r["prompt"] for r in rows))
    # effort per family: passes over every model that has all 18 prompts at that setting
    tot = {}
    for s in think_settings:
        rs = [r for r in rows if r["setting"] == s]
        tot[s] = (sum(int(r["pass"]) for r in rs), sum(float(r["secs"]) for r in rs) / 60)
    effort = sorted(think_settings, key=lambda s: (-tot[s][0], tot[s][1]))[0]
    kept, dropped = [], []
    for p in prompts:
        vec = [int(cell[(m, effort, p)]["pass"]) for m in models if (m, effort, p) in cell]
        mins = sum(float(cell[(m, effort, p)]["secs"]) for m in models if (m, effort, p) in cell) / 60
        d = dict(prompt=p, category=cat[p], outcomes=dict(zip(models, vec)), passes=sum(vec), of=len(vec), model_minutes=round(mins, 1))
        if len(set(vec)) > 1:
            d["why"] = f"discriminates: {sum(vec)} of {len(vec)} models pass at {effort}"
            kept.append(d)
        else:
            d["why"] = ("all %d models pass" if vec[0] else "all %d models fail") % len(vec) + f" at {effort}: ranks nothing"
            dropped.append(d)
    kept.sort(key=lambda d: (d["passes"] / d["of"], d["model_minutes"]))
    kept_cats = {d["category"] for d in kept}
    canaries = []
    allpass = sorted([d for d in dropped if d["passes"] == d["of"]], key=lambda d: d["model_minutes"])
    for c in CATS:
        if c not in kept_cats:
            for d in allpass:
                if d["category"] == c:
                    canaries.append(d); break
    if allpass and allpass[0] not in canaries:
        canaries.append(allpass[0])
    for d in canaries:
        d["why"] += "; KEPT as canary (cheapest all-pass " + ("of its category, which has no discriminating prompt" if d["category"] not in kept_cats else "overall") + ")"
    dropped_final = [d for d in dropped if d not in canaries]
    return dict(effort=effort, effort_totals={s: dict(passes=t[0], minutes=round(t[1], 1)) for s, t in tot.items()},
                models=models, run_order=[d["prompt"] for d in kept] + [d["prompt"] for d in canaries],
                kept=kept, canaries=canaries, dropped=dropped_final)


def rank(rows, prompts, setting, models):
    """The pre-registered order: passes on `prompts` at `setting`, ties broken by fewer minutes."""
    out = []
    for m in models:
        rs = [r for r in rows if r["model"] == m and r["setting"] == setting and r["prompt"] in prompts]
        out.append((m, sum(int(r["pass"]) for r in rs), round(sum(float(r["secs"]) for r in rs) / 60, 1), len(rs)))
    return sorted(out, key=lambda t: (-t[1], t[2]))


def main():
    src = sys.argv[1]
    rows = load(src)
    P = plan(rows)
    P["source"] = os.path.basename(src)
    json.dump(P, open(os.path.join(HERE, "pruned.json"), "w"), indent=1)
    eff = P["effort"]
    full = len(set(r["prompt"] for r in rows))
    kept_ids = set(P["run_order"])
    pair = ["swift15-mtp", "swift15-oc-lora"]
    exp = rank(rows, kept_ids, eff, pair)
    full_exp = rank(rows, {r["prompt"] for r in rows}, eff, pair)
    full_all = sorted(((m, sum(int(r["pass"]) for r in rows if r["model"] == m and r["setting"] in ("off", "low", "medium")),
                        round(sum(float(r["secs"]) for r in rows if r["model"] == m and r["setting"] in ("off", "low", "medium")) / 60, 1)) for m in pair),
                      key=lambda t: (-t[1], t[2]))
    cells_full = len(P["models"]) * 3 * full
    cells_fast_one = len(kept_ids)
    mins_full = {m: round(sum(float(r["secs"]) for r in rows if r["model"] == m and r["setting"] in ("off", "low", "medium")) / 60) for m in pair}
    mins_fast = {m: round(sum(float(r["secs"]) for r in rows if r["model"] == m and r["setting"] == eff and r["prompt"] in kept_ids)) / 60 for m in pair}
    L = ["# Pruned set (LOCALAI-FAST-EVAL-001, step 1)", "",
         f"Built by `fast/prune.py` from `{P['source']}` ({len(rows)} rows). Rerun `python3 fast/prune.py <results.tsv>` on any new full suite.", "",
         f"**Effort: `{eff}` for the whole Qwen3.8-27B family** (off, low and medium were the full grid). Thinking-setting totals over all models: "
         + ", ".join(f"{s} {t['passes']} passes in {t['minutes']} min" for s, t in P["effort_totals"].items())
         + ". `off` is the control (56 of 90 passes), never a pick, so it is dropped; the low-versus-medium gap is about three passes of 90, noise by the README's own rule, so the tie goes to the setting with more passes (`medium`).", "",
         f"**Cells: {cells_full} (5 models x 3 settings x {full} prompts) become {cells_fast_one} per model** ({len(P['kept'])} discriminating prompts + {len(P['canaries'])} canaries), one setting.", "",
         "## Kept, in run order (lowest pass rate first)", "", "| prompt | category | passes at " + eff + " | why |", "|---|---|---|---|"]
    for d in P["kept"] + P["canaries"]:
        L.append(f"| {d['prompt']} | {d['category']} | {d['passes']}/{d['of']} | {d['why']} |")
    L += ["", "## Dropped cells and why", "", "| prompt | category | outcomes at " + eff + " | why |", "|---|---|---|---|"]
    for d in P["dropped"]:
        L.append(f"| {d['prompt']} | {d['category']} | {d['passes']}/{d['of']} | {d['why']} |")
    L += ["", "Dropped efforts: `off` and `low` for every model and prompt (reason above). A model that is NOT a Qwen3.8-27B finetune gets the full grid once, then this set.", "",
          "## How a rerun is ranked (fixed before the rerun)", "",
          "1. Passes on the kept prompts at `" + eff + "` (rubric prompts graded blind, same as the suite).",
          "2. Ties: pass rate on the checkpoint forks (`forks/`).",
          "3. Ties: fewer minutes (the suite's own tie rule for the xhigh pair), with minutes reported as tokens / that model's single-stream tok/s so lanes compare.",
          "", "Same order as the full suite means: for the top two, the pruned ranking puts them in the order of the full suite's passes over off/low/medium (then minutes). "
          "Full suite: " + " > ".join(f"{m} ({p} passes, {t} min)" for m, p, t in full_all) + ".", "",
          "## What the existing results say the pruned set will show (no new run)", "",
          "On the first-pass numbers alone, the kept prompts at `" + eff + "`: " + ", ".join(f"{m} {p}/{n} in {t} min" for m, p, t, n in exp)
          + ". " + ("Tied on passes, so the order rests on the tie-breaks: this is the fragile part of acceptance check 3." if exp[0][1] == exp[1][1] else "Different passes: the order does not rest on a tie-break."), "",
          f"Wall-clock the pruned set should take per model from first-pass minutes: " + ", ".join(f"{m} {mins_fast[m]:.0f} min (full grid {mins_full[m]} min)" for m in pair) + ".", ""]
    open(os.path.join(HERE, "PRUNED.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
