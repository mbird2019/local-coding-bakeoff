#!/usr/bin/env python3
"""Generate the three logic puzzles of the suite, each with a PROVED unique answer.

Run:  python3 tools/gen_logic.py   (writes prompts/logic/*.md and *.key.json)
Deterministic (fixed seeds).  Every puzzle is solved by brute force; a puzzle is
kept only when the solver finds exactly one solution, and clues that are not
needed for uniqueness are dropped.  The prompt text never contains the answer.
"""
import itertools, json, os, random, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prompts", "logic")

# ---------------------------------------------------------------- puzzle 1: five benches, three attributes
NAMES = {
    "researcher": ["Ines", "Joao", "Kenji", "Lara", "Marek"],
    "instrument": ["spectrometer", "centrifuge", "microscope", "sequencer", "autoclave"],
    "sample": ["basalt", "plasma", "resin", "lichen", "brine"],
}
ATTRS = list(NAMES)


def bench_clues(sol):
    """All true clues for solution sol: sol[attr][item] = bench 1..5."""
    clues = []
    items = [(a, i) for a in ATTRS for i in NAMES[a]]
    for (a, x), (b, y) in itertools.permutations(items, 2):
        if a == b and x == y:
            continue
        px, py = sol[a][x], sol[b][y]
        if (a, x) < (b, y):
            if px == py and a != b:
                clues.append(("same", (a, x), (b, y)))
            if px != py and a != b:
                clues.append(("notsame", (a, x), (b, y)))
            if abs(px - py) == 1:
                clues.append(("adjacent", (a, x), (b, y)))
        if px + 1 == py:
            clues.append(("immleft", (a, x), (b, y)))
        if px < py:
            clues.append(("left", (a, x), (b, y)))
        if abs(px - py) == 2 and (a, x) < (b, y):
            clues.append(("gap2", (a, x), (b, y)))
    for (a, x) in items:
        clues.append(("at", (a, x), sol[a][x]))
        clues.append(("notat", (a, x), (sol[a][x] % 5) + 1))
    return clues


def holds(cl, pos):
    k = cl[0]
    if k == "at":
        return pos[cl[1]] == cl[2]
    if k == "notat":
        return pos[cl[1]] != cl[2]
    p, q = pos[cl[1]], pos[cl[2]]
    return {"same": p == q, "notsame": p != q, "adjacent": abs(p - q) == 1,
            "immleft": p + 1 == q, "left": p < q, "gap2": abs(p - q) == 2}[k]


def count_bench(clues, limit=2):
    perms = list(itertools.permutations(range(1, 6)))
    n = 0
    sols = []
    A0, A1, A2 = ATTRS
    for p0 in perms:
        pos = {(A0, NAMES[A0][i]): p0[i] for i in range(5)}
        c0 = [c for c in clues if all(t[0] == A0 for t in c[1:] if isinstance(t, tuple))]
        if not all(holds(c, pos) for c in c0):
            continue
        for p1 in perms:
            for i in range(5):
                pos[(A1, NAMES[A1][i])] = p1[i]
            c1 = [c for c in clues if all(t[0] in (A0, A1) for t in c[1:] if isinstance(t, tuple))
                  and any(t[0] == A1 for t in c[1:] if isinstance(t, tuple))]
            if not all(holds(c, pos) for c in c1):
                continue
            for p2 in perms:
                for i in range(5):
                    pos[(A2, NAMES[A2][i])] = p2[i]
                c2 = [c for c in clues if any(t[0] == A2 for t in c[1:] if isinstance(t, tuple))]
                if all(holds(c, pos) for c in c2):
                    n += 1
                    sols.append(dict(pos))
                    if n >= limit:
                        return n, sols
    return n, sols


def text_item(it):
    a, x = it
    return {"researcher": x, "instrument": f"the {x}", "sample": f"the {x} sample"}[a]


def text_clue(cl):
    k = cl[0]
    if k == "at":
        return f"{text_item(cl[1])} is at bench {cl[2]}.".capitalize()
    if k == "notat":
        return f"{text_item(cl[1])} is not at bench {cl[2]}.".capitalize()
    a, b = text_item(cl[1]), text_item(cl[2])
    t = {"same": f"{a} and {b} are at the same bench.",
         "notsame": f"{a} and {b} are not at the same bench.",
         "adjacent": f"{a} and {b} are at neighbouring benches (next to each other, either order).",
         "immleft": f"{a} is at the bench immediately to the left of {b} (bench number one lower).",
         "left": f"{a} is at a bench somewhere to the left of {b} (lower number, not necessarily next to it).",
         "gap2": f"{a} and {b} are exactly two benches apart (either order)."}[k]
    return t[0].upper() + t[1:]


def make_benches(seed):
    rnd = random.Random(seed)
    sol = {a: dict(zip(NAMES[a], rnd.sample(range(1, 6), 5))) for a in ATTRS}
    pool = bench_clues(sol)
    rnd.shuffle(pool)
    chosen = []
    for cl in pool:
        chosen.append(cl)
        if len(chosen) >= 6 and count_bench(chosen)[0] == 1:
            break
    # prune
    i = 0
    while i < len(chosen):
        trial = chosen[:i] + chosen[i + 1:]
        if count_bench(trial)[0] == 1:
            chosen = trial
        else:
            i += 1
    n, _ = count_bench(chosen, limit=3)
    assert n == 1, n
    return sol, chosen


# ---------------------------------------------------------------- puzzle 2: knights and knaves
PEOPLE = list("ABCDEFGH")


def kk_eval(st, assign):
    """truth value of statement st under assign (dict person->True if knight)."""
    k = st[0]
    if k == "knight":
        return assign[st[1]]
    if k == "knave":
        return not assign[st[1]]
    if k == "same":
        return assign[st[1]] == assign[st[2]]
    if k == "diff":
        return assign[st[1]] != assign[st[2]]
    if k == "anyknave":
        return (not assign[st[1]]) or (not assign[st[2]])
    if k == "bothknight":
        return assign[st[1]] and assign[st[2]]
    if k == "exactknaves":
        return sum(1 for p in PEOPLE if not assign[p]) == st[1]
    if k == "atleastknights":
        return sum(1 for p in PEOPLE if assign[p]) >= st[1]
    raise ValueError(k)


def kk_text(st):
    k = st[0]
    st = tuple(st) + (None, None)
    return {"knight": f"{st[1]} is a knight.", "knave": f"{st[1]} is a knave.",
            "same": f"{st[1]} and {st[2]} are the same type (both knights or both knaves).",
            "diff": f"{st[1]} and {st[2]} are different types (one knight, one knave).",
            "anyknave": f"At least one of {st[1]} and {st[2]} is a knave.",
            "bothknight": f"{st[1]} and {st[2]} are both knights.",
            "exactknaves": f"Exactly {st[1]} of the eight of us are knaves.",
            "atleastknights": f"At least {st[1]} of the eight of us are knights."}[k]


def kk_solutions(stmts):
    sols = []
    for bits in itertools.product([True, False], repeat=8):
        a = dict(zip(PEOPLE, bits))
        if all(kk_eval(st, a) == a[p] for p, st in stmts.items()):
            sols.append(a)
    return sols


def make_knights(seed):
    rnd = random.Random(seed)
    while True:
        stmts = {}
        for p in PEOPLE:
            others = [q for q in PEOPLE if q != p]
            kind = rnd.choice(["knight", "knave", "same", "diff", "anyknave", "bothknight", "exactknaves", "atleastknights"])
            if kind in ("knight", "knave"):
                st = (kind, rnd.choice(others))
            elif kind in ("same", "diff", "anyknave", "bothknight"):
                x, y = rnd.sample(others, 2)
                st = (kind, x, y)
            elif kind == "exactknaves":
                st = (kind, rnd.randint(2, 6))
            else:
                st = (kind, rnd.randint(2, 6))
            stmts[p] = st
        sols = kk_solutions(stmts)
        if len(sols) == 1 and 3 <= sum(1 for v in sols[0].values() if not v) <= 5:
            kinds = {s[0] for s in stmts.values()}
            if len(kinds) >= 6:
                return stmts, sols[0]


# ---------------------------------------------------------------- puzzle 3: 5x5 Futoshiki
def futo_count(givens, ineq, limit=2):
    """givens {(r,c):v}; ineq list of ((r,c),(r2,c2)) meaning cell1 < cell2."""
    grid = [[0] * 5 for _ in range(5)]
    cnt = [0]
    sols = []
    cells = [(r, c) for r in range(5) for c in range(5)]

    def ok(r, c, v):
        for i in range(5):
            if i != c and grid[r][i] == v:
                return False
            if i != r and grid[i][c] == v:
                return False
        for a, b in ineq:
            va = v if a == (r, c) else grid[a[0]][a[1]]
            vb = v if b == (r, c) else grid[b[0]][b[1]]
            if (a == (r, c) or b == (r, c)) and va and vb and not va < vb:
                return False
        return True

    def rec(i):
        if cnt[0] >= limit:
            return
        if i == 25:
            cnt[0] += 1
            sols.append([row[:] for row in grid])
            return
        r, c = cells[i]
        vals = [givens[(r, c)]] if (r, c) in givens else range(1, 6)
        for v in vals:
            if ok(r, c, v):
                grid[r][c] = v
                rec(i + 1)
                grid[r][c] = 0

    rec(0)
    return cnt[0], sols


def make_futoshiki(seed):
    rnd = random.Random(seed)
    base = [[(r + c) % 5 + 1 for c in range(5)] for r in range(5)]
    rows = rnd.sample(range(5), 5)
    cols = rnd.sample(range(5), 5)
    syms = rnd.sample(range(1, 6), 5)
    sol = [[syms[base[rows[r]][cols[c]] - 1] for c in range(5)] for r in range(5)]
    cand = []
    for r in range(5):
        for c in range(5):
            if c < 4:
                cand.append(((r, c), (r, c + 1)) if sol[r][c] < sol[r][c + 1] else ((r, c + 1), (r, c)))
            if r < 4:
                cand.append(((r, c), (r + 1, c)) if sol[r][c] < sol[r + 1][c] else ((r + 1, c), (r, c)))
    rnd.shuffle(cand)
    ineq = cand[:14]
    givens = {}
    cells = [(r, c) for r in range(5) for c in range(5)]
    rnd.shuffle(cells)
    for rc in cells[:3]:
        givens[rc] = sol[rc[0]][rc[1]]
    guard = 0
    while futo_count(givens, ineq)[0] != 1:
        extra = [rc for rc in cells if rc not in givens]
        rc = extra[guard % len(extra)]
        givens[rc] = sol[rc[0]][rc[1]]
        guard += 1
    # prune givens then inequalities
    for rc in list(givens):
        trial = {k: v for k, v in givens.items() if k != rc}
        if futo_count(trial, ineq)[0] == 1:
            givens = trial
    for e in list(ineq):
        trial = [x for x in ineq if x != e]
        if futo_count(givens, trial)[0] == 1:
            ineq = trial
    n, s = futo_count(givens, ineq, limit=3)
    assert n == 1 and s[0] == sol
    return sol, givens, ineq


# ---------------------------------------------------------------- writing
CONTRACT = ("\n\nWork it out however you like. Your reply must END with one line in exactly this form "
            "(the line is read by a program, so keep to the format):\n\n`FINAL: ` followed by {what}\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    # --- p1
    sol, clues = make_benches(7)
    texts = [text_clue(c) for c in clues]
    random.Random(1).shuffle(texts)
    md = ("Five researchers each work at their own bench in a row of five benches, numbered 1 to 5 from left to right. "
          "Each researcher uses a different instrument and is handling a different sample.\n\n"
          f"Researchers: {', '.join(NAMES['researcher'])}.\nInstruments: {', '.join(NAMES['instrument'])}.\n"
          f"Samples: {', '.join(NAMES['sample'])}.\n\nClues:\n\n" + "\n".join(f"{i + 1}. {t}" for i, t in enumerate(texts)) +
          "\n\nDetermine which researcher, instrument and sample is at each bench, and check that no other arrangement fits the clues."
          + CONTRACT.format(what="a JSON object with the key \"1\" to \"5\" for the benches, each holding a list of three strings "
                            "[researcher, instrument, sample] using the exact words above (instrument and sample without 'the'/'sample'), "
                            "for example `FINAL: {\"1\": [\"Ines\", \"autoclave\", \"resin\"], \"2\": [...], ...}`"))
    key = {str(b): [next(x for x in NAMES[a] if sol[a][x] == b) for a in ATTRS] for b in range(1, 6)}
    open(os.path.join(OUT, "p1-benches.md"), "w").write(md)
    json.dump({"answer": key, "n_clues": len(clues), "solutions_found": 1}, open(os.path.join(OUT, "p1-benches.key.json"), "w"), indent=1)
    # --- p2
    stmts, ksol = make_knights(11)
    md = ("On an island every inhabitant is either a knight, who always tells the truth, or a knave, who always lies. "
          "Eight inhabitants, A, B, C, D, E, F, G and H, each make one statement:\n\n" +
          "\n".join(f"- {p} says: \"{kk_text(stmts[p])}\"" for p in PEOPLE) +
          "\n\nDetermine who is a knight and who is a knave, and check that there is exactly one consistent answer."
          + CONTRACT.format(what="a JSON object mapping each of the letters A to H to \"knight\" or \"knave\", "
                            "for example `FINAL: {\"A\": \"knight\", \"B\": \"knave\", ...}`"))
    open(os.path.join(OUT, "p2-knights.md"), "w").write(md)
    json.dump({"answer": {p: ("knight" if ksol[p] else "knave") for p in PEOPLE}, "solutions_found": 1,
               "statements": {p: list(stmts[p]) for p in PEOPLE}}, open(os.path.join(OUT, "p2-knights.key.json"), "w"), indent=1)
    # --- p3
    fs, givens, ineq = make_futoshiki(5)
    rc = lambda t: f"r{t[0] + 1}c{t[1] + 1}"
    md = ("Fill a 5 by 5 grid with the numbers 1 to 5 so that every row and every column contains each number exactly once. "
          "Cells are named by row and column, r1c1 being the top-left cell and r5c5 the bottom-right cell.\n\n"
          "Given numbers:\n\n" + "\n".join(f"- {rc(k)} = {v}" for k, v in sorted(givens.items())) +
          "\n\nInequalities (the two cells of each line are next to each other, in the same row or the same column; the number in the first cell is smaller than the number in the second):\n\n" +
          "\n".join(f"- {rc(a)} < {rc(b)}" for a, b in sorted(ineq)) +
          "\n\nFind the grid, and check that it is the only one."
          + CONTRACT.format(what="the grid as a JSON list of five rows, each a list of five integers, "
                            "for example `FINAL: [[1,2,3,4,5],[...],...]`"))
    open(os.path.join(OUT, "p3-grid.md"), "w").write(md)
    json.dump({"answer": fs, "solutions_found": 1}, open(os.path.join(OUT, "p3-grid.key.json"), "w"))
    print("clues p1:", len(clues), "| p2 knaves:", sum(1 for v in ksol.values() if not v), "| p3 givens/ineq:", len(givens), len(ineq))


if __name__ == "__main__":
    main()
