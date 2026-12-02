# Pruned set (LOCALAI-FAST-EVAL-001, step 1)

Built by `fast/prune.py` from `2026-12-01.tsv` (282 rows). Rerun `python3 fast/prune.py <results.tsv>` on any new full suite.

**Effort: `medium` for the whole Qwen3.8-27B family** (off, low and medium were the full grid). Thinking-setting totals over all models: low 76 passes in 397.2 min, medium 79 passes in 401.3 min. `off` is the control (56 of 90 passes), never a pick, so it is dropped; the low-versus-medium gap is about three passes of 90, noise by the README's own rule, so the tie goes to the setting with more passes (`medium`).

**Cells: 270 (5 models x 3 settings x 18 prompts) become 8 per model** (6 discriminating prompts + 2 canaries), one setting.

## Kept, in run order (lowest pass rate first)

| prompt | category | passes at medium | why |
|---|---|---|---|
| r1-kvstore | reasoning | 2/5 | discriminates: 2 of 5 models pass at medium |
| n2-weatherlog | planner | 2/5 | discriminates: 2 of 5 models pass at medium |
| p3-grid | logic | 3/5 | discriminates: 3 of 5 models pass at medium |
| n3-linkcheck | planner | 4/5 | discriminates: 4 of 5 models pass at medium |
| m1-strings | math | 4/5 | discriminates: 4 of 5 models pass at medium |
| c1-ratelimit | coding | 4/5 | discriminates: 4 of 5 models pass at medium |
| s3-lighthouse | svg | 5/5 | all 5 models pass at medium: ranks nothing; KEPT as canary (cheapest all-pass of its category, which has no discriminating prompt) |
| m3-marbles | math | 5/5 | all 5 models pass at medium: ranks nothing; KEPT as canary (cheapest all-pass overall) |

## Dropped cells and why

| prompt | category | outcomes at medium | why |
|---|---|---|---|
| r2-scaling | reasoning | 5/5 | all 5 models pass at medium: ranks nothing |
| r3-abtest | reasoning | 5/5 | all 5 models pass at medium: ranks nothing |
| c2-toplayers | coding | 5/5 | all 5 models pass at medium: ranks nothing |
| c3-calc | coding | 5/5 | all 5 models pass at medium: ranks nothing |
| p1-benches | logic | 5/5 | all 5 models pass at medium: ranks nothing |
| p2-knights | logic | 5/5 | all 5 models pass at medium: ranks nothing |
| m2-frog | math | 5/5 | all 5 models pass at medium: ranks nothing |
| s1-escapement | svg | 5/5 | all 5 models pass at medium: ranks nothing |
| s2-drivetrain | svg | 5/5 | all 5 models pass at medium: ranks nothing |
| n1-photorename | planner | 5/5 | all 5 models pass at medium: ranks nothing |

Dropped efforts: `off` and `low` for every model and prompt (reason above). A model that is NOT a Qwen3.8-27B finetune gets the full grid once, then this set.

## How a rerun is ranked (fixed before the rerun)

1. Passes on the kept prompts at `medium` (rubric prompts graded blind, same as the suite).
2. Ties: pass rate on the checkpoint forks (`forks/`).
3. Ties: fewer minutes (the suite's own tie rule for the xhigh pair), with minutes reported as tokens / that model's single-stream tok/s so lanes compare.

Same order as the full suite means: for the top two, the pruned ranking puts them in the order of the full suite's passes over off/low/medium (then minutes). Full suite: swift15-mtp (45 passes, 180.3 min) > swift15-oc-lora (44 passes, 334.9 min).

## What the existing results say the pruned set will show (no new run)

On the first-pass numbers alone, the kept prompts at `medium`: swift15-mtp 7/8 in 36.6 min, swift15-oc-lora 7/8 in 60.1 min. Tied on passes, so the order rests on the tie-breaks: this is the fragile part of acceptance check 3.

Wall-clock the pruned set should take per model from first-pass minutes: swift15-mtp 37 min (full grid 180 min), swift15-oc-lora 60 min (full grid 335 min).
