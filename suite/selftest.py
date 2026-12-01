#!/usr/bin/env python3
"""Acceptance check 1: every checker passes its hand-written right answer and fails its wrong one
(and fails cleanly, without raising, on a malformed answer).  Files next to each prompt:
  <id>.right.txt  <id>.wrong.txt  [<id>.bad.txt]   (rubric prompts are covered by tools/grade_selftest.md)
Usage: python3 selftest.py [id-substring]"""
import glob, importlib.util, json, os, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

def load(path):
    spec = importlib.util.spec_from_file_location("chk_" + os.path.basename(path).replace(".", "_"), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main():
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    bad = 0
    n = 0
    for chk in sorted(glob.glob(os.path.join(ROOT, "prompts", "*", "*.check.py"))):
        base = chk[:-len(".check.py")]
        pid = os.path.basename(base)
        if want not in pid:
            continue
        m = load(chk)
        def run(kind):
            p = f"{base}.{kind}.txt"
            if not os.path.exists(p):
                return None
            t = time.time()
            try:
                ok, why = m.check(open(p).read(), {})
            except Exception as e:
                return ("CRASH", repr(e))
            return (ok, why, round(time.time() - t, 1))
        res = {k: run(k) for k in ("right", "wrong", "wrong2", "bad")}
        line = []
        for k, expect in (("right", True), ("wrong", False), ("wrong2", False), ("bad", False)):
            r = res[k]
            if r is None:
                if k not in ("bad", "wrong2"):
                    line.append(f"{k}: MISSING"); bad += 1
                continue
            good = r[0] is expect
            n += 1
            if not good:
                bad += 1
            line.append(f"{k}: {'ok' if good else 'FAIL'} (checker said {r[0]}: {r[1]})")
        print(f"{pid:14s} " + " | ".join(line))
    print(f"\n{n} checks, {bad} failures")
    sys.exit(1 if bad else 0)

main()
