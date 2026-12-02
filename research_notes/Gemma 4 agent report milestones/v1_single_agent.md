# V1 single-agent phase (runs 0.15_run1, 0.17_run1–run7, V1_run5, V1_run6)

Scope: the single-agent Gemma 4 SWE agent (no LoRA adapter; no sub-agent wired in `agent.yaml`) from the first LB baseline (0.15) to the endgame cap/temperature probes. V2 (vanilla sub-agent runs) and V3 (LoRA) are only mentioned where V1 feeds into them.

Conventions used below:
- "Solvable" excludes env-broken tasks. The analyzer marks a task env-broken when some run shows an environment signature (hidden tests import a third-party module that is not installed, e.g. `inline_snapshot` / `dirty_equals`, or the test run ends with >= 100 errors) **and no run ever resolved it**. The flag is pooled over every parquet in `experiment_logs/`, so it can change as runs are added — [src/rethinking_deeply/trace_analysis.py](src/rethinking_deeply/trace_analysis.py) (`env_signature`, `env_broken_tasks`, lines ~50–100; `headline()` computes `resolve_rate_solvable` over `failure_mode != "env_broken"`).
- With every current parquet pooled, 42 tasks are env-broken (34 `missing_module`, 8 `mass_errors`). The 75-task subset contains 33 of them (29 fastapi + 4 requests), leaving **42 solvable**. The 129-task set contains all 42, leaving **87 solvable** — recomputed by me with `env_broken_tasks()` over `experiment_logs/*.parquet`; matches [experiment_debrief/trace_0.17_run1.md](experiment_debrief/trace_0.17_run1.md) and [trace_0.17_run3.md](experiment_debrief/trace_0.17_run3.md).
- "My computation" = a `uv run python` script I ran on `experiment_logs/experiment_<run>.parquet` (and `Experiment(<run>).tasks` for failure modes). Exact McNemar p = two-sided binomial on discordant pairs.

---

## 1. Chronological sequence and dates of the V1 experiments

### Takeaway
V1 ran from 3 Nov to 30 Nov 2026 in three stages. Stage 1 (75-task subset): 0.15_run1 (LB 0.15) and 0.17_run1 (LB 0.17, the best LB score of the project). Stage 2 (129 tasks, 7 min): 0.17_run2, run3, run4, ending with the "Run C" prompt that became the final-pick base. Stage 3 (endgame, 30-task stratified probes plus LB-only submissions): V1_run5 (identical resubmission of 0.17, LB 0.12), V1_run6 (Run4 prompt at 8 min, LB result pending in the repo), 0.17_run5 (stall rule + 10 min) and 0.17_run7 (temperature 0.7). Both probes were rejected.

### Cited Findings
- Local run wall-clock windows, from the first and last trace timestamps (UTC). Evaluation is sequential: the wall span equals the summed `solve_time` — my computation on `traces/traces_<run>/*.json` and the parquets:

| Run | Tasks | Trace window (UTC) | Wall h | Summed solve_time h |
|---|---|---|---|---|
| 0.15_run1 | 75 | 2026-11-03 13:54 → 20:53 | 6.98 | 6.98 |
| 0.17_run1 | 75 | 2026-11-05 17:13 → 11-06 00:09 | 6.94 | 6.94 |
| 0.17_run2 | 129 | 2026-11-13 23:01 → 11-14 09:45 | 10.75 | 10.75 |
| 0.17_run3 | 129 | 2026-11-16 08:58 → 20:42 | 11.74 | 11.74 |
| 0.17_run4 | 129 | 2026-11-20 21:50 → 11-21 09:07 | 11.28 | 11.29 |
| 0.17_run5 | 30 | 2026-11-29 20:49 → 11-30 00:32 | 3.72 | 3.72 |
| 0.17_run7 | 30 | 2026-11-30 01:41 → 04:22 | 2.69 | 2.69 |

- Git milestones: "chore: added baseline longer scored 0.15LB" (2026-11-06); "chore: updated submission logs with final baseline bench 0.17LB" (2026-11-08); "docs: added the config from the full V1 test run" (2026-11-14); "docs: added post experiment debriefs for all the current local runs" (2026-11-20); "docs: updated new experiment debriefs v1_run4 and v2_run3" (2026-11-23); "docs: updated experiment_runs for results and fix backlog" (2026-11-23) — `git log --date=short`.
- LB scores: 0.15_run1 → 0.15; 0.17_run1 → 0.17; 0.17_run2 → not submitted; 0.17_run3 → 0.13; 0.17_run4 → 0.13; V1_run5 (identical resubmission of the `0.17_run1` zip) → 0.12 — [progress/experiment_runs.md](progress/experiment_runs.md).
- V1_run5 sits in the endgame plan as "Mon 23 (in flight)", so it was submitted around 23 Nov — [progress/v3_endgame_plan.md](progress/v3_endgame_plan.md) (lines ~110, 126).
- V1_run6 was submitted Sun 29 Nov: the Run4 bundle with `max_time_minutes: 8` and the budget line changed to "8-minute … about 40 calls". Its status is "Submitted; result pending". The plan lists V1_run7–V1_run9 (30 Nov – 2 Dec) as contingent LB submissions; none has a recorded result — [progress/experiment_runs.md](progress/experiment_runs.md) (Endgame Run Plan, LB submissions table).
- The `0.17_run1` traces ran 2026-11-05 17:13 → 11-06 00:01 and enforced 8 minutes (16/16 timeouts say "8.0 min"). The uploaded LB zip (sha256 `a647907b…51bc0d7`) is byte-identical to the archive, which says 7 minutes. `eval_config.yaml` was edited 8 → 7 on 2026-11-07, after the local run — [experiment_debrief/trace_0.17_run4.md §9](experiment_debrief/trace_0.17_run4.md); [progress/fix_backlog.md](progress/fix_backlog.md) (P1, "Resolved 2026-11-22").

### Inferences
- Narrative order: baseline prompt → prompt/thinking change (best LB) → scale-up to 129 tasks with thinking 1024 → prompt additions (Run3) → evidence-driven pruning (Run4) → noise measurement on LB (V1_run5) → endgame time-cap and sampling probes (Run5, Run7, V1_run6). V2 sub-agent runs ran in parallel: vanilla_run1/2 used the 0.17_run1 prompt, and vanilla_run3 is parented on 0.17_run4 ([progress/experiment_runs.md](progress/experiment_runs.md)).
- The best LB score (0.17) came early, and no later V1 change beat it on the LB. Local paired data says none of the later changes moved the score either (section 3).

### Gaps
- Exact LB submission dates for 0.17_run3, 0.17_run4 and V1_run5 are not recorded; only the plan's "Mon 23 (in flight)" for V1_run5.
- V1_run6's LB outcome (score, or whether it finished inside 12 h) is not in the repo as of the latest files. "Result pending" is the last status.
- The LB task count is unknown, so LB and local rates cannot be put on one scale.

---

## 2. What was in each bundle, and what changed between consecutive bundles

### Takeaway
Every bundle uses the same `agent.yaml` (one agent `swe_baseline_agent` on `gemma-4-31b-it-qat-w4a16-ct`, no adapter, tools `run_command, read_file, edit_file, write_file, get_status, submit_patch`; graph tools not registered), with temperature 0.2 / top_k 64 / top_p 0.95 / `include_thoughts: true`. The parent-to-child steps were often **not** single-variable. 0.15 → 0.17_run1 changed the prompt and thinking, plus the session time locally. run1 → run2 changed thinking, max output, call and turn caps, and the task set. run1 → run3 changed five things. Only run3 → run4 (prompt only), run4 → V1_run6 (cap + budget line) and V1_run6 → run7 (temperature only) are clean steps.

### Cited Findings
- **0.15_run1**. Prompt "autonomous software engineer… make the smallest correct change", with rules: 50 calls, "first source edit by call 15", never touch tests, `timeout 15`, scratch to `/tmp`, "Submit by call 30", plus a Python heredoc fallback for failed `edit_file`. Sampling: thinking 4096, max output 8192. `eval_config`: 300 s per command, 50 calls, 75 turns, 7 min — [submission_logs/submission_0.15_run1/](submission_logs/submission_0.15_run1/).
- **0.17_run1** (LB 0.17). New "elite, deterministic software engineer" prompt ("baseline + Gemini mod"). It has a call timeline (LOCATE 1–9, EDIT 10–15, VERIFY 16–23, SUBMIT 24+), "MUST call edit_file() before turn 16", rule 4 "ALREADY FIXED BUGS: if your reproduction script passes … call submit_patch() immediately", "Write temporary files ONLY to /tmp/", and a clock line "stops at 8 minutes". Thinking 2048, max output 8192. Archived eval_config: 50 calls / 75 turns / 7 min. **The local traces enforced 8 min** — [submission_logs/submission_0.17_run1/](submission_logs/submission_0.17_run1/); [experiment_debrief/trace_0.17_run1.md §0](experiment_debrief/trace_0.17_run1.md).
- **run1 → run2** (`diff -ru`): thinking 2048 → 1024; max_output 8192 → 16384; max_tool_calls 50 → 60; max_turns 75 → 80; prompt identical except two typos introduced ("DISCOVERD", "yeilds") and a leading blank line. Unused `prompts/analyzer.md` and `sub_agents/code_analyzer.yaml` (`{}`) were added but not referenced by `agent.yaml`. The task set grew 75 → 129. The prompt still says "50 … stops at 8 minutes" while the config enforces 60 calls / 7 min — my diff; [progress/fix_backlog.md](progress/fix_backlog.md) (P1 submission records).
- **run2 → run3** (`diff -ru`): max_output 16384 → 8192, plus a prompt rewrite ("Run1 + Claude mod", 6,030 → 8,480 chars). It adds a true budget line ("60 tool calls and a strict 7-minute wall clock … one call costs about 8 seconds, so plan for roughly 40 calls"), "EDIT EARLY … on or before Call 14", rule 4 flipped to "THE BUG ALWAYS EXISTS … NEVER call submit_patch() while git diff is empty", a STATE line to survive compaction, a five-phase timeline with a "Completeness Pass" (Calls 15–20), a "HARD STOP at Call 35 / <90 s", "Split a large change into several small edit_file calls", and grep exit-1 / exit-124 heuristics — my diff; [experiment_debrief/trace_0.17_run3.md §0](experiment_debrief/trace_0.17_run3.md).
- **run3 → run4** ("Run C", prompt only; 8,480 → 8,108 chars). Removes the STATE line and the Completeness Pass. Changes the per-call cost to 10 s and "plan for about 35 calls". Adds named-argument examples ("never put line numbers, commas or backticks inside filepath"). Limits `old_string` to 1–3 lines, with signatures and >3-line changes going to the Python fallback. Says `write_file` cannot reach `/tmp`, so scratch files go via `run_command`. Adds `get_status` after Call 15 and Call 25, a four-phase timeline ending at Call 24, and a TIME STOP at <120 s. Deletes the unused analyzer files. `agent.yaml`, `sampling.yaml` and `eval_config.yaml` are byte-identical to run3 — my diff; [experiment_debrief/trace_0.17_run4.md §0](experiment_debrief/trace_0.17_run4.md).
- **run4 → V1_run6** (LB only): `max_time_minutes` 7 → 8, and the prompt budget line "7-minute … about 35 calls" → "8-minute … about 40 calls". Nothing else changed — my diff of `submission_logs/submission_0.17_run4` vs `submission_V1_run6`.
- **run4 → run5** (local, 30 tasks): `max_time_minutes` 7 → 10, plus prompt changes: a new rule 6 "STALL RULE" (get_status every 5 calls until the first edit, at most one reproduction script, best-guess edit when <300 s remain), "10-minute … about 50 calls", VERIFY 15–29 / SUBMIT 30+, the exploration stop moved from Call 30 to Call 40, and a STALL STOP line. Prompt 8,108 → 8,811 chars — my diff; [research_notes/Run5 stall rule trace review/outcomes_and_timing.md](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md).
- **V1_run6 → run7** (local, 30 tasks): only `temperature: 0.2 → 0.7`; `eval_config` 8 min, same as V1_run6 — my diff. But V1_run6 was never run locally, so Run7's paired comparison is against Run4 (7 min, "35 calls" line). That parent differs in three things: temperature, cap and budget line — [reports/Run7 temperature trace review.md](reports/Run7%20temperature%20trace%20review.md).
- Settings constant from run2 onward: 300 s per command, 60 calls, 80 turns, thinking 1024, max output 8192 (16384 in run2 only) — my diffs.
- Variables changed per step, from the debriefs: 0.15 → 0.17_run1 = prompt + thinking 4096 → 2048 + (locally) 7 → 8 min. 0.17_run1 → run3 = prompt, thinking, call cap, turn cap, 8 → 7 min ("five variables changed, not four"). run2 → run3 = "nearly prompt-only" (plus max output). run3 → run4 = "the cleanest pair in the V1 series" — [trace_0.17_run1.md §0, §7](experiment_debrief/trace_0.17_run1.md); [trace_0.17_run3.md §0](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §0](experiment_debrief/trace_0.17_run4.md).

### Inferences
- In the paper, the bundle lineage should be shown as a tree with the changed fields on each edge. 0.17_run1 should carry an asterisk: the LB zip ran 7 min and the local traces ran 8 min, so "the 0.17 config" has never been measured locally.
- 0.17_run2 has no debrief of its own. It serves mainly as the thinking-1024 / 129-task reference that makes run2 → run3 nearly prompt-only.

### Gaps
- No archived bundle exists for V1_run5 separately. By description it is the `0.17_run1` zip.
- The bundles for V1_run7–V1_run9 are not in `submission_logs/` (planned only).

---

## 3. Headline numbers per run

### Takeaway
Every single-agent configuration resolves **20–22 of the 42 shared solvable tasks**. 0.17_run1 (2048, 8 min) and 0.17_run4 (1024, 7 min, Run C prompt) resolve the **identical** 22. On 129 tasks, run2/3/4 resolve 34/36/35 (0.391/0.414/0.402 solvable), and every pairwise difference sits inside an 8–9-flip noise band. The 30-task endgame probes tie or trail Run4 (Run5 14 vs 14; Run7 21 vs 22).

### Cited Findings
- Headline table (my computation from `experiment_logs/experiment_<run>.parquet`; env_broken pooled as defined above; "timeouts" = harness error "Agent exceeded session timeout", all tasks):

| Run | n | Repo mix (fastapi/rich/requests/httpx) | Resolved | Rate | Env-broken | Solvable resolved | Solvable rate | Summed solve h | Median calls | Timeouts (all) | Context-window errors | LB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.15_run1 | 75 | 56/13/5/1 | 20 | 0.267 | 33 | 20/42 | 0.476 | 6.98 | 28 | 33 | 0 | 0.15 |
| 0.17_run1 | 75 | 56/13/5/1 | 22 | 0.293 | 33 | 22/42 | 0.524 | 6.94 | 28 | 16 (8.0 min) + 1 turn-budget | 0 | 0.17 |
| 0.17_run2 | 129 | 67/48/13/1 | 34 | 0.264 | 42 | 34/87 | 0.391 | 10.75 | 27 | 36 | 3 | — |
| 0.17_run3 | 129 | 67/48/13/1 | 36 | 0.279 | 42 | 36/87 | 0.414 | 11.74 | 28 | 45 | 1 | 0.13 |
| 0.17_run4 | 129 | 67/48/13/1 | 35 | 0.271 | 42 | 35/87 | 0.402 | 11.29 | 26 | 42 | 0 | 0.13 |
| 0.17_run5 | 30 (stratified) | 13/15/2/0 | 14 | 0.467 | 0 | 14/30 | 0.467 | 3.72 | 36 | 6 (10.0 min) + 1 turn-budget | 0 | — |
| 0.17_run7 | 30 (stratified) | 14/15/1/0 | 21 | 0.700 | 0 | 21/30 | 0.700 | 2.69 | 25.5 | 4 (8.0 min) | 0 | — |
| V1_run5 | LB only | — | — | — | — | — | — | — | — | — | — | 0.12 |
| V1_run6 | LB only | — | — | — | — | — | — | — | — | — | — | pending |

- These match the recorded figures: 0.267 (20/75), 0.2933 (22/75), 0.264 (34/129, 0.391 solvable), 0.279 (36/129, 0.414), 0.271 (35/129, 0.402) — [progress/experiment_runs.md](progress/experiment_runs.md). experiment_runs.md gives no solvable rate for 0.15_run1. I computed 0.476 (20/42).
- Same 42 shared solvable tasks (the 75-set minus env-broken): 0.15_run1 20, 0.17_run1 22, 0.17_run2 21, 0.17_run3 22, 0.17_run4 22 (vanilla_run1 22, vanilla_run2 18 for reference) — my computation; same in [research_notes/Run5 stall rule trace review/thinking_budget_and_wrong_fixes.md](research_notes/Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md) (§b-2 table) and [trace_0.17_run1.md §8](experiment_debrief/trace_0.17_run1.md).
- Paired flips (my computation; exact McNemar):

| Parent → child | n shared | Parent / child | Both | Gained | Lost | p | Gained tasks / lost tasks |
|---|---|---|---|---|---|---|---|
| 0.15_run1 → 0.17_run1 | 75 | 20 / 22 | 19 | 3 | 1 | 0.625 | +fastapi_11194, fastapi_14851, fastapi_14873 / −fastapi_14616 |
| 0.17_run1 → 0.17_run2 | 75 | 22 / 21 | 21 | 0 | 1 | 1.0 | −fastapi_9753 |
| 0.17_run1 → 0.17_run3 | 75 | 22 / 22 | 21 | 1 | 1 | 1.0 | +fastapi_14419 / −fastapi_9753 |
| 0.17_run1 → 0.17_run4 | 75 | 22 / 22 | 22 | 0 | 0 | 1.0 | identical resolved sets |
| 0.17_run2 → 0.17_run3 | 129 | 34 / 36 | 31 | 5 | 3 | 0.727 | +fastapi_14419, fastapi_15589, rich_3676, rich_4075, rich_4079 / −rich_3063, rich_3278, rich_4070 |
| 0.17_run3 → 0.17_run4 | 129 | 36 / 35 | 31 | 4 | 5 | 1.0 | +fastapi_9753, rich_3278, rich_3506, rich_3772 / −fastapi_14419, rich_3480, rich_3777, rich_4075, rich_4079 |
| 0.17_run2 → 0.17_run4 | 129 | 34 / 35 | 30 | 5 | 4 | 1.0 | — |
| 0.17_run4 → 0.17_run5 | 30 | 14 / 14 | 11 | 3 | 3 | 1.0 | +fastapi_14419, fastapi_14616, rich_3521 / −rich_3278, rich_3506, rich_3772 |
| 0.17_run4 → 0.17_run7 | 30 | 22 / 21 | 18 | 3 | 4 | 1.0 | +fastapi_14616, rich_3521, rich_4079 / −rich_3278, rich_3506, rich_3676, rich_3772 |
| 0.17_run5 → 0.17_run7 | 20 | 13 / 13 | 12 | 1 | 1 | 1.0 | +rich_4079 / −fastapi_14419 |

  (Run4 resolved 22 of Run7's 30 tasks and Run7 resolved 21.) These match [trace_0.17_run1.md §7](experiment_debrief/trace_0.17_run1.md), [trace_0.17_run3.md §7](experiment_debrief/trace_0.17_run3.md), [trace_0.17_run4.md §7](experiment_debrief/trace_0.17_run4.md), the Run5 notes and the Run7 report.
- **One of 0.17_run1's three gains over 0.15 is an empty-patch resolve.** fastapi_14851 is `NO_PATCH` in both runs. In 0.15_run1 it timed out (exit_code −1, no tests run). In 0.17_run1 it was submitted empty, and its hidden tests passed ("9 passed"). The same empty-patch resolve appears in 0.17_run5. fastapi_14851 is the only empty-patch resolve in any experiment log — my computation; [research_notes/Run5 stall rule trace review/outcomes_and_timing.md](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md) §1.
- Noise estimates: "13 of 87 solvable tasks (15%) are solved in some of the three runs [run2/3/4] and not in others … one run's total has a standard deviation of about 2.1 tasks (0.024 on the solvable rate)", so ±4 tasks between runs "is ordinary" — [trace_0.17_run4.md §7](experiment_debrief/trace_0.17_run4.md). Before that: "Only 16 solvable tasks ever flip between runs" on the shared 42 — [trace_0.17_run1.md §8](experiment_debrief/trace_0.17_run1.md).
- LB noise: the identical `0.17_run1` zip scored 0.17 and later 0.12 (V1_run5), "so LB noise on an identical bundle is ≥ 0.05" — [progress/experiment_runs.md](progress/experiment_runs.md). Before V1_run5, the Run4 debrief estimated an LB SD of ~0.022 for 100 tasks and named a winner's curse: the expected maximum of five draws (mean 0.14, SD 0.02) is ≈ 0.163 — [trace_0.17_run4.md §9](experiment_debrief/trace_0.17_run4.md).
- 30-task probes against history: Run5 14/30 vs a history expectation of 12.58 (Poisson-binomial SD 1.72). Run7 21/30 vs an expectation of 21.1 (SD 1.8) — [Run5 outcomes note §5](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md); [Run7 report](reports/Run7%20temperature%20trace%20review.md).

### Inferences
- The task set changes between stages: 75 → 129 → stratified 30. Rates are only comparable within a stage. 87-solvable rates (~0.40) are lower than 42-solvable rates (~0.52) because the 129-set adds 35 harder rich tasks ([trace_0.17_run3.md §1](experiment_debrief/trace_0.17_run3.md)). The 30-task rates (0.47, 0.70) are artefacts of stratified selection and must never be put beside 129-task rates. The Run7 notebook audit flags exactly that mistake in cell 36 ([Run7 report](reports/Run7%20temperature%20trace%20review.md), "Notebook audit").
- Without fastapi_14851, 0.17_run1's earned gain over 0.15 is +2/−1 on 75 tasks.

### Gaps
- No replicate of the same bundle exists locally. The local noise floor is inferred from near-identical runs (run2/3/4), not from true replicates ([progress/fix_backlog.md](progress/fix_backlog.md), "No replicate run exists").
- The LB task set size and mix are unknown, so the LB noise SD can only be bracketed.

---

## 4. Per-milestone mechanisms from the traces (debriefs and earlier research)

### Takeaway
Each run moved failures between buckets without converting them into resolves. Thinking 1024 removed long generation turns (the slow-turn time per unresolved task fell from 147 s to ~33 s) but not timeouts. Of the Run3 prompt additions, only "never submit an empty diff" worked. Run C halved `edit_file` rejections and traded late wins for early ones. The stall rule never fired. Temperature 0.7 reshuffled which thin rich issues the first hypothesis cracked.

### Cited Findings
**0.15_run1 (baseline, LB 0.15).** 20/75. 33 session timeouts; on the 42 solvable, 14 timeouts and 10 no_patch. On the shared 42 it has 21 tasks editing before the first compaction, 0.81 vs 0.14 resolve rate (edit-first vs compaction-first), read_failed 10, write_blocked 8, bad edit args 13, and 83 s of slow-turn time per task — [trace_0.17_run1.md §8](experiment_debrief/trace_0.17_run1.md); my failure-mode computation.

**0.17_run1 (LB 0.17; local run at 8 min).**
- Funnel on the 42 solvable: gold file surfaced 40 (95%) → gold read 37 (88%) → source edit 35 (83%) → patch touches gold 29 (69%) → resolved 22 (52%) — [trace_0.17_run1.md §2](experiment_debrief/trace_0.17_run1.md).
- Three tasks submitted an empty diff (`rich_3942`, `rich_3938`, `fastapi_15785`). Two of them argued the code was already correct, as rule 4 "ALREADY FIXED BUGS … submit" allows. On SWE-bench the FAIL_TO_PASS tests fail on the base commit by definition, so an empty diff is always wrong — same, §2.
- **Compaction timing.** First edit before the first compaction: 17/20 (85%) resolved. First compaction before the first edit: 5/22 (23%). 0–1 compactions: 19/23 resolve; 2 or more: 3/19. The task starts at a median 3,860 prompt tokens against the ~14,336-token compaction threshold. Median tokens added per call: read_file 608, inline python 524, edit_file 432, search 235 — same, §4.
- **Slow turns.** Calls are a median 4.2 s apart (p90 27 s, p99 67 s). In the 9 solvable timeouts, turns over 40 s used 155–346 s of the 480 s. `rich_3180` made 10 tool calls in 427 s — same, §5.
- **Tool misuse.** 88 of 2,249 calls (3.9%). read_failed 39/39 is argument corruption: the model puts the line range inside the path, `'fastapi/dependencies/utils.py`,start_line:210,end_line:220'`. 30 `edit_file` calls were rejected by ADK because multi-line `old_string` broke the JSON into stray keys; `fastapi_14605` retried the broken call 10 times. All 7 write_blocked were `write_file('/tmp/repro.py')`, which the prompt's "/tmp" rule invited. `run_command` heredocs had 0 rejections in 1,224 calls — same, §6.
- vs 0.15: +3 / −1, p = 0.625. Solvable timeouts fell 14 → 9 and no_patch 10 → 6. The gain cannot be credited to thinking 2048 because the local session was also 8 minutes; only fastapi_14873 finished after 7 minutes — same, §7.

**0.17_run2 (129 tasks, thinking 1024, max output 16384).** No debrief. From the Run3 debrief: no_patch 12, partial 11, right_file_wrong_fix 22, solvable timeouts 20 (+3 ended without submit), 3 context-window errors, 10.75 h — [trace_0.17_run3.md §7](experiment_debrief/trace_0.17_run3.md). The 3 `ContextWindowExceededError` tasks (`rich_3942`, `rich_3105`, `rich_3064`) were caused by `max_output_tokens: 16384`: a prompt over 16,384 tokens plus 16,384 output exceeds 32,768 — [progress/fix_backlog.md](progress/fix_backlog.md). Slow-turn time per task on the shared tasks: 27 s (vs 91 s in run1) — [trace_0.17_run1.md §8](experiment_debrief/trace_0.17_run1.md).

**0.17_run3 (LB 0.13; prompt additions, thinking 1024, 60/80/7).**
- Funnel on 87: gold read 81 (93%) → patch touches gold 70 (80%) → resolved 36 (41%). **right_file_wrong_fix is the largest bucket, 25 (29% of solvable)**: 14 rich, 7 fastapi, 4 requests. Median 8 changed lines against 15 in the gold patch (resolved tasks: 4 vs 4.5). 16 of 25 fail only on new hidden tests; 7 also break an existing test — [trace_0.17_run3.md §2](experiment_debrief/trace_0.17_run3.md).
- 0 empty submissions (Run1: 3). 31 of 87 solvable sessions (36%) hit the clock (26 timeouts + 5 `ended_no_submit`, which resolved because the harness scores the working tree) — same, §2.
- Tool utilisation is ~50% while time utilisation is 81%: "The 60-call cap is never the binding limit; the 7-minute clock is" — same, §3.
- 50 timed-out sessions took 6.1 of 11.74 h (52%). Timeouts carry 42 s of harness overhead each, against 3.6 s for a submitted session. The run used 98% of the 12 h cap — same, §5, §1.
- Thinking 1024: p99 gap 68 → 46 s; slow-turn time per unresolved task 147 → 33 s; "Timeouts did not fall, because the session lost a minute at the same time". Hard tasks take ~34 calls in both runs — same, §5.
- `edit_file` misuse doubled to 32% of calls: rejected share on solvable 13.3% → 28.5%, runs of up to 11 consecutive rejections (`fastapi_14986`). Cause: the new "Split a large change into several small edit_file calls" — same, §6.
- Verdicts on the additions: rule 4 (bug always exists) **Keep**; edit by Call 14 **No effect** (51% edit by call 15 vs 48%); STATE line **No measurable effect** (median one STATE line per task; compaction-first resolve rate 26% vs 23%); completeness pass **No effect**; hard stop at 35 / `get_status` **Ignored** (27 tasks past 35, `get_status` in 10/87); split edits **Harmful** — same, §8.
- vs Run1 on the shared 75: +1 / −1. vs Run2: +5 / −3, p = 0.727 — same, §7.

**0.17_run4 (LB 0.13; Run C prompt only).**
- 35/129; patch rate 0.85; submitted rate 0.67; solvable clock-outs 27 (23 timeouts + 4 ended without submit); misuse 2.1% (Run3 3.5%); 11.29 h (94% of the cap) — [trace_0.17_run4.md §1](experiment_debrief/trace_0.17_run4.md).
- Failure shift vs Run3: right_file_wrong_fix 25 → 19, but no_patch 9 → 13 and partial_files 9 → 13. "Failures moved between buckets; they did not turn into resolves." Wrong-fix patches: median 4 changed lines against 15 in gold; 95% ran a check after editing ("confident, verified and incomplete") — same, §2.
- `edit_file` per solvable task 3.07 → 1.47; rejected share 28.5% → 15.6%; Python fallback used in 62 tasks (141 calls). read_failed rose 22 → 28 despite the named-argument rule ("this is how the model serialises the call, and instructions do not reach it"). write_blocked 4 → 3 — same, §6, §8.
- `get_status` was called in 32/87 tasks, each exactly once. All 9 readings under 120 s led straight to submit_patch. Only 1 of the 27 clock-outs ever called it. Clock-outs are explorers: 72% of their calls explore, and 12 of 27 never edited — same, §5.
- "The prompt traded late wins for early ones." Three of the four gains were Run3 timeouts turned into submissions. Four of the five losses were Run3 wins that needed a first edit at call 51–52 or a working tree scored after the clock (`rich_4079` lost to the 60-call cap before its first edit) — same, §7.
- All nine pre-registered targets were missed (e.g. ≤ 11.0 h → 11.29 h; edit rejections ≤ 10% → 15.6%; `get_status` ≥ 60 tasks → 32). Strictly not adopted, but "in practice Run4 is the better base". vanilla_run3 and v3_run1_lora16 both use it as their parent — same, §8; [progress/experiment_runs.md](progress/experiment_runs.md).

**V1_run5 (LB-only replicate of the 0.17 zip): 0.12**, against 0.17 before, which sets an LB noise floor of ≥ 0.05 — [progress/experiment_runs.md](progress/experiment_runs.md).

**0.17_run5 (stall rule + 10 min, 30 stratified tasks: 16 sometimes / 9 never / 5 always solved).**
- 14/30 vs Run4 14/30, +3/−3, p = 1.0. Strata unchanged: never 0/9, always 5/5, sometimes 9/16 in both runs — [Run5 outcomes note §1](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md).
- **The stall rule never fired**: 0 `get_status` calls before a first source edit across 30 tasks, against 146 the rule called for. The "at most one repro" limit was ignored (pre-edit python runs 154 → 221). Among tasks that edited in both runs, the first edit came a median 106 s later — [stall_rule_mechanism.md](research_notes/Run5%20stall%20rule%20trace%20review/stall_rule_mechanism.md).
- Failure mix: no_patch 11 → 2, but right_file_wrong_fix 3 → 7 and wrong_file 2 → 6. Solve time +25.8% (2.96 → 3.72 h on 30 tasks). Every gain finished before 420 s — [Run5 outcomes note §2–3](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md).
- Thinking: the 1024 cap binds on ~5–8% of calls, mostly "Wait, …" hand-tracing loops cut off mid-sentence. The same 4 of 13 rich tasks resolve at 4096, 2048 and 1024. Latency is ≈ 4 s + 29 s per 1,000 completion tokens (~34 tok/s decode on L4), so 2048 would add ~25–55 s per task — [thinking_budget_and_wrong_fixes.md](research_notes/Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md).
- Failures that read the gold file trace to misread link-only issues, over-broad fixes that break tests the agent never ran (0 of 10 edited failures ran pytest; the prompt forbids searching `tests/`), missed sibling sites, and hidden tests needing new helper names — same note, (a) and (c).

**0.17_run7 (temperature 0.7 on the V1_run6 bundle, 30 tasks: 19 sometimes, 11 always solved).**
- 21/30 vs Run4 22/30, +3/−4, net −1, p = 1.0; history expects 21.1. Always-solved 11/11. Misuse 1.66% vs 2.12%. Mean solve time +8.0 s. Agent time, output tokens (8,720 vs 8,802 per task), turns and compactions flat. **Rejected** on two of four pre-registered gates — [reports/Run7 temperature trace review.md](reports/Run7%20temperature%20trace%20review.md).
- "Six of the seven flips are first-hypothesis lotteries" on thin, link-only rich issues. The `_split_cells` sibling pair (rich_3521 / rich_3506) was each solved by one run, each through an ~8k-token runaway trace. Only rich_4079 provably needed the eighth minute (edit at 454 s) — same report.

### Inferences
- The project moved from "find the code" to "fix it completely": the funnel shows 88–93% gold-read but 41–52% resolved. Prompt-level process rules (completeness pass, STATE line, stall rule, hard stops, call plans) did not move behaviour. Only rules that change what the model must not do (submit an empty diff) or how it edits (fallback-first) had measurable effects.

### Gaps
- 0.15_run1 and 0.17_run2 have no dedicated debrief. Their mechanisms are known only through cross-run tables in later debriefs and my failure-mode counts.
- None of the Run5 notes' recommended changes (read existing tests, one regression run, sibling sweep, execute instead of hand-tracing) was tested in V1.

---

## 5. Failure taxonomy that emerged

### Takeaway
The analyzer's per-task taxonomy is: `resolved`, `env_broken`, `no_patch`, `wrong_file`, `partial_files`, `right_file_import_error`, `right_file_wrong_fix` (assigned in that order), crossed with a termination state (`submitted`, `session_timeout`, `ended_no_submit`, `tool_budget`, `context_window`, `sandbox_error`). Across V1, localisation is not the bottleneck. The dominant failure on 129 tasks is a right-file but incomplete or wrong fix, followed by no-patch clock-outs; tool misuse is a secondary drain.

### Cited Findings
- Failure-mode counts for all tasks (my computation with `Experiment(<run>).tasks`):

| failure_mode | 0.15_run1 | 0.17_run1 | 0.17_run2 | 0.17_run3 | 0.17_run4 | 0.17_run5 | 0.17_run7 |
|---|---|---|---|---|---|---|---|
| resolved | 20 | 22 | 34 | 36 | 35 | 14 | 21 |
| env_broken | 33 | 33 | 42 | 42 | 42 | 0 | 0 |
| no_patch | 10 | 6 | 12 | 9 | 13 | 2 | 5 |
| partial_files | 5 | 7 | 11 | 9 | 13 | 1 | 1 |
| right_file_wrong_fix | 5 | 3 | 22 | 25 | 19 | 7 | 3 |
| right_file_import_error | 0 | 0 | 1 | 1 | 1 | 0 | 0 |
| wrong_file | 2 | 4 | 7 | 7 | 6 | 6 | 0 |

- Termination counts (all tasks; my computation): session_timeout 33 / 16 / 36 / 45 / 42 / 6 / 4; ended_no_submit 3 / 0 / 3 / 5 / 4 / 0 / 2; context_window 0 / 0 / 3 / 1 / 0 / 0 / 0. Solvable-only timeouts: 14 / 9 / 20 / 26 / 23 / 6 / 4.
- Solvable funnel counts (my computation): gold read 37 / 37 / 79 / 81 / 80 / 25 / 29; patch with a source change 32 / 35 / 75 / 78 / 74 / 27 / 25; patch touching gold 27 / 29 / 66 / 70 / 67 / 20 / 23. Denominators: 42, 42, 87, 87, 87, 30, 30.
- Labelling caveats:
  - `ended_no_submit` is usually a clock cut-off on a task that resolved: the harness writes the timeout error only on failures.
  - The 0.17_run1 and 0.17_run5 `sandbox_error` rows are actually "Agent exceeded turns budget" (75 and 80 turns). `_termination` maps unknown errors to `sandbox_error`.
  - `submitted` hides `budget_exhausted` (60-call) cases.
  - Sources: [Run7 report, notebook audit items 1–2](reports/Run7%20temperature%20trace%20review.md); [Run5 outcomes note §2](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md); parquet `error` column.
- By repo: rich is the weak repo. 0.17_run1: rich 4/13 vs fastapi 17/27 solvable. Run3: fastapi 18/33 (55%), rich 17/48 (35%). Run4: fastapi 18/33, rich 16/48 (33%); every Run3→Run4 flip but one is rich — [trace_0.17_run1.md §2](experiment_debrief/trace_0.17_run1.md); [trace_0.17_run3.md §2](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §2](experiment_debrief/trace_0.17_run4.md).
- Rich issue length matters: thin issues resolve 14–21%, substantive ones 55–65% (Run2–4). 7 of 9 failing shared rich tasks have issues of 15–97 chars. rich_3930 (26-file unicode table regeneration) is partial in all 7 configurations — [thinking_budget_and_wrong_fixes.md](research_notes/Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md).
- Tool-misuse taxonomy (non-ok outcomes): search_no_match (grep exit 1), python_error (mostly intended failing repro scripts), read_failed (line range merged into the path), missing_args / malformed_args (`edit_file` JSON split at `: ` inside `old_string`), edit_no_match / edit_failed, write_blocked (`write_file` to `/tmp` rejected as path traversal), budget_exhausted, timeout. "Real misuse" rate: 3.9% (run1) → 3.5% (run3) → 2.1% (run4) → 1.66% task-mean (run7, 30 tasks) — [trace_0.17_run1.md §6](experiment_debrief/trace_0.17_run1.md); [trace_0.17_run3.md §6](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §6](experiment_debrief/trace_0.17_run4.md); [Run7 report](reports/Run7%20temperature%20trace%20review.md).
- `edit_file` rejection share on solvable tasks: 13.3% (run1) → 28.5% (run3) → 15.6% (run4) — [trace_0.17_run3.md §6](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §6](experiment_debrief/trace_0.17_run4.md).
- Test-file edits being reset: no V1 debrief reports a task lost to a reset test-file edit. The prompts forbid editing tests from 0.15 onward. Five 0.17_run1 `write_file` calls created `reproduction_script.py` or a test file inside `/workspace`, which ends up in the patch — [trace_0.17_run1.md §6](experiment_debrief/trace_0.17_run1.md).
- Context overflow: only with `max_output_tokens: 16384` (run2: 3 tasks) and one Run3 task (`rich_3944`). Zero at 8192 in run1 and run4 — [progress/fix_backlog.md](progress/fix_backlog.md); [trace_0.17_run3.md §1](experiment_debrief/trace_0.17_run3.md).
- Empty submissions: 3 in run1 (the "already fixed" rule), 0 in run3, 1 in run4 (`rich_4079`, the 60-call cap, not a choice) — debriefs as above. My count of "submitted with no source patch" on solvable gives 4 for run1 because it includes fastapi_14851, which resolved with an empty patch.

### Inferences
- A clean paper taxonomy: (1) environment (excluded); (2) clock-out without an edit (explorers); (3) wrong localisation (wrong_file, ~5–8% of solvable); (4) incomplete multi-file fix (partial_files); (5) right file, wrong or incomplete logic (largest; patches about half the gold size; rarely regression-tested); (6) tool-interface misuse (budget drain, not a direct failure class).

### Gaps
- No V1 quantification of test-file edits reset before scoring. The analyzer does not appear to flag it, and no debrief reports it.
- `edits_source` misses some edits made through `run_command` (sed/python), so first-edit timings carry that caveat ([Run5 outcomes note §2 Gaps](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md)).

---

## 6. Narrative arc and most important lessons of V1

### Takeaway
V1 hit a hard plateau (20–22/42; ~35/87) that no prompt, thinking, cap or temperature change moved beyond noise. The real constraints turned out to be (a) the 7-minute clock and the 12-hour total cap, not the call budget; (b) converting a correct localisation into a complete fix; (c) measurement noise (local SD ≈ 2 tasks; LB ≥ 0.05 on an identical zip). That diagnosis motivated V2's verifier sub-agent (fix quality) and V3's LoRA (model behaviour). For the endgame it led to choosing the Run4 prompt at T 0.2 by "finishes under 12 h", not by LB score.

### Cited Findings
- Plateau: "Five V1 configurations now sit at 20–22 of 75 locally" and Run1 vs Run4 have "Identical resolved sets: 22 and 22, 0 gained, 0 lost" — [trace_0.17_run4.md](experiment_debrief/trace_0.17_run4.md) (Bottom line, §7).
- "The agent finds the code; it loses the task after that": 88% read gold, 52% resolve (run1); 93% / 41% (run3); 92% / 40% (run4) — debriefs §2.
- "Edit before the first compaction" correlates with success in all six early runs (63–85% vs 7–29%). But prompts pushing earlier edits did not raise the number of tasks that manage it (20 in run1, 21 in run3), so "part of the effect is selection" — [trace_0.17_run1.md §4](experiment_debrief/trace_0.17_run1.md). By Run3/Run4 the gap had narrowed: 56% vs 26% / 19% — [trace_0.17_run4.md §4](experiment_debrief/trace_0.17_run4.md).
- The clock binds, not the call cap. Timeouts hold about half of evaluation time (52% in Run3, 49% in Run4), and 129-task runs used 94–98% of the 12-hour cap — [trace_0.17_run3.md §3, §5](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §5](experiment_debrief/trace_0.17_run4.md).
- The model ignores clock and process instructions: `get_status` cadence (Run4: once per task, never the second check; Run5: 0 pre-edit calls), hard stops at Call 35/40, "plan for about 35 calls" (clock-outs made 41 calls), and the one-repro limit. Instructions about argument serialisation (read_file path merge) and `write_file` to `/tmp` had no effect across three rounds of wording — [trace_0.17_run4.md §8, Next steps](experiment_debrief/trace_0.17_run4.md); [stall_rule_mechanism.md](research_notes/Run5%20stall%20rule%20trace%20review/stall_rule_mechanism.md).
- What did work: "THE BUG ALWAYS EXISTS / never submit an empty diff" (3 → 0 empty submissions), fallback-first Python heredoc edits (rejections halved), and thinking 1024 for time (slow turns 147 → ~30 s per unresolved task) — debriefs §8.
- Thinking budget does not separate scores: 4096 / 2048 / 1024 resolve the same 4 of 13 rich tasks, and 2048 costs ~25–55 s per task on L4 — [thinking_budget_and_wrong_fixes.md](research_notes/Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md).
- Time cap: each extra minute is worth under 0.01 of resolve rate, while 8 min projects to ≈ 12.0–12.2 h for 129 tasks (no headroom). 9 and 10 min project 12.47 h and 12.86 h even in the optimistic calibration — [reports/Run7 temperature trace review.md](reports/Run7%20temperature%20trace%20review.md); [Run5 outcomes note §4](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md).
- Final picks: the Run4 prompt, T 0.2, thinking 1024, max output 8192, 60/80/300 s, no adapter or sub-agents, at 8 min if V1_run6 finished, otherwise 7 min, with a one-minute-shorter hedge. "Pick by 'finished', not by LB score" — [progress/experiment_runs.md](progress/experiment_runs.md) (Final picks).
- Methodology lessons recorded: one variable per run against a named parent; paired flips and McNemar instead of totals; pre-registered decision rules (Run4, Run5, Run7); record the zip sha256 next to each LB score, because editing `eval_config.yaml` after the local 0.17 run broke the link between local and LB — [AGENTS.md](AGENTS.md); [trace_0.17_run4.md Next steps](experiment_debrief/trace_0.17_run4.md); [progress/fix_backlog.md](progress/fix_backlog.md) (P2).
- Hand-off to V2/V3:
  - vanilla_run3 is parented on 0.17_run4 and adds a `code_verifier_agent` after the patch, aimed at the right-file-wrong-fix gap. It hit the 12 h cap at 126/129 (0.405 solvable).
  - v3_run1_lora16 is parented on 0.17_run4 with only `adapter: main_lora` changed: 33/87 vs Run4 35/87 on the same tasks, +4/−6, p = 0.75, 13% slower.
  - Source: [progress/experiment_runs.md](progress/experiment_runs.md).
- Public reference points: "Budget-Fit Single Agent" at 0.18 LB (8 min / 28 calls / 240 s, "edit by call 12") and an LB 0.24 bundle ("budget-fit settings + graph tools unregistered + contract-first prompt"). The author's own notes say temperature 0.2–0.4 and a smaller thinking budget (2048 rather than 4096) scored higher — [progress/competition_tuning_discussion.md](progress/competition_tuning_discussion.md).

### Inferences
- The central paper claim V1 supports: for a 4-bit 31B model under a 7-minute, 12-hour-total budget, prompt engineering of process rules saturates fast. The residual variance is dominated by per-task stochasticity on thin issues (first-hypothesis lotteries), which a single-attempt agent cannot exploit without a selection step (Run7 report's conclusion).
- The 0.17 → 0.12 LB swing on an identical zip retroactively explains the whole LB series (0.15, 0.17, 0.13, 0.13, 0.12) as noise around ≈ 0.14 plus a winner's curse.

### Gaps
- Whether the LB environment has `inline_snapshot` / `dirty_equals` installed (i.e. whether a third of local tasks are measurable on the LB) is unknown — [progress/fix_backlog.md](progress/fix_backlog.md).
- The V1_run6 outcome (did 8 min finish under 12 h on the LB?) is not recorded, and it decides final pick 1.

---

## 7. Candidate figures and tables for the paper

### Takeaway
Six visuals carry the phase: a lineage/timeline, a plateau chart on the shared 42, a flips table, the solve funnel, the compaction-ordering bars, and the time-budget picture (clock-outs and the 12 h cap). A failure-mode stacked bar and a tool-misuse panel are secondary.

### Cited Findings (data already available for each)
- **Fig. A, bundle lineage and timeline**: nodes 0.15 → 0.17_run1 → run2 → run3 → run4 → {V1_run6 → run7, run5}, edges labelled with the changed fields and LB scores (section 2 data; [progress/experiment_runs.md](progress/experiment_runs.md)).
- **Fig. B, plateau bar chart**: resolved on the 42 shared solvable tasks for 0.15 / 0.17_run1 / run2 / run3 / run4 = 20 / 22 / 21 / 22 / 22, with a ±2.1-task noise band (section 3; [trace_0.17_run4.md §7](experiment_debrief/trace_0.17_run4.md)). Optional overlay: LB scores 0.15 / 0.17 / – / 0.13 / 0.13, plus 0.12 for the identical-zip replicate.
- **Table C, paired flips per parent → child** (section 3 table), with McNemar p.
- **Fig. D, solve funnel** for run1 (42) and run4 (87): surfaced → read gold → edited → patch on gold → resolved (95/88/83/69/52% and 94/92/85/77/40%) — debriefs §2.
- **Fig. E, compaction ordering**: resolve rate when the first edit precedes the first compaction vs when it follows, across runs (0.15 0.81/0.14; run1 0.85/0.23; run2 0.77/0.20; run3 0.76/0.29 on the shared 42; run3 56%/26% and run4 56%/19% on the 87) — [trace_0.17_run1.md §8](experiment_debrief/trace_0.17_run1.md); [trace_0.17_run4.md §4](experiment_debrief/trace_0.17_run4.md).
- **Fig. F, time budget**:
  - (i) summed eval hours per 129-task run vs the 12 h line (10.75, 11.74, 11.29) and projections for 8/9/10 min (≈ 12.0–12.2, 12.47, 12.86 calibrated);
  - (ii) share of eval hours spent in timed-out sessions (52%, 49%);
  - (iii) slow-turn seconds per task by thinking budget (83 / 91 / 27 / 22 s on the shared 42).
- **Fig. G, failure-mode stacked bars per run** (section 5 table).
- **Fig. H, tool misuse**: `edit_file` rejection share 13.3% → 28.5% → 15.6% and misuse rate 3.9% → 3.5% → 2.1%, annotated with the causal prompt line ("split large edits" vs "fallback first").
- **Table I, prompt-rule scorecard**: Run3 additions and Run C changes with intended effect / observed / verdict ([trace_0.17_run3.md §8](experiment_debrief/trace_0.17_run3.md); [trace_0.17_run4.md §8](experiment_debrief/trace_0.17_run4.md)).

### Inferences
- Figure B with the LB overlay is the single most persuasive visual: local scores stay flat while the LB wanders 0.12–0.17, including on the identical zip.
- The analyzer notebook ([notebooks/experiment_analyzer.ipynb](notebooks/experiment_analyzer.ipynb)) is currently saved on 0.17_run7. Its cell 36 compares a 30-task rate to 129-task rates, so figures should be regenerated from the parquets, not copied from that cell ([Run7 report](reports/Run7%20temperature%20trace%20review.md), audit item 5).

### Gaps
- I did not re-run the notebook or render any figure. A tool-call distribution figure would need `calls` frames; per-run `calls_*.parquet` exist in `analysis_logs/` for run1, run3, run4, run5 and run7 but not for 0.15_run1 or 0.17_run2.
