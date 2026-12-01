#!/usr/bin/env python3
"""Build the results page (one self-contained HTML file).   page.py RUNDIR OUT.html [DATE]"""
import base64, collections, csv, html, os, sys

CATS = [("reasoning", "General reasoning", "rubric, graded blind"), ("coding", "Coding", "hidden unit tests"),
        ("logic", "Logic puzzles", "one proved solution"), ("math", "Multi-step math", "exact number"),
        ("svg", "SVG drawing", "renders; judge the pictures"), ("planner", "Planner (our job)", "rubric, graded blind")]
SETS = ["off", "low", "medium", "xhigh"]
E = html.escape


def main(rundir, out, date):
    rows = list(csv.DictReader(open(os.path.join(rundir, "results.tsv")), delimiter="\t"))
    models = list(dict.fromkeys(r["model"] for r in rows))
    sets = [s for s in SETS if any(r["setting"] == s for r in rows)]
    cell = {(r["model"], r["setting"], r["prompt"]): r for r in rows}
    byms = collections.defaultdict(list)
    for r in rows:
        byms[(r["model"], r["setting"])].append(r)

    def stats(m, s):
        rs = byms.get((m, s), [])
        if not rs: return None
        return dict(n=len(rs), ok=sum(r["pass"] == "1" for r in rs), un=sum(r["pass"] == "" for r in rs),
                    cap=sum(r["status"] == "cap" for r in rs), bud=sum(r["budget_hit"] == "1" for r in rs),
                    th=sum(int(r["think_tok"]) for r in rs) / len(rs), mins=sum(float(r["secs"]) for r in rs) / 60)

    # verdict: cheapest setting within one pass of the model's best (one pass is noise)
    verdict = {}
    for m in models:
        st = {s: stats(m, s) for s in ("off", "low", "medium") if stats(m, s)}
        if not st: continue
        best = max(v["ok"] for v in st.values())
        pick = min((s for s, v in st.items() if v["ok"] >= best - 1), key=lambda s: st[s]["mins"])
        verdict[m] = (pick, best, st)

    h = []
    A = h.append
    A(f"""<title>Qwen3.8 Reasoning Suite</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root{{--bg:#f6f7f5;--panel:#ffffff;--fg:#1c2422;--mut:#5d6b67;--line:#d9dfdc;--acc:#0e6b5c;--ok:#1d7a46;--okbg:#e1f2e8;--bad:#a63a2b;--badbg:#f7e4e0;--warn:#8a6100;--warnbg:#f6ecd0;--mono:ui-monospace,"JetBrains Mono",Menlo,monospace;--sans:Inter,system-ui,sans-serif}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#121816;--panel:#1a2320;--fg:#e4ebe8;--mut:#93a39e;--line:#2e3b37;--acc:#4fc3a8;--ok:#6fd397;--okbg:#17342a;--bad:#f08a78;--badbg:#3b2220;--warn:#e4bb5a;--warnbg:#38301a;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#121816;--panel:#1a2320;--fg:#e4ebe8;--mut:#93a39e;--line:#2e3b37;--acc:#4fc3a8;--ok:#6fd397;--okbg:#17342a;--bad:#f08a78;--badbg:#3b2220;--warn:#e4bb5a;--warnbg:#38301a;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 var(--sans);padding-block:28px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:1100px;margin:0 auto;display:flex;flex-direction:column;gap:30px}}
h1{{font-size:1.9rem;line-height:1.15;margin:0;text-wrap:balance}} h2{{font-size:1.2rem;margin:0 0 4px}} p{{margin:0;max-width:68ch}}
.sub{{color:var(--mut)}} .scroll{{overflow-x:auto;border:1px solid var(--line);border-radius:6px;background:var(--panel)}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:13.5px}}
th,td{{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}} th{{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--mut);font-weight:600}}
tr:last-child td{{border-bottom:0}} td.n,th.n{{text-align:right}}
.chip{{display:inline-block;min-width:1.6em;text-align:center;border-radius:4px;padding:1px 6px;font:600 12px var(--mono)}}
.Y{{background:var(--okbg);color:var(--ok)}} .n_{{background:var(--badbg);color:var(--bad)}} .C,.L{{background:var(--warnbg);color:var(--warn)}} .q{{background:var(--line);color:var(--mut)}}
.sm{{color:var(--mut);font:11.5px var(--mono);margin-left:5px}}
.verdict{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}}
.v{{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px 14px;display:flex;flex-direction:column;gap:4px}}
.v b{{font-size:1.05rem}} .v .big{{font:600 1.5rem var(--mono);color:var(--acc)}}
.gal{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}}
.gal figure{{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:6px;overflow:hidden}}
.gal img{{display:block;width:100%;height:auto;background:#fff}} .gal figcaption{{padding:6px 9px;font:12px var(--mono);color:var(--mut)}}
.miss{{display:flex;align-items:center;justify-content:center;aspect-ratio:4/3;padding:10px;font-size:12px;color:var(--bad);text-align:center}}
.key{{font-size:13px;color:var(--mut)}} code{{font-family:var(--mono);font-size:12.5px}}
</style>
<main>
<header><p class="sub" style="font:12px var(--mono);letter-spacing:.06em;text-transform:uppercase">Local coding-model bake-off, suite results, {E(date)}</p>
<h1>Which Qwen3.8-27B fine-tune, and how much thinking, is worth the minutes on our cards?</h1></header>
<section><p>18 prompts in six kinds of work, run on one pair of older workstation GPUs (A2000 12 GB with an RTX 4000 8 GB, 13 to 24 tokens per second), same server line for every model. For each setting a model gets the same 18 prompts once. One prompt of difference is noise. A cell that ran 20 minutes was stopped and counts as a fail (C).</p></section>""")
    A("""<section><h2>What it says</h2><ul style='margin:6px 0 0;padding-left:1.2em;display:flex;flex-direction:column;gap:6px;max-width:72ch'>
<li>Turn thinking on. With it off, models passed 5 of 15 coding prompts and 2 of 15 planner prompts; with low or medium they passed 13 to 14 and 10 to 11. Math and SVG did not care.</li>
<li>Low and medium cost about the same (3,000 to 4,500 thinking tokens) and passed within a prompt of each other. Medium for coding and planning, low for the rest.</li>
<li>xhigh on logic and math, for the top two models, gained nothing over medium: swift15-nt-mtp passed 6 of 6 at medium and at xhigh, swift15-oc-lora 5 of 6 at both, with one 20-minute cap. It took up to 1.8 times the minutes.</li>
<li>Passes over the 54 cells at off, low and medium: swift15-nt-mtp 45, swift15-oc-lora 44, qwenpi 42, qwen38 41, thinkcap38 39. One prompt is noise, so the first two tie on quality. swift15-nt-mtp has the MTP draft and ran in about 55 percent of the minutes (71 against 123 at medium).</li>
<li>This suite has no agentic check (a model editing a real repo with tools), so it does not change the current pick. The old opencode bench confirms swift15-nt-mtp at medium before any switch.</li></ul></section>""")
    A("<section><h2>Which setting to use</h2><p class='sub' style='margin-bottom:10px'>The cheapest of off, low and medium that is within one pass of that model's best.</p><div class='verdict'>")
    for m, (pick, best, st) in verdict.items():
        v = st[pick]
        A(f"<div class='v'><span class='sub'>{E(m)}</span><span class='big'>{E(pick)}</span><span>{v['ok']} of {v['n']} passed, {v['mins']:.0f} min in all</span><span class='sub'>best seen {best}; "
          + ", ".join(f"{s} {st[s]['ok']}/{st[s]['mins']:.0f}m" for s in st) + "</span></div>")
    A("</div></section>")
    A("<section><h2>Summary</h2><p class='sub' style='margin-bottom:10px'>Passed over all prompts of the setting, mean thinking tokens per prompt, total minutes.</p><div class='scroll'><table><thead><tr><th>Model</th><th>Setting</th><th class='n'>Passed</th><th class='n'>Caps</th><th class='n'>Budget used up</th><th class='n'>Thinking tok</th><th class='n'>Minutes</th></tr></thead><tbody>")
    for m in models:
        for s in sets:
            v = stats(m, s)
            if v: A(f"<tr><td>{E(m)}</td><td>{s}</td><td class='n'>{v['ok']}/{v['n']}{' +%d ungraded' % v['un'] if v['un'] else ''}</td><td class='n'>{v['cap']}</td><td class='n'>{v['bud']}</td><td class='n'>{v['th']:.0f}</td><td class='n'>{v['mins']:.0f}</td></tr>")
    A("</tbody></table></div></section>")
    for cat, title, how in CATS:
        ps = sorted({r["prompt"] for r in rows if r["category"] == cat})
        if not ps: continue
        A(f"<section><h2>{E(title)}</h2><p class='sub' style='margin-bottom:10px'>{E(how)}. Each cell: result, thinking tokens, minutes. <span class='key'>Y pass, n fail, C 20-minute cap, L ran out of output length, ? not graded; * thinking budget used up.</span></p><div class='scroll'><table><thead><tr><th>Model</th><th>Setting</th>"
          + "".join(f"<th>{E(p)}</th>" for p in ps) + "<th class='n'>Passed</th></tr></thead><tbody>")
        for m in models:
            for s in sets:
                cs = [cell.get((m, s, p)) for p in ps]
                if not any(cs): continue
                tds = []
                for c in cs:
                    if c is None: tds.append("<td>-</td>"); continue
                    if c["status"] == "cap": k, cls = "C", "C"
                    elif c["pass"] == "": k, cls = "?", "q"
                    elif c["pass"] == "1": k, cls = "Y", "Y"
                    else: k, cls = ("L", "L") if c["status"] == "len" else ("n", "n_")
                    tds.append(f"<td><span class='chip {cls}' title=\"{E(c['why'])}\">{k}{'*' if c['budget_hit'] == '1' else ''}</span><span class='sm'>{int(c['think_tok'])}t {float(c['secs']) / 60:.1f}m</span></td>")
                A(f"<tr><td>{E(m)}</td><td>{s}</td>{''.join(tds)}<td class='n'>{sum(1 for c in cs if c and c['pass'] == '1')}/{len(ps)}</td></tr>")
        A("</tbody></table></div></section>")
    # SVG gallery
    sv = sorted({r["prompt"] for r in rows if r["category"] == "svg"})
    if sv:
        A("<section><h2>SVG gallery</h2><p class='sub' style='margin-bottom:10px'>What the checker rendered. A pass here only means it drew something; judge the pictures yourself.</p>")
        for p in sv:
            A(f"<h2 style='margin-top:14px;font-size:1rem'>{E(p)}</h2><div class='gal'>")
            for m in models:
                for s in sets:
                    c = cell.get((m, s, p))
                    if not c: continue
                    png = os.path.join(rundir, "png", m, s, p + ".png")
                    cap = f"{m} / {s}"
                    if os.path.exists(png):
                        A(f"<figure><img loading='lazy' alt='{E(cap)}' src='data:image/png;base64,{base64.b64encode(open(png, 'rb').read()).decode()}'><figcaption>{E(cap)}</figcaption></figure>")
                    else:
                        A(f"<figure><div class='miss'>{E(c['why'])}</div><figcaption>{E(cap)}</figcaption></figure>")
            A("</div>")
        A("</section>")
    A("<section><p class='sub'>Method, prompts, hidden tests and answer keys: the <code>suite</code> folder of the local-coding-bakeoff repository. One run per cell, one server line, 18 prompts: a screening test, not a leaderboard.</p></section></main>")
    open(out, "w").write("\n".join(h))


main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
