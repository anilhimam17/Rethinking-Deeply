# Stall rule mechanism in 0.17_run5 vs 0.17_run4 (30 stall10 tasks)

Scope: the 30 task IDs in `analysis_logs/stall10_task_ids.txt`, both runs. Data from `Experiment("0.17_run4")` / `Experiment("0.17_run5")` (`.tasks`, `.calls`, `.steps`), the raw trace JSONs (for `get_status` payloads and `read_file` line ranges), and the result parquets. Scratch scripts lived outside the repo; no repo files were changed besides this note.

Definitions used throughout:
- "Call N" = the analyzer's `budget_index` (counted calls: run_command/read_file/edit_file/write_file). `get_status` and `submit_patch` are free and carry the budget index of the preceding counted call.
- "First source edit" = first main-agent call with `edits_source == True` (edit_file/write_file, or a run_command classified `python_edit`/`shell_write` that rewrites a non-test file), outcome ok.
- "Pre-edit" = calls before the first source edit (all calls if the task never edited).
- "Reproduction script" = run_command with `command_kind == "python"` (a python run that does not rewrite a workspace file). 309 of 317 such Run5 runs (216 of 219 in Run4) are heredoc or `/tmp` scripts, so this count is close to "repro/probe scripts" but also includes introspection probes. Treat it as an upper bound on "reproduction scripts".
- Times are trace `elapsed_s`. The get_status payload in `traces/traces_0.17_run5/trace_fastapi_11194.json` shows `agent_elapsed_seconds` 362.3 at trace time 367.8 s, so "<300 s remaining" on the 600 s Run5 clock is about trace time >305 s.

Bundle diff (verified): Run5 changes the budget line ("10-minute wall clock ... plan for about 50 calls"), adds the STALL RULE as item 6, changes the get_status guidance to "every 5 calls until your first edit ... then right after Call 30", moves milestones (verify 15-29, submit 30+, STALL STOP line, stop exploring at Call 40 or <120 s), and sets `max_time_minutes: 10` — [prompt diff](submission_logs/submission_0.17_run4/prompts/system.md) vs [Run5 prompt](submission_logs/submission_0.17_run5/prompts/system.md); [Run5 eval_config](submission_logs/submission_0.17_run5/eval_config.yaml).

## Q1. get_status usage and compliance with "every 5 calls until first edit"

### Takeaway
The model ignored the get_status cadence entirely. Run5 has **0 get_status calls before a first source edit in all 30 tasks**, against 146 that the rule called for. The 10 get_status calls it did make, one per task in 10 tasks, came after the edit, mostly as a pre-submit check.

### Cited Findings
- Run5: 10 of 30 tasks called get_status, exactly once each (10 calls in total). All 10 came after the first source edit — [Run5 traces](traces/traces_0.17_run5/), [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet).
- Run5 get_status call index, then seconds remaining from the payload: fastapi_14419 call 20, 279 s; fastapi_9425 call 39, 270 s; fastapi_11194 call 30, 238 s; fastapi_5624 call 11, 401 s; rich_3521 call 17, 225 s; rich_3278 call 18, 262 s; rich_3480 call 10, 480 s; fastapi_15763 call 52, 238 s; rich_3782 call 35, 243 s; rich_3043 call 19, 402 s — [Run5 traces](traces/traces_0.17_run5/).
- Expected compliance: floor(pre-edit counted calls / 5) gives 146 expected pre-edit get_status calls across 29 tasks in Run5 (796 pre-edit counted calls). Actual: 0. The one task with fewer than 5 pre-edit calls is fastapi_15763 (first edit at call 3) — [Run5 calls frame](traces/traces_0.17_run5/).
- Run4 (prompt: "right after Call 15 and right after Call 25"): 9 of 30 tasks called get_status once each. 1 call came before a first edit: fastapi_15661 at call 15 with 167 s left, and it never edited. The others were post-edit: fastapi_9753 call 40, fastapi_11194 call 21, fastapi_5624 call 12, rich_3506 call 8, rich_3772 call 23, rich_3480 call 17, fastapi_5077 call 24, rich_3043 call 11 — [Run4 traces](traces/traces_0.17_run4/).
- Run5 get_status was mostly the last step before submitting. In 7 of 10 tasks submit_patch followed within 1-2 counted calls: fastapi_14419 (20 then submit at call 21), fastapi_9425 (39 then 40), fastapi_11194 (30 then 31), rich_3521 (17 then 18), rich_3278 (18 then 19), rich_3782 (35 then 36), rich_3043 (19 then 21). The other three: rich_3480 (10 then 14), fastapi_15763 (52 then 56), fastapi_5624 (11 then 42). Only fastapi_11194 matches "right after Call 30" — [Run5 traces](traces/traces_0.17_run5/).
- Agent reasoning: no Run5 main-agent message mentions the stall rule. A search for `\bstall|STALL|seconds remaining|time remaining|best[- ]guess|Call 40|every 5` found none. Every Run5 message that mentions get_status is a pre-submit "call get_status and then submit_patch" (fastapi_11194 step 33, fastapi_5624 step 14, rich_3480 step 13), or a reaction to a 60/60 budget (fastapi_14851 step 63, rich_3469 step 63) — [Run5 traces](traces/traces_0.17_run5/).

### Inferences
- The STALL RULE's clock mechanism never ran. The model treated get_status as the Step-4 "once more before submit" check, as in Run4, and did not use it as a periodic clock while exploring. The only change in get_status use is +1 task (9 to 10), and the pre-edit count fell from 1 to 0.

### Gaps
- Whether the rule's text changed behaviour without any explicit reference to it cannot be measured from tool calls. See Q3/Q5 for the indirect signals.

## Q2. Reproduction scripts and repeated reads/searches before the first edit

### Takeaway
The "at most ONE reproduction script" limit was not followed. Pre-edit python runs rose from 154 to 221 (21.4 to 27.8 per 100 pre-edit calls), and only 4 Run5 tasks stayed at ≤1. Identical searches roughly halved. Repeated reads did not change.

### Cited Findings
- Pre-edit python (repro/probe) runs, totals: Run4 154 (720 pre-edit counted calls, 21.4 per 100); Run5 221 (796 pre-edit calls, 27.8 per 100). Median per task 4 (Run4) vs 5 (Run5). Tasks at ≤1: Run4 5 (fastapi_14851, fastapi_15661, rich_3105, fastapi_14301, rich_3043); Run5 4 (fastapi_14851, fastapi_15763, fastapi_15661, rich_3043) — [Run4 traces](traces/traces_0.17_run4/), [Run5 traces](traces/traces_0.17_run5/).
- Per-task pre-edit python runs, Run4 → Run5: fastapi_14419 2→3, fastapi_14616 17→4, fastapi_15589 4→10, fastapi_14851 0→0, fastapi_9425 6→14, fastapi_9753 7→10, fastapi_11194 3→5, fastapi_5624 3→2, rich_3506 2→16, rich_3521 14→8, rich_3772 4→5, rich_4075 5→14, rich_3063 15→33, rich_4079 3→8, rich_3278 8→6, rich_3480 3→2, fastapi_13920 5→4, fastapi_15763 5→1, fastapi_15661 0→0, rich_3105 1→9, rich_3782 10→6, rich_3938 9→5, rich_3469 5→5, rich_3935 10→32, requests_7427 2→4, fastapi_14301 1→4, fastapi_5077 4→6, rich_2725 3→2, rich_3043 0→0, requests_6644 3→3 — [Run4 traces](traces/traces_0.17_run4/), [Run5 traces](traces/traces_0.17_run5/).
- Exact re-reads before the first edit (same filepath and line range): Run4 18 in 8 tasks, Run5 19 in 9 tasks (2.5 vs 2.4 per 100 pre-edit calls). Biggest Run5 counts: fastapi_14851 6, rich_4075 3. Same-file re-reads at any range: 190 vs 220 — [Run5 traces](traces/traces_0.17_run5/).
- Identical search commands before the first edit: Run4 19 in 9 tasks; Run5 11 in 6 tasks (2.6 vs 1.4 per 100 pre-edit calls). Run5 repeats: fastapi_14851 3, rich_3772 3, rich_3938 2, rich_4079 1, rich_3935 1, fastapi_5077 1 — [Run5 traces](traces/traces_0.17_run5/).
- Specific violations: rich_3506 ran 16 python scripts before editing (calls 3-22, mostly variations on `Segment("​​")` splits), rich_3063 ran 33 and never edited, rich_3935 ran 32 (22 of them after ~305 s) — [trace_rich_3506](traces/traces_0.17_run5/trace_rich_3506.json), [trace_rich_3063](traces/traces_0.17_run5/trace_rich_3063.json), [trace_rich_3935](traces/traces_0.17_run5/trace_rich_3935.json).

### Inferences
- The rule's anti-repeat clause may account for the drop in identical searches, but the numbers are small (19 vs 11). The repro limit had no visible effect. The longer clock and "plan for about 50 calls" seem to have bought more probe scripts, especially on rich tasks where the model iterates on Python probes.

### Gaps
- `command_kind == "python"` does not separate "reproduce the bug" from "inspect an object". Separating them would need reading each script.

## Q3. First source edit timing, never-edit and timeout-without-edit counts

### Takeaway
Far fewer tasks ended without an edit (never-edit 11 → 3, timed out with no edit 10 → 1). But among tasks that edited in both runs, the first edit came later in Run5 (median +106 s, later in 14 of 18). The model stretched its exploration into the longer clock; the rule did not make it edit sooner.

### Cited Findings
- Median first edit among tasks that edited: Run4 call 12 at 179 s (19 tasks); Run5 call 18 at 272 s (27 tasks) — [Run4 parquet](experiment_logs/experiment_0.17_run4.parquet), [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet), traces.
- Paired, the 18 tasks that edited in both runs: median 173 s → 262.5 s, median delta +106 s, 14 of 18 later in Run5. Larger delays: fastapi_15589 218→521 s, rich_3506 320→602 s, rich_3935 301→585 s, rich_3772 316→447 s, rich_4075 297→448 s, fastapi_9753 179→304 s, fastapi_11194 141→272 s, fastapi_5077 207→342 s, requests_7427 111→240 s — [traces](traces/traces_0.17_run5/).
- Per-task first edit, call/s, Run4 → Run5: fastapi_14419 none→15/266; fastapi_14616 none→18/167; fastapi_15589 12/218→27/521; fastapi_14851 35/319→none; fastapi_9425 24/225→35/312; fastapi_9753 13/179→25/304; fastapi_11194 15/141→25/272; fastapi_5624 9/167→8/131; rich_3506 7/320→28/602; rich_3521 none→15/339; rich_3772 16/316→56/447; rich_4075 33/297→60/448; rich_3063 none→none; rich_4079 none→56/464; rich_3278 16/326→13/253; rich_3480 11/113→7/95; fastapi_13920 11/116→10/185; fastapi_15763 none→3/47; fastapi_15661 none→16/225; rich_3105 none→26/346; rich_3782 none→31/338; rich_3938 none→40/417; rich_3469 none→none; rich_3935 28/301→54/585; requests_7427 6/111→13/240; fastapi_14301 10/73→13/117; fastapi_5077 18/207→27/342; rich_2725 9/102→10/90; rich_3043 5/55→9/72; requests_6644 10/93→11/130 — [traces](traces/traces_0.17_run5/).
- Never edited: Run4 11 (fastapi_14419, fastapi_14616, rich_3521, rich_3063, rich_4079, fastapi_15763, fastapi_15661, rich_3105, rich_3782, rich_3938, rich_3469); Run5 3 (fastapi_14851, rich_3063, rich_3469) — [traces](traces/traces_0.17_run4/).
- Session timeouts: Run4 12, of which 10 had no edit; Run5 6 (rich_3506, rich_3063, fastapi_15661, rich_3105, rich_3938, rich_3935), of which 1 had no edit (rich_3063). rich_3469 ended on "Agent exceeded turns budget (80 turns)" with no patch — [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet).
- 9 of Run4's 11 never-edit tasks edited in Run5. 8 of those 9 made the first edit before 420 s, so within Run4's clock: fastapi_15763 47 s, fastapi_14616 167 s, fastapi_15661 225 s, fastapi_14419 266 s, rich_3782 338 s, rich_3521 339 s, rich_3105 346 s, rich_3938 417 s. rich_4079 edited at 464 s — [traces](traces/traces_0.17_run5/).
- The agent's reasoning just before these early first edits is ordinary diagnosis with no reference to time or stalling. Examples: fastapi_14419 step 17, "So my plan is: 1. Add `uses_scopes`..."; fastapi_14616 step 20, "The reproduction script failed as expected!"; rich_3521 step 17 quotes the `pos` code it will change; fastapi_15763 step 6 retries a failed edit_file through a Python fallback — [Run5 traces](traces/traces_0.17_run5/).

### Inferences
- The fall in never-edit timeouts has two plausible causes that one run cannot separate: (a) the prompt text (STALL RULE wording, "plan for about 50 calls") nudged some exploration-heavy Run4 tasks to commit sooner, e.g. fastapi_14616 (17 → 4 pre-edit python runs) and fastapi_14419 (16 → 6 reads); (b) run-to-run variance. The stall rule's clock trigger can be ruled out (Q1/Q4). On tasks that edited in Run4, the dominant effect is the opposite: the first edit moved later.

### Gaps
- No replicate runs, so per-task first-edit shifts cannot be separated from sampling noise.

## Q4. Did the STALL STOP (<300 s, no edit) or the late TIME STOP (<120 s / Call 40) fire?

### Takeaway
STALL STOP never fired. It needs a pre-edit get_status, and none was made. 15 Run5 tasks passed the ~300 s-remaining point without an edit and mostly kept exploring. The <120 s stop never triggered either (lowest get_status reading 225 s). The Call-40 stop was followed in only 4 of the 12 tasks that reached call 40.

### Cited Findings
- Run5 tasks still unedited at trace time ~305 s, with counted calls made between 305 s and the first edit (or the end): fastapi_9425 0 (edit at 312 s); rich_3782 2; fastapi_5077 2; rich_3521 3; rich_3105 4; rich_3772 9; rich_3938 9; rich_4075 10; fastapi_15589 11; rich_3063 11 (all python, never edited); fastapi_14851 13 (7 reads, 6 searches, never edited); rich_4079 13; rich_3506 14 (9 python); rich_3469 20 (11 reads, 8 searches, never edited); rich_3935 25 (22 python) — [Run5 traces](traces/traces_0.17_run5/).
- None of these 15 tasks called get_status before editing, so the model never saw a "<300 s" reading. No message references the rule (Q1). The 5 tasks that edited within ≤4 calls after ~305 s were already about to edit, judging by their preceding messages (e.g. rich_3521 step 17) — [Run5 traces](traces/traces_0.17_run5/).
- <120 s TIME STOP: every Run5 get_status reported between 225 s and 480 s remaining, so it never applied. Of the 6 session timeouts, none called get_status at all — [Run5 traces](traces/traces_0.17_run5/).
- Call-40 STOP, 12 Run5 tasks reached call 40. Submitted at or shortly after call 40: fastapi_9425 (submit at call 40, 369 s), fastapi_5077 (41, 456 s), fastapi_14616 (42, 404 s), fastapi_5624 (42, 569 s). Kept going: rich_4075 (call 40 at 170 s, first edit at call 60, submit 450 s), rich_3772 (call 40 at 226 s, first edit call 56, submit call 59), fastapi_15763 (call 40 at 249 s, submit call 56), fastapi_14851 (call 40 at 260 s, ran to 60), rich_4079 (call 40 at 266 s, first edit call 56), rich_3469 (call 40 at 302 s, ran to 60 then turn limit), rich_3935 (call 40 at 393 s, first edit call 54, timed out), rich_3938 (call 40 at 417 s, timed out unsubmitted) — [Run5 traces](traces/traces_0.17_run5/).

### Inferences
- With get_status the only clock, a rule triggered by get_status readings cannot work unless the model actually calls it. A harness-side check, such as injecting remaining time into tool observations, would be the only way to make a time-triggered stop reliable. That is outside the bundle's control unless done through a tool the model already calls.

### Gaps
- None for this question.

## Q5. Never-solved stratum (fastapi_13920, fastapi_15763, fastapi_15661, rich_3105, rich_3782, rich_3938, rich_3469, rich_3935, requests_7427)

### Takeaway
**None of the 9 resolved in Run5**, so there is no resolving edit to attribute. Run5 turned the stratum from mostly "no patch" into "patch on the wrong file or wrong fix": 8 of 9 now have a source patch, against 3 of 9 in Run4.

### Cited Findings
- Run5 outcome, failure mode, first edit, end: fastapi_13920 wrong_file (call 10/185 s, submitted 368 s); fastapi_15763 right_file_wrong_fix (call 3/47 s, 56 calls, submitted 387 s); fastapi_15661 wrong_file (call 16/225 s, 8 source edits, timeout); rich_3105 wrong_file (call 26/346 s, timeout); rich_3782 right_file_wrong_fix (call 31/338 s, submitted 362 s); rich_3938 partial_files (call 40/417 s, timeout); rich_3469 no_patch (never edited, 60 calls, then 80-turn limit); rich_3935 wrong_file (call 54/585 s, timeout); requests_7427 right_file_wrong_fix (call 13/240 s, submitted 282 s) — [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet), [traces](traces/traces_0.17_run5/).
- Run4 for the same 9: 6 never-edit session timeouts (fastapi_15763, fastapi_15661, rich_3105, rich_3782, rich_3938, rich_3469); rich_3935 wrong-file edit then timeout; fastapi_13920 wrong_file submitted; requests_7427 right_file_wrong_fix submitted at 131 s — [Run4 parquet](experiment_logs/experiment_0.17_run4.parquet).
- rich_3469 in Run5: an edit_file at call 58 (439 s) returned edit_no_match. submit_patch at 451 s returned `{"status": "ok", "patch_size": 0}`. A `sed -i` then hit budget_exhausted, and the agent called submit_patch 18 more times (457-471 s) until "Agent exceeded turns budget (80 turns)" — [trace_rich_3469](traces/traces_0.17_run5/trace_rich_3469.json).

### Inferences
- For this stratum the binding constraint is now localization and fix quality (4 wrong_file, 3 right_file_wrong_fix, 1 partial), not stalling. More wall clock or stall pressure is unlikely to move it.

### Gaps
- Whether any Run5 patch in this stratum was close to the gold fix (e.g. partially passing FAIL_TO_PASS) was not checked against test output.

## Q6. Paired outcome flips and the role of the extra 3 minutes

### Takeaway
On these 30 tasks, resolved went 14 → 14: 3 gained, 3 lost (McNemar 3 vs 3, no signal). Every gained task finished its resolving edit and submit before 420 s. Every Run5 resolution that submitted after 420 s was already resolved in Run4, and faster. The extra 3 minutes produced no gain here. One Run5 "resolution" (fastapi_14851) has an empty patch.

### Cited Findings
- Gained (Run4 unresolved → Run5 resolved): fastapi_14419 (last source edit 266 s, submit 330 s), fastapi_14616 (last edit 329 s, submit 404 s), rich_3521 (edit 339 s, submit 380 s). All three were never-edit session timeouts in Run4 — [Run5 traces](traces/traces_0.17_run5/), [Run4 parquet](experiment_logs/experiment_0.17_run4.parquet).
- Lost (Run4 resolved → Run5 unresolved): rich_3506, rich_3772, rich_3278 — see Q7 — [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet).
- Run5 resolutions submitted after 420 s: fastapi_15589 (first and only edit at call 27, 521 s; submit 597 s, 3 s before the cap), fastapi_5624 (edit 131 s, submit 569 s), fastapi_5077 (last edit 401 s, submit 456 s), fastapi_14851 (no edit, submit 421 s). All four were resolved in Run4 with submits/ends at 332, 247, 244 and 423 s — [traces](traces/traces_0.17_run4/).
- Median submit time of resolved tasks: Run4 277.5 s → Run5 373 s. Examples of the same task submitted later: fastapi_14301 103 → 317 s, fastapi_11194 193 → 377 s, rich_3043 109 → 250 s — [traces](traces/traces_0.17_run5/).
- fastapi_14851 in Run5 is resolved with prediction `NO_PATCH` (0 source edits, 60 calls). Across runs this task resolves with an empty patch in 0.17_run1, vanilla_run1, vanilla_run2 and 0.17_run5, but not in 0.15_run1 or v3_run1_lora16: its hidden tests are not reliably discriminating — [experiment_logs/*.parquet](experiment_logs/).

### Inferences
- Discounting fastapi_14851, the 10-minute cap mainly moved work later: the same tasks were solved later, and fastapi_15589 nearly missed. Any effective change came from tasks that committed earlier, before 420 s. That fits a prompt effect or noise, not a clock-length effect.

### Gaps
- The 30 tasks are a selected subset (stall10), not a random sample. A full 129-task paired comparison is needed for a rate claim.

## Q7. Harm: premature best-guess edits, crowding by get_status, compactions

### Takeaway
No trace shows a premature best-guess edit forced by the rule; it never fired. The Run5 losses come from the opposite failure: exploration that ran longer, which the longer clock allowed. get_status could not have crowded anything out (10 free calls). Compactions rose with the longer sessions (46 → 63).

### Cited Findings
- rich_3506 (lost): in Run4, edited at call 7 (320 s) and submitted at 364 s, resolved. In Run5, 16 python probe runs before the first edit, which came at call 28 at 602 s and was cut off by the session timeout (right_file_wrong_fix). No get_status call — [trace_rich_3506 Run5](traces/traces_0.17_run5/trace_rich_3506.json), [Run4](traces/traces_0.17_run4/trace_rich_3506.json).
- rich_3772 (lost): in Run4, first edit call 16 (316 s), resolved. In Run5, reached call 40 at 226 s, kept exploring (2 exact re-reads, 3 repeated searches before the edit), first edit at call 56 (447 s) in the wrong file, submitted at call 59 — [trace_rich_3772 Run5](traces/traces_0.17_run5/trace_rich_3772.json).
- rich_3278 (lost): the Run5 edit came earlier (call 13, 253 s, vs call 16, 326 s in Run4). It followed 6 regex-probe scripts, with no get_status before it and no time reasoning. The regex change differs: Run4 changed `[(@-Z` to `[(0-Z`; Run5 changed it to `[0-?(@-Z` and added a tokenizer branch. Result: right_file_wrong_fix, submitted at 345 s with 262 s remaining. This is fix-content variance, not rule pressure — [trace_rich_3278 Run5](traces/traces_0.17_run5/trace_rich_3278.json), [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet), [Run4 parquet](experiment_logs/experiment_0.17_run4.parquet).
- Earliest Run5 edit: fastapi_15763 at call 3 (47 s), then 53 more calls to a right_file_wrong_fix. The message before it (step 6) is about retrying a failed edit_file, not about time — [trace_fastapi_15763](traces/traces_0.17_run5/trace_fastapi_15763.json).
- Compactions (analyzer `n_compactions`), totals Run4 46 → Run5 63; median 1 → 2. Per task Run4 → Run5: fastapi_14419 2→1, fastapi_14616 1→2, fastapi_15589 1→3, fastapi_14851 2→4, fastapi_9425 1→2, fastapi_9753 1→1, fastapi_11194 1→2, fastapi_5624 1→3, rich_3506 1→2, rich_3521 1→1, rich_3772 2→3, rich_4075 2→3, rich_3063 1→2, rich_4079 3→4, rich_3278 1→1, rich_3480 0→0, fastapi_13920 2→1, fastapi_15763 2→2, fastapi_15661 3→3, rich_3105 5→6, rich_3782 2→1, rich_3938 2→3, rich_3469 3→3, rich_3935 2→3, requests_7427 0→1, fastapi_14301 0→1, fastapi_5077 1→2, rich_2725 2→0, rich_3043 0→2, requests_6644 1→1 — [Run4 steps](traces/traces_0.17_run4/), [Run5 steps](traces/traces_0.17_run5/).

### Inferences
- The risk the rule was meant to prevent, endless exploration, was replaced by the same exploration over a longer clock. The risk it could have created, wrong forced guesses, never materialised because the trigger never fired.

### Gaps
- Whether higher compaction counts degraded specific trajectories (e.g. a lost file location after compaction) was not traced line by line.

## Q8. Tool-call/turn usage, output tokens, speed

### Takeaway
Sessions are longer: median calls 27 → 36, turns 28.5 → 38. Hits on the 60-call limit went 2 → 3 and on the 80-turn limit 0 → 1. Output tokens rose 24%, in line with the longer sessions. Generation speed is unchanged at about 34-35 s per 1k output tokens.

### Cited Findings
- Tool calls (parquet `tool_calls`): median 27 (Run4) vs 36 (Run5). 60-call hits: Run4 rich_4079, rich_3938; Run5 fastapi_14851, rich_4075, rich_3469 — [Run4 parquet](experiment_logs/experiment_0.17_run4.parquet), [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet).
- Main-agent LLM turns: median 28.5 vs 38. 80-turn hit: Run5 rich_3469 only (60 calls + 18 repeated submit_patch, Q5). Highest others in Run5: rich_4075 62, rich_3772 61, rich_4079 61, fastapi_14851 63, fastapi_15763 60 — [traces](traces/traces_0.17_run5/).
- Submitted (submit_patch ok): 16 of 30 (Run4) vs 24 of 30 (Run5) — [traces](traces/traces_0.17_run5/).
- Output (completion) tokens on the 30 tasks: 289,948 vs 359,528 (+24%); per-task median 11,091 vs 11,511 — [traces](traces/traces_0.17_run5/).
- Speed: non-tool agent time per 1k output tokens, pooled, 34.2 s (Run4) vs 34.7 s (Run5); per-task median 34.0 vs 34.3. Including tool time, pooled 34.8 vs 35.2 s/1k. Tool execution time is small in both runs (175 s vs 170 s across 30 tasks) — [traces](traces/traces_0.17_run5/).
- Agent time over the 30 tasks: 10,095 s → 12,660 s (+25%). Parquet solve_time: 10,652 s → 13,398 s — [Run5 parquet](experiment_logs/experiment_0.17_run5.parquet).

### Inferences
- With unchanged throughput, all extra cost is extra turns. On these 30 tasks, solve_time per task averages ~355 s (Run4) vs ~447 s (Run5). That matters against the 12-hour evaluation cap if Run5 settings were used on a larger leaderboard set.

### Gaps
- The extrapolation to the hidden leaderboard set (unknown size and per-task overhead) is not established here.
