# Reasoning suite: a broad model test, not one app

18 prompts in six kinds of work, scored per model and per reasoning setting on: right or wrong, thinking tokens, answer tokens, wall-clock minutes. Built after Sam Witteveen's side-by-side model videos (general reasoning, coding, logic, math, SVG), plus one job of our own (turning a short NEED.md into a step plan).

| Category | Prompts | How it is checked |
|---|---|---|
| reasoning | `r1-kvstore`, `r2-scaling`, `r3-abtest` | rubric of 6 points, 5 needed; graded blind by a model that sees every answer shuffled under random ids |
| coding | `c1-ratelimit`, `c2-toplayers`, `c3-calc` | hidden unit tests run in a sandbox with no network; all must pass |
| logic | `p1-benches`, `p2-knights`, `p3-grid` | answer key from a brute-force solver that proved the puzzle has exactly one solution (`tools/gen_logic.py`) |
| math | `m1-strings`, `m2-frog`, `m3-marbles` | exact integer, key by brute force and a second method (`tools/gen_math.py`) |
| svg | `s1-escapement`, `s2-drivetrain`, `s3-lighthouse` | well-formed, renders with rsvg-convert, not blank; a person judges the pictures |
| planner | `n1-photorename`, `n2-weatherlog`, `n3-linkcheck` | rubric like reasoning (the plan format and rules are in the prompt) |

Every prompt ends with a fixed answer contract (`FINAL: <integer>`, `FINAL: <json>`, one fenced python block, or raw `<svg>`). A missing or malformed contract is a clean fail.

## Files

- `prompts/<category>/<id>.md` the prompt; `<id>.check.py` the checker (or `<id>.rubric.json`); `<id>.right.txt` / `.wrong.txt` / `.bad.txt` hand-written answers the self-test feeds the checker.
- `selftest.py` checks that every checker passes its right answer and fails its wrong and malformed ones. `tools/make_grading_packets.py --selftest` and `tools/apply_grades.py` do the same for the rubric graders.
- `run.py` the runner: streams each request, closes it at the 20-minute cap, counts thinking and answer tokens through the server's tokenizer, appends one row per cell to `results.tsv`, resumes where it stopped.
- `tools/make_grading_packets.py`, `tools/apply_grades.py` blind grading of the rubric prompts; `tools/report.py` the tables.
- `image/Dockerfile.render` the image that renders SVG; the python sandbox uses a stock `python:3.13-slim`.

## Settings

`off` (thinking off), `low`, `medium`, `xhigh` (reasoning effort passed per request in `chat_template_kwargs`). One sampling line per setting, the same for every model: off `temp 0.7, top_p 0.8, top_k 20, presence 1.5`; thinking `temp 1.0, top_p 0.95, top_k 20, presence 0`. Thinking budget 8192 tokens (low, medium) or 20000 (xhigh), then the server inserts "Thinking time is up. Write the answer now." A cell that uses the whole budget is marked with `*`. Time cap 20 minutes a cell; a cap hit is a fail shown as `C`. Seed 7. One run per cell: treat a difference of one prompt as noise.

## Running it

```
SUITE_URL=http://HOST:PORT SUITE_OUT=./runs SUITE_SANDBOX=docker SUITE_DOCKER="sudo docker" \
  python3 run.py --models modelA,modelB --settings off,low,medium
```
The server must expose, for each model, an entry `<model>-su` (and `<model>-sx` for xhigh) that holds the weights and the reasoning budget but no sampling or thinking flags; the runner sends those per request. Needs only the Python standard library on the run host, docker for the sandbox and renderer.

## Limits

One server line, one run per cell, 18 prompts: a screening test, not a leaderboard. Rubric grading is by a model and carries its own noise. The hidden tests and keys are in this repository; a model trained on it would score well, so do not train on it.
