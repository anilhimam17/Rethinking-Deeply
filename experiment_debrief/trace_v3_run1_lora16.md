# Trace V3 Run-1 (Lora_1, r16)

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `v3_run1_lora16` | `0.17_run4` | 87 solvable (`analysis_logs/lora1/eval_solvable_task_ids.txt`) | <ul><li>Run4 bundle + `adapter: main_lora` (the only diff in `agent.yaml`, prompt and configs)</li><li>Lora_1: rejection-sampling SFT, r16 / alpha 32, all 7 language-model projections, QLoRA over `unsloth/gemma-4-31B-it-qat-q4_0-unquantized`, epoch 2 of 3 (held-out loss 0.0995)</li><li>61 train traces from 37 tasks (V1 runs 0.15_run1, 0.17_run1–4)</li><li>Thinking 1024, 60 calls / 80 turns / 7 min / 300 s</li></ul> | not submitted | **0.379 (33/87)** vs Run4 0.402 (35/87) |

Numbers come from `notebooks/experiment_analyzer.ipynb` (`EXPERIMENT = "v3_run1_lora16"`,
`PARENT = "0.17_run4"`) plus trace queries on both runs, restricted to the same 87 tasks.
Adapter applied on the server: verified before the run (held-out teacher-forced loss 0.1226 base
vs 0.0589 `main_lora`).

## Verdict

**Lora_1 is not ahead: −2 net (4 gained, 6 lost, McNemar p = 0.75), and it is 13% slower.**
The score change is noise; the slowdown and the behaviour shift are not, and both point the
wrong way. Per the endgame plan's 29 Nov gate, final picks lean on V1.

## Mechanism

| Metric (same 87 tasks) | Run4 | V3 | Change |
|---|---|---|---|
| Resolved | 35 | 33 | −2 |
| Session timeouts | 23 | 34 | **+11** |
| Never edited (`no_patch`) | 13 | 17 | +4 |
| Median call of first source edit | 12.5 | 16.0 | +3.5 calls later |
| Median time of first source edit | 143 s | 159 s | +16 s |
| LLM calls per task (mean) | 32.5 | 32.6 | same |
| Output tokens per task (mean) | 8,355 | 8,709 | +4% |
| Model time per 1k output tokens | 34.2 s | 37.3 s | **+9%** |
| Agent time per task (mean) | 291 s | 329 s | **+13%** |
| Tool misuse rate | 2.1% | 2.1% | same (tool-call format intact) |

1. **LoRA serving overhead, about +9% per output token.** Same number of model calls, slightly
   more tokens, each one slower. This is the cost of the LoRA path in vLLM; it applies to every
   call whatever the adapter learned.
2. **The adapter explores longer before editing.** The first edit moved 3.5 calls later, and 5 of
   the 6 lost tasks never edited (4 of them ended on the clock with no patch). In this run, a first
   edit by call 10 resolves 68% of tasks; after call 15 it resolves 27–30%.
3. **It did not even keep its own training tasks.** Of the 87, 37 were in the SFT set:
   trained 31 → 27 (+2 / −6), untrained 4 → 6 (+2 / −0). Both untrained gains (`fastapi_14419`,
   `fastapi_14616`) are tasks resolved in only 2 of 9 runs, i.e. luck-level.

So the SFT moved the loss (held-out 0.12 → 0.06) without moving behaviour in a useful direction,
and the serving cost converted directly into timeouts.

## LB and budget implications

- Run4 took 11.29 h for 129 tasks locally. +13% projects **~12.7 h: over the 12 h cap** if the LB
  task count and speed match local. Do not submit this bundle to the LB.
- The archived bundle still holds `sub_agents/code_analyzer.yaml` and `prompts/analyzer.md`
  (audit flags them). Delete them in any future bundle.
- Not archived: the vLLM LoRA settings (`max_lora_rank`, `max_loras`,
  `gpu_memory_utilization`) and compaction settings used for this run.

## Gained / lost

| Task | Trained | Run4 | V3 |
|---|---|---|---|
| fastapi_14419 | no | no_patch, timeout | resolved |
| fastapi_14616 | no | no_patch, timeout | resolved |
| rich_3777 | yes | partial_files | resolved |
| rich_3480 | yes | right_file_wrong_fix | resolved |
| fastapi_15589 | yes | resolved (edit at call 12) | no edit, timeout |
| fastapi_14851 | yes | resolved (edit at call 35) | no edit, timeout |
| fastapi_9425 | yes | resolved (edit at call 24) | no edit, timeout |
| rich_3506 | yes | resolved (edit at call 7) | no edit, timeout |
| rich_3772 | yes | resolved (edit at call 16) | edit at call 36, timeout |
| rich_3278 | yes | resolved | right_file_wrong_fix, submitted |
