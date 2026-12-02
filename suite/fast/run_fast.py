#!/usr/bin/env python3
"""Run the pruned set for one or more models: prompts in pruned.json order, one setting, with the early-stop bound.

  SUITE_URL=http://127.0.0.1:8111 SUITE_OUT=/path/fast-run SUITE_SANDBOX=docker SUITE_DOCKER="sudo docker" \
    python3 fast/run_fast.py --models swift15-mtp [--pick swift15-oc-lora --pick-tsv results/2026-12-01.tsv] [--setting medium]

Each prompt is one call of run.py (it resumes from SUITE_OUT/results.tsv, so a stop is harmless). With --pick, a model other
than the pick stops when the bound in stop_rule.py says it cannot catch the pick (the pick's results come from --pick-tsv,
whose cells were run by the full suite). Wall-clock per model goes to SUITE_OUT/fast-times.tsv.
"""
import argparse, csv, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stop_rule import decide


def results_for(out, model, setting):
    p = os.path.join(out, "results.tsv")
    got = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p), delimiter="\t"):
            if r["model"] == model and r["setting"] == setting:
                got[r["prompt"]] = None if r["pass"] == "" else int(r["pass"])
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--setting", default=None)
    ap.add_argument("--pick", default="")
    ap.add_argument("--pick-tsv", default="")
    a = ap.parse_args()
    P = json.load(open(os.path.join(HERE, "pruned.json")))
    setting = a.setting or P["effort"]
    order = P["run_order"]
    out = os.environ.get("SUITE_OUT", os.path.join(HERE, "..", "runs"))
    os.makedirs(out, exist_ok=True)
    pick_res = {}
    if a.pick and a.pick_tsv:
        for r in csv.DictReader(open(a.pick_tsv), delimiter="\t"):
            if r["model"] == a.pick and r["setting"] == setting:
                pick_res[r["prompt"]] = int(r["pass"]) if r["pass"] != "" else None
    for m in a.models.split(","):
        t0 = time.time()
        stopped = ""
        for pid in order:
            if m != a.pick and pick_res:
                stop, after, why = decide(order, results_for(out, m, setting), pick_res)
                if stop:
                    stopped = f"stopped after {after}: {why}"; print(m, stopped, flush=True); break
            rc = subprocess.call([sys.executable, os.path.join(HERE, "..", "run.py"), "--models", m, "--settings", setting, "--prompts", pid])
            if rc != 0:
                print(f"run.py exit {rc} on {m} {pid}; stopping", flush=True); sys.exit(rc)
        secs = time.time() - t0
        hdr = not os.path.exists(os.path.join(out, "fast-times.tsv"))
        with open(os.path.join(out, "fast-times.tsv"), "a") as f:
            if hdr: f.write("model\tsetting\twall_secs\tnote\n")
            f.write(f"{m}\t{setting}\t{secs:.0f}\t{stopped or 'all prompts run'}\n")
        print(f"{m}: {secs/60:.1f} min wall {stopped}", flush=True)


if __name__ == "__main__":
    main()
