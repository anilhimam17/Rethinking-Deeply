# Run5 (stall rule + 10-min cap) vs Run4 (7-min): outcomes and timing on the 30 stratified tasks

Scope: `0.17_run5` vs parent `0.17_run4`, restricted to the 30 task IDs in `analysis_logs/stall10_task_ids.txt` (16 sometimes / 9 never / 5 always solved). All numbers come from `Experiment("0.17_run4")` / `Experiment("0.17_run5")` (`src/rethinking_deeply/trace_analysis.py`, `.tasks` and `.calls` frames built from `experiment_logs/experiment_0.17_run{4,5}.parquet` and `traces/traces_0.17_run{4,5}/`), `uv run rethinking-deeply compare 0.17_run4 0.17_run5`, and `analysis_logs/solvable_history.parquet`. Scratch scripts lived in the session scratchpad; no repo file was changed apart from this note.

Bundle diff (verified with `diff -r submission_logs/submission_0.17_run4 submission_logs/submission_0.17_run5`): `eval_config.yaml` `max_time_minutes` 7 -> 10; `prompts/system.md` gains rule 6 "STALL RULE" (get_status every 5 calls until first edit, at most one repro script, best-guess edit if <300 s remain and no edit), budget text "7-minute ... plan for about 35 calls" -> "10-minute ... plan for about 50 calls", phase boundaries 15-23/24+ -> 15-29/30+, hard stop "Call 30" -> "Call 40". Prompt length 8,108 -> 8,811 chars (compare CLI config diff). So Run5 changes **three things at once** (cap, stall rule, rescaled call plan); outcome deltas cannot be attributed to the stall rule alone.

## 1. Resolved counts, strata, repos, paired flips; verification of the user's claims

### Takeaway
Both runs resolved exactly 14/30 with 3 gained and 3 lost (McNemar p = 1.0): no measurable change in score. The user's "14/30 in both" claim is correct, but the other three claims are wrong as stated: sometimes-solved resolves ran up to 601 s (not ~480 s), never-solved went 0/9 in both runs (not 4/9), and always-solved went 5/5 in both runs (no failures). The gold-read-but-failed pattern is real, but it sits in the sometimes-solved rich tasks and the never-solved stratum, not in the always-solved one.

### Cited Findings
- Overall: Run4 14/30, Run5 14/30. Both resolved 11, gained 3, lost 3, neither 13, McNemar p = 1.000 — `uv run rethinking-deeply compare 0.17_run4 0.17_run5`.
- By repo (Run4 -> Run5): fastapi 8/13 -> 10/13 (+2, 2 gained 0 lost, p = 0.50); rich 5/15 -> 3/15 (-2, 1 gained 3 lost, p = 0.625); requests 1/2 -> 1/2 — same compare output.
- By stratum (Run4 -> Run5): sometimes 9/16 -> 9/16 (fastapi 6/8 -> 8/8, rich 3/8 -> 1/8); never 0/9 -> 0/9 (fastapi 0/3, rich 0/5, requests 0/1 in both); always 5/5 -> 5/5 — `Experiment(...).tasks` joined on `analysis_logs/stall10_task_ids.txt`.
- **Gained** (all three were sometimes-solved, `no_patch` + `session_timeout` at 7 min in Run4): fastapi_14419, fastapi_14616, rich_3521 — compare "flipped tasks" table.
- **Lost** (all three were sometimes-solved rich tasks resolved in Run4): rich_3772 (-> wrong_file, submitted), rich_3506 (-> right_file_wrong_fix, session_timeout), rich_3278 (-> right_file_wrong_fix, submitted) — same table.
- The Run5 notebook outputs match: `notebooks/experiment_analyzer.ipynb` headline cell shows resolved 14, patch_rate 0.90, gold_hit_rate 0.667, submitted_rate 0.80, session_timeouts 6, median_tool_calls 36, median_agent_time_s 407.5, total_solve_time_h 3.72.
- **Claim "sometimes-solved took longer, up to ~480 s"**: "took longer" is correct, "up to ~480 s" is wrong. Run5 sometimes-solved resolves, by agent time (s): fastapi_14419 336, fastapi_14616 439, fastapi_15589 601, fastapi_14851 423, fastapi_9425 375, fastapi_9753 355, fastapi_11194 380, fastapi_5624 572, rich_3521 382 (max 601, median 382). Run4 sometimes-solved resolves maxed at 423 s (fastapi_14851). Mean solve_time for the stratum went 375 s -> 479 s — `.tasks` `agent_time_s`, `solve_time`.
- **Claim "never-solved got 4/9, mostly fastapi"**: wrong as a resolve count (0/9 in both runs). What did change is that 4/9 never-solved tasks submitted a patch touching a gold file in Run5, against 1/9 in Run4 (fastapi_15763 all, rich_3782 all, rich_3938 partial, requests_7427 all; Run4 only requests_7427). Only one of those four is fastapi, so "mostly fastapi" does not hold even under that reading. Source-patch rate in the stratum went 3/9 -> 8/9 — `.tasks` `gold_hit`, `patch_has_source`.
- **Claim "always-solved had failures converting gold-file reads into right_file_wrong_fix / wrong_fix"**: wrong. Always-solved is 5/5 in both runs (fastapi_14301, fastapi_5077, rich_2725, rich_3043, requests_6644). The gold-read-without-a-fix pattern lives elsewhere. Among the 16 Run5 non-resolves, 11 read a gold file (`read_gold`): right_file_wrong_fix rich_3506, rich_4075, rich_3278, rich_3480, fastapi_15763, rich_3782, requests_7427; wrong_file rich_3772, rich_4079; partial_files rich_3938; no_patch rich_3063. In Run4, 12 of the 16 non-resolves read gold, and 9 of those 12 ended `no_patch` — `.tasks` `read_gold`, `failure_mode`.
- **fastapi_14851 resolves with an empty patch.** Run5's prediction is `NO_PATCH` (agent_patch_len 0) and the hidden tests still pass ("9 passed"). The same empty-patch resolve shows up in `experiment_logs/experiment_0.17_run1.parquet`, `experiment_vanilla_run1.parquet` and `experiment_vanilla_run2.parquet`; it is the only task in any experiment log that resolves with no patch. So 1 of Run5's 14 resolves (and of the "both" 11) is not earned by an edit — `experiment_logs/experiment_0.17_run5.parquet` row fastapi_14851 (`prediction`, `test_output_tail`).

### Inferences
- The net-zero result splits by repo: fastapi +2 and rich -2. Each is within noise on its own (p = 0.5 and p = 0.625), so this is not evidence of a repo-specific effect.
- All three gains are tasks Run4 lost to the 7-min clock with no patch. All three losses are rich tasks that Run4 solved in 354-412 s, so Run4 already solved them inside 7 min. That fits "more time converts clock-bound no_patch into resolves, while behaviour changes (stall rule, later edits) cost some tasks that were already solvable". With 3 vs 3 it is not distinguishable from noise.
- Effectively 13 earned resolves in Run5 (14 minus fastapi_14851). Run4's fastapi_14851 resolve had a real routing.py patch, but the task passes either way, so it carries no information about the agent.

### Gaps
- Why the three rich tasks were lost (trace mechanisms) is out of scope for this outcome note; other trace-review notes should cover it.
- Whether fastapi_14851's hidden test discriminates at all could not be checked: it would need running the test_patch on the base commit, and no sandbox was available.

## 2. Failure category of every non-resolved task, Run4 vs Run5

### Takeaway
The failure mix moved from "no patch" to "wrong patch": no_patch 11 -> 2, right_file_wrong_fix 3 -> 7, wrong_file 2 -> 6, partial_files 0 -> 1. Run5 almost always produces a source patch (27/30), but the extra patches mostly do not resolve.

### Cited Findings
- Failure-mode totals Run4 -> Run5: resolved 14 -> 14, no_patch 11 -> 2, right_file_wrong_fix 3 -> 7, wrong_file 2 -> 6, partial_files 0 -> 1, env_broken 0 -> 0 — compare "failure-mode shift".
- Termination on the 30 tasks: Run4 submitted 16, session_timeout 12, ended_no_submit 2 (fastapi_14851 at 423 s, rich_2725 at 417 s, both resolved). Run5 submitted 23, session_timeout 6, "sandbox_error" 1 — `.tasks` `termination`.
- The Run5 "sandbox_error" (rich_3469) is mislabelled. Its harness error is `Agent exceeded turns budget (80 turns)`, reached at 471 s with 60 tool calls. The analyzer's `_termination` sends any unrecognised harness error to `sandbox_error` — `experiment_logs/experiment_0.17_run5.parquet` row rich_3469 `error`; `src/rethinking_deeply/trace_analysis.py` `_termination`.
- Per-task table. Mode / termination / agent_time_s / tool calls; gold = `gold_hit` of the patch. Source: `.tasks` for both runs.

| task | stratum | Run4 | Run5 |
|---|---|---|---|
| fastapi_14419 | sometimes | no_patch / timeout / 386 / 29 | **resolved** / submitted / 336 / 21 |
| fastapi_14616 | sometimes | no_patch / timeout / 387 / 53 | **resolved** / submitted / 439 / 42 |
| fastapi_15589 | sometimes | resolved / submitted / 334 / 22 | resolved / submitted / 601 / 33 |
| fastapi_14851 | sometimes | resolved / ended_no_submit / 423 / 46 | resolved (empty patch) / submitted / 423 / 60 |
| fastapi_9425 | sometimes | resolved / 315 / 33 | resolved / 375 / 40 |
| fastapi_9753 | sometimes | resolved / 371 / 41 | resolved / 355 / 29 |
| fastapi_11194 | sometimes | resolved / 196 / 22 | resolved / 380 / 31 |
| fastapi_5624 | sometimes | resolved / 250 / 13 | resolved / 572 / 42 |
| rich_3506 | sometimes | resolved / submitted / 369 / 9 | **right_file_wrong_fix** / timeout / 602 / 28 (first and only edit at 602 s, tests_failed) |
| rich_3521 | sometimes | no_patch / timeout / 391 / 23 | **resolved** / submitted / 382 / 18 |
| rich_3772 | sometimes | resolved / submitted / 412 / 24 | **wrong_file** / submitted / 485 / 59 (test_timeout, +302 s overhead) |
| rich_4075 | sometimes | right_file_wrong_fix / timeout / 418 / 51 | right_file_wrong_fix / submitted / 489 / 60 |
| rich_3063 | sometimes | no_patch / timeout / 397 / 24 | no_patch / timeout / 602 / 38 |
| rich_4079 | sometimes | no_patch / submitted / 363 / 60 | wrong_file / submitted / 480 / 59 |
| rich_3278 | sometimes | resolved / submitted / 354 / 18 | **right_file_wrong_fix** / submitted / 349 / 19 |
| rich_3480 | sometimes | right_file_wrong_fix / submitted / 157 / 18 (test_timeout) | right_file_wrong_fix / submitted / 138 / 14 (test_timeout) |
| fastapi_13920 | never | wrong_file / submitted / 408 / 36 | wrong_file / submitted / 370 / 21 |
| fastapi_15763 | never | no_patch / timeout / 418 / 55 | right_file_wrong_fix / submitted / 392 / 56 |
| fastapi_15661 | never | no_patch / timeout / 425 / 25 | wrong_file / timeout / 605 / 36 (collection_error) |
| rich_3105 | never | no_patch / timeout / 413 / 31 | wrong_file / timeout / 600 / 38 |
| rich_3782 | never | no_patch / timeout / 423 / 29 | right_file_wrong_fix / submitted / 364 / 36 |
| rich_3938 | never | no_patch / timeout / 421 / 60 | partial_files / timeout / 577 / 48 |
| rich_3469 | never | no_patch / timeout / 415 / 52 | no_patch / turn budget (labelled sandbox_error) / 471 / 60 |
| rich_3935 | never | wrong_file / timeout / 415 / 32 | wrong_file / timeout / 593 / 55 |
| requests_7427 | never | right_file_wrong_fix / submitted / 135 / 9 | right_file_wrong_fix / submitted / 286 / 18 |
| fastapi_14301 | always | resolved / 107 / 18 | resolved / 320 / 33 |
| fastapi_5077 | always | resolved / 248 / 25 | resolved / 462 / 41 |
| rich_2725 | always | resolved / ended_no_submit / 417 / 38 | resolved / submitted / 112 / 12 |
| rich_3043 | always | resolved / 112 / 13 | resolved / 253 / 21 |
| requests_6644 | always | resolved / 215 / 25 | resolved / 247 / 23 |

- Where Run4's 11 no_patch tasks went in Run5: 3 resolved (fastapi_14419, fastapi_14616, rich_3521), 3 wrong_file (fastapi_15661, rich_3105, rich_4079), 2 right_file_wrong_fix (fastapi_15763, rich_3782), 1 partial_files (rich_3938), 2 still no_patch (rich_3063 timed out with zero edits; rich_3469 ran out of turns with zero edits) — `.tasks`.
- The tool-call budget became binding more often: Run5 tasks at 59-60 calls were fastapi_14851, rich_3772, rich_4075, rich_4079, rich_3469 (5), against rich_4079 and rich_3938 in Run4 (2) — `.tasks` `tool_calls`.

### Inferences
- The stall rule plus extra time does what it was meant to do mechanically (fewer empty diffs: 11 -> 2). But of the 9 tasks that gained a patch, only 3 resolved (all sometimes-solved). The other 6 became wrong_file or right_file_wrong_fix, and in the never-solved stratum none resolved. Forced or late "best-guess" edits mostly land as wrong fixes.
- Two of the three losses (rich_3506, rich_3278) are right-file-wrong-fix on tasks Run4 solved. That is consistent with a fix quality or variance issue rather than a localisation issue. rich_3506's single edit came at 602 s, the very end of the session, against 320 s in Run4.

### Gaps
- `edits_source` only detects edit_file/write_file-style edits. Edits made via `run_command` (sed, python) may be missed, which is why fastapi_14851's Run4 patch shows 2 edits while its Run5 trajectory shows none. Edit timings below carry that caveat.

## 3. Timing: agent time per task, Run5 resolve times vs 7/8/9-min caps, session timeouts

### Takeaway
Run5 spends 26% more time on the same 30 tasks (2.96 h -> 3.72 h solve time). Tasks that both runs resolve take +37% longer, and first edits move later by about 80 s. Of Run5's 14 resolves, 5 submitted after 420 s and 2 after 480 s and after 540 s. But only fastapi_15589 had its final source edit after 420 s, so with identical trajectories a hard 7-min cap would have kept about 13 of the 14 patches. Session timeouts halved (12 -> 6).

### Cited Findings
- Totals on the 30 tasks: solve_time sum Run4 2.96 h -> Run5 3.72 h (+25.8%); agent time 2.80 h -> 3.52 h. Mean solve_time 355 s -> 447 s; median 419 s -> 434 s. By stratum, mean solve_time Run4 -> Run5: always 224 -> 282 s, never 392 -> 481 s, sometimes 375 -> 479 s — `.tasks` `solve_time`, `agent_time_s`.
- On the 11 tasks resolved in both runs, mean agent time went 272 s -> 373 s (sum 2,988 -> 4,100 s), and 9 of 11 took longer: e.g. fastapi_15589 334 -> 601, fastapi_5624 250 -> 572, fastapi_14301 107 -> 320, fastapi_5077 248 -> 462, fastapi_11194 196 -> 380. The exception is rich_2725, 417 -> 112 s — `.tasks`.
- First source edit on the 10 both-resolved tasks with a detected edit: mean 146 s (Run4) -> 229 s (Run5), later in 8/10 (fastapi_15589 218 -> 521 s; fastapi_5077 207 -> 342 s; fastapi_11194 141 -> 272 s) — `.calls` (`edits_source`, `t_call_s`).
- Run5 resolves, with submit time and last source-edit time (s): fastapi_14419 330/266; fastapi_14616 404/329; fastapi_15589 597/521; fastapi_14851 421/none (empty patch); fastapi_9425 369/312; fastapi_9753 350/311; fastapi_11194 377/272; fastapi_5624 569/131; rich_3521 380/339; fastapi_14301 317/270; fastapi_5077 456/401; rich_2725 108/90; rich_3043 250/72; requests_6644 245/130 — `.calls` (`submitted`, `edits_source`).
- Resolves needing more than each cap, by session end (agent_time_s):
  - more than 420 s: 5 (fastapi_14616 439, fastapi_15589 601, fastapi_14851 423, fastapi_5624 572, fastapi_5077 462);
  - more than 480 s: 2 (fastapi_15589, fastapi_5624);
  - more than 540 s: 2 (same two).
- Resolves needing more than each cap, by last source edit: more than 420 s, only fastapi_15589 (521 s); more than 480 s, fastapi_15589; more than 540 s, none — `.calls`.
- fastapi_15589 submitted at 597 s, 3 s before the 600 s cap — `.calls`.
- Session timeouts on the 30: Run4 12 (40%) plus 2 ended_no_submit at 417-423 s (effectively clock-bound). Run5 6 (20%: rich_3506, rich_3063, fastapi_15661, rich_3105, rich_3938, rich_3935), plus 1 turn-budget stop (rich_3469). None of Run5's 6 timeouts resolved — `.tasks` `termination`.
- Tasks whose agent time reached within 5 s of each cap in Run5: 420 s 15/30, 480 s 11/30, 540 s 8/30, 600 s 7/30 (the 6 timeouts plus fastapi_15589) — `.tasks`.
- Stall-rule compliance looks low. `get_status` was called only 10 times across the 30 Run5 tasks (mean 0.33 per task, at most 1 per task), against 9 times in Run4, although the rule asks for a call every 5 tool calls before the first edit — `.calls` `function == "get_status"`.

### Inferences
- Most of the extra time is not used to reach the patch. On resolved tasks the final edit usually came well before submit (e.g. fastapi_5624: edit at 131 s, submit at 569 s). The rescaled plan ("plan for about 50 calls", verify until call 29, stop at call 40) stretches verification. Under a 7-min cap the harness scores the working tree, so most of these resolves would likely have survived. This assumes the same trajectory, which a 7-min prompt would not produce.
- With get_status rarely called, the agent mostly cannot see the "<300 s remaining" trigger. So the stall rule's time branch probably fired rarely, and the effect is more likely from the changed call plan and the longer clock than from the stall rule as written. Other notes should confirm this from the traces.

### Gaps
- Turn-level attribution of where the extra ~100 s per task goes (LLM latency vs. tool execution vs. more calls) was not computed here.

## 4. Wall-time projection for 8/9/10-min caps on the 129-task set

### Takeaway
Every cap of 8 minutes or more puts a 129-task evaluation at or above the 12-hour limit. Projections: about 12.0-13.4 h at 8 min, 12.5-13.9 h at 9 min, 12.9-14.3 h at 10 min. Run4's 7-min 129-task run already used 11.29 h (94% of 12 h). Run5's own observed +25.8% on the 30 tasks, applied to 129, gives about 14.2 h. Projected share of tasks hitting the clock: about 34% at 8 min, 25% at 9 min, 21% at 10 min (Run4 at 7 min: 42/129 = 32.6% session timeouts).

### Cited Findings
- Run4 129-task baseline: sum solve_time 11.29 h (this equals the stated wall time, so evaluation time is about the sum of per-task solve times), 42 session timeouts, 35 resolved. 49 tasks were "clock-bound" (session_timeout or agent_time of 410 s or more), totalling 5.90 h; the other 80 totalled 5.39 h. Mean per-task overhead (solve_time minus agent time) was 17 s, max 318 s (test timeouts) — `Experiment("0.17_run4").tasks`.
- Of the 30 tasks, 15 were clock-bound in Run4 (fastapi_14419, fastapi_14616, fastapi_14851, rich_3521, rich_3772, rich_4075, rich_3063, fastapi_15763, fastapi_15661, rich_3105, rich_3782, rich_3938, rich_3469, rich_3935, rich_2725) — `.tasks`.
- Method (stratified). For cap C, each Run5 task's time is taken as min(agent_time_5, C) + overhead_5. Run4-clock-bound tasks in the 129 get the mean capped Run5 time of the 15 clock-bound sample tasks. Non-clock-bound Run4 tasks are scaled by the ratio of capped Run5 to Run4 solve time among the 15 non-clock-bound sample tasks. Naive method: scale 11.29 h by the 30-task ratio of capped-Run5 to Run4 solve time. Results:

| cap | Run5 sample hitting cap (of 30) | projected clock-hit share, 129 | stratified proj. | naive proj. | calibrated proj.* |
|---|---|---|---|---|---|
| 7 min (420 s) | 15 | 46% | 12.55 h | 12.39 h | 11.29 h (actual Run4) |
| 8 min (480 s) | 11 | 34% | 13.35 h | 13.22 h | 12.01 h |
| 9 min (540 s) | 8 | 25% | 13.86 h | 13.74 h | 12.47 h |
| 10 min (600 s) | 7 | 21% | 14.30 h | 14.19 h | 12.86 h |

  *Calibrated = stratified(C) / stratified(7 min) × 11.29 h. It removes the part of the increase that comes from Run5's prompt making even short tasks longer: capping Run5 trajectories at 7 min still gives 12.55 h, against 11.29 h actually observed for Run4. Source: computed from `.tasks` of both runs.
- Upper bound if every task ran to the cap (plus 17 s mean overhead): 8 min 17.8 h, 9 min 20.0 h, 10 min 22.1 h — computed.

### Inferences
- Assumptions: (a) the 129-task wall time is about the sum of solve times, with no parallelism; Run4's sum matches the stated 11.29 h. (b) Truncating Run5 trajectories approximates behaviour under a shorter cap. In practice the prompt would state the shorter budget, and the agent would plan for fewer calls and edit earlier. (c) The 30 stratified tasks represent the 129 within their clock-bound / non-clock-bound group. Clock-bound tasks are over-represented in the sample (15/30 against 49/129), which the stratified method reweights for. (d) Per-task overhead, including 300 s test timeouts, stays as observed.
- The calibrated column is the most optimistic reading. Even so, 8 min leaves about 0 h of headroom and 9-10 min exceed 12 h on 129 tasks. If the leaderboard set is larger or slower than the local 129, any cap above 7 min risks a submission timeout unless the per-task prompt also keeps easy tasks short. Run5's prompt made always-solved tasks 26% slower (224 -> 282 s).

### Gaps
- The leaderboard task count and per-task overhead are unknown, so the 12-h fit is judged only against the local 129-task set.
- No run used 8 or 9 minutes, so those rows are interpolations from a 10-min-prompted trajectory.

## 5. Run5 vs historical expectation for these 30 tasks

### Takeaway
Run5's 14/30 is +1.4 over the history-based expectation of 12.58 (Poisson-binomial SD about 1.72), i.e. +0.8 SD. It ties Run4 and 0.17_run3 (both 14/30). This is within run-to-run noise and is no evidence that the stall rule or the 10-min cap improved resolution.

### Cited Findings
- Sum of per-task historical resolve rates over the 30 tasks: 12.58 (runs 0.15_run1, 0.17_run1-4, vanilla_run1-3, v3_run1_lora16; 4-9 runs per task); excluding 0.17_run4: 12.33. Poisson-binomial SD = sqrt(sum p(1-p)) = 1.72 — `analysis_logs/solvable_history.parquet`.
- Prior runs on these exact 30 tasks: 0.17_run2 12/30, 0.17_run3 14/30, 0.17_run4 14/30, v3_run1_lora16 11/30, vanilla_run3 13/29 — `analysis_logs/solvable_history.parquet` grouped by run.
- Per-stratum expectations: the 9 never-solved tasks all have historical rate 0 and the 5 always-solved all have rate 1.0, so the expectation for those 14 tasks is 5.0, and Run5 delivered exactly 5. The 16 sometimes-solved tasks sum to 7.58 expected (rates 0.20-0.89), and Run5 got 9, the same as Run4 — `solvable_history.parquet`.
- Run5 gains in context: fastapi_14419 and fastapi_14616 had historical rate 0.22 (2/9), rich_3521 0.20 (1/5). Run5 losses: rich_3506 0.20, rich_3772 0.20, rich_3278 0.60 — `solvable_history.parquet`.

### Inferences
- Run5 resolved three low-probability tasks (rates 0.20-0.22) and lost two other low-probability ones (0.20). That is what sampling noise on 20%-rate tasks looks like, not a directional effect.
- The empty-patch resolve of fastapi_14851 (historical rate 0.67) also counts toward both runs' 14. Without it the earned count is 13 in Run5, below Run4's 14, though still within noise.
- The strata were defined using the same history, Run4 included. So the never and always strata are pinned by construction (0 and 5), and only the 16 sometimes-solved tasks carry signal. On those, Run5 equals Run4 (9/16) and beats expectation (7.58) by about 1.4, which is noise.

### Gaps
- The history includes Run4 itself, so the expectation is not independent of the parent run. Excluding Run4 lowers it to 12.33, which does not change the conclusion.
- One run per configuration: there are no Run5 replicates to estimate its own variance.
