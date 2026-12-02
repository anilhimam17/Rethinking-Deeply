# Temperature 0.7 vs 0.2: trajectory mechanisms in `0.17_run7` vs `0.17_run4` (30 tasks)

Scope: local trace data only, restricted to the 30 tasks in `analysis_logs/temp07_task_ids.txt` (19 sometimes-solved, 11 always-solved). "Sources" are repo files cited by path and task ID, relative to the repo root. The scratch scripts that produced the numbers lived in the session scratchpad and are not in the repo. Every number can be rebuilt from `experiment_logs/experiment_<run>.parquet`, `traces/traces_<run>/trace_<task>.json` and `Experiment("<run>")` in `src/rethinking_deeply/trace_analysis.py`.

How things were measured:
- **Runs.** Run7 = `submission_logs/submission_0.17_run7/` (temperature 0.7, top_k 64, top_p 0.95, thinking 1024, max output 8192, 8 min, prompt budget line "8-minute … about 40 calls"). Run4 = `submission_logs/submission_0.17_run4/` (temperature 0.2, 7 min, "7-minute … about 35 calls"). The diff between the two prompts is that one line only (`diff` of `prompts/system.md`). **So Run7 changes two things against Run4: temperature and +1 minute.** `progress/experiment_runs.md` (row `trace_0.17_run7`) already notes that the baseline mixes 7 min with temperature 0.2. The harness limits seen in the traces match: Run4 7.0 min and Run7 8.0 min, both 60 calls, 80 turns, 300 s per command (`Experiment.observed_limits`). `Experiment.audit()` is clean for both runs.
- **Thought tokens.** I used the same estimator as the Run5 notes: `completion − 0.26 × tool-arg chars − 25`. "Capped" means an estimated thought ≥ 900 tokens. A refit on these traces gives 0.33 tokens per message char and 0.24–0.25 per arg char in both runs. The residual SD is about 240 tokens because of 4 runaway calls (≥ 2,000 tokens), listed below.
- **"Ends mid-sentence"** means the last non-space character of the message is not one of `. ! ? : ` ) " ' *`.
- **Tool misuse** = `Experiment.calls.is_misuse` over non-free calls (`TOOL_MISUSE` in `trace_utilities.py`).
- **Gold files** come from `gold_fix` via `_gold_files`.
- **Diff similarity** is the Jaccard index of the sets of whitespace-normalised `+`/`-` lines.

Headline: Run4 22/30, Run7 21/30. Gained 3 (fastapi_14616, rich_4079, rich_3521), lost 4 (rich_3676, rich_3278, rich_3506, rich_3772). Exact McNemar on 3 vs 4 discordant pairs: p = 1.0. All 11 always-solved tasks stayed resolved. On the 20 tasks shared with Run5, all three runs resolve 13/20. Sources: [experiment_0.17_run4.parquet](experiment_logs/experiment_0.17_run4.parquet), [experiment_0.17_run7.parquet](experiment_logs/experiment_0.17_run7.parquet), [experiment_0.17_run5.parquet](experiment_logs/experiment_0.17_run5.parquet).

## Q1. Tool-call format health: did temperature 0.7 break tool calling?

### Takeaway
No. Run7's tool-call format is as healthy as Run4's, or slightly healthier, on the same 30 tasks:
- Tool misuse fell from 1.8% to 1.2%.
- Nudges, empty turns, repeated identical calls and chat-template leaks are all flat or lower.
- Run7 had 6 malformed `edit_file` calls against Run4's 3. That is still small, and 3 of the 6 are in one task, the lost rich_3676.

### Cited Findings
- **Misuse rate.** Run4: 16/892 work calls = 1.79% (errors of any kind 106 = 11.9%). Run7: 10/836 = 1.20% (errors 81 = 9.7%). Both are under the 2.1% gate in `progress/experiment_runs.md`. On the 20 tasks shared with Run5: Run4 1.42%, Run7 0.34%, Run5 1.20%. — `Experiment.calls` ([traces_0.17_run4](traces/traces_0.17_run4/), [traces_0.17_run7](traces/traces_0.17_run7/))
- **Misuse by type.**
  - Run4: read_failed 9, malformed_args 3, missing_args 1, edit_no_match 1, edit_failed 1, write_blocked 1.
  - Run7: malformed_args 6, read_failed 3, missing_args 1.
  - Run4 has no unknown-tool calls and no multi-call LLM steps; Run7 has none either. — `Experiment.error_table()` on the 30 tasks
- **Malformed `edit_file` (JSON broke on `: `, so `old_string` went missing).**
  - Run4, 3 calls: fastapi_11194 call 14, rich_3043 call 2, rich_3278 call 12.
  - Run7, 6 calls: rich_3043 call 2; rich_3067 calls 7–8; rich_3676 calls 15–17. At step 20 of rich_3676 the model says: "I keep forgetting to put `old_string` as a separate argument."
  - Both runs recovered with the Python fallback. — [trace_rich_3676.json (Run7)](traces/traces_0.17_run7/trace_rich_3676.json) steps 18–21
- **Glued arguments in `read_file`** (start/end line pasted into `filepath` with a backtick):
  - Run4: fastapi_14458 ×3; rich_4079 ×4 in a row (steps 24–28, "This is very strange. I'm using `read_file` correctly"), then one call with no `filepath`.
  - Run7: fastapi_14372 ×3.
  - Run4 also had one read of `「rich/style.py」` (rich_2943). — [trace_rich_4079.json (Run4)](traces/traces_0.17_run4/trace_rich_4079.json)
- **Turns without a tool call.** Run4: 25 of 950 main LLM calls. Run7: 27 of 900. Almost all are end-of-task summaries.
  - Mid-task stops in Run4: fastapi_14419 step 7, rich_3506 step 8 (a runaway call), rich_4077 step 17.
  - Mid-task stops in Run7: fastapi_14873 step 20 (tool call emitted as text), rich_4079 step 8 (`"php"`), rich_3521 step 9 (a runaway call).
  - Continuation nudges: Run4 2, Run7 1 (fastapi_14873 step 21). — `Experiment.steps` (`is_nudge`, `n_toolcalls`)
- **Empty assistant messages** on LLM calls (a tool call with no text): Run4 18, Run7 4. — `Experiment.steps.message`
- **Repeated identical tool calls** (same function and arguments seen earlier in the task): Run4 68 (10 back-to-back), Run7 46 (4 back-to-back). Worst tasks:
  - Run4: rich_3676 8, rich_4079 7 (3 back-to-back), fastapi_14372 7.
  - Run7: rich_4075 5, fastapi_5077 5, rich_3676 4. — raw traces, function+args key
- **Chat-template leaks in messages** (`<|channel>thought`, `<|tool_call>…<tool_call|>`, `<|"|>`):
  - Run4, 6 events in 6 tasks: `�<|channel>thought` prefixes in fastapi_11194, fastapi_14616, fastapi_15589 and rich_2725 (all step 5); a tool call written as text in rich_3506 step 9 and rich_4077 step 18.
  - Run7, 5 events in 4 tasks: `php\n<|channel>thought` in rich_3480 step 7; `�<|channel>thought` in rich_3480 step 27; `증thought` (a stray Hangul token in place of the channel marker) in fastapi_9753 step 16; `php` then `<|channel>thought … <channel|>` in rich_4079 steps 8–9; `call:read_file{…<|"|>…}<tool_call|>` as plain text in fastapi_14873 step 20, which cost one nudge.
  - The temperature-0.2 runs show the same pattern: Run5 has 2 leaks on these tasks, Run3 4, Run2 2.
  - Messages that are only `php` appear twice in Run7 and once in Run2 (requests_6757 step 6).
  - Sources: [trace_fastapi_14873.json (Run7)](traces/traces_0.17_run7/trace_fastapi_14873.json), [trace_fastapi_9753.json (Run7)](traces/traces_0.17_run7/trace_fastapi_9753.json), [trace_rich_4079.json (Run7)](traces/traces_0.17_run7/trace_rich_4079.json), [trace_rich_3506.json (Run4)](traces/traces_0.17_run4/trace_rich_3506.json)

### Inferences
- At top_k 64 / top_p 0.95, temperature 0.7 did not degrade the Gemma tool-call grammar. Template leaks and argument glue are base-model or parser defects that show up at 0.2 too.
- Run7 had more malformed-args events, 6 against 3. Small sample, but it is the only metric pointing the "wrong" way. It is driven by one stubborn task (rich_3676: three identical malformed calls before falling back).

### Gaps
- There is no temperature-0.2 replicate with an identical prompt, so the noise floor for these counts (single digits) is unknown. Every count difference in this section is within plausible run-to-run noise.

## Q2. Exploration: localisation, time to first edit, edits and re-edits

### Takeaway
Run7 explores a little longer before editing: median first source edit at call 17 vs 13 and 163 s vs 146 s, and it is later on 14 of the 22 tasks that both runs edited. It then edits less (36 vs 48 source edits, 9 vs 19 re-edits). Gold-file localisation is unchanged (29/30 read the gold file in both runs). Never-edited tasks stay at 5 in both, but **only 2 are shared** (fastapi_14419, rich_3063): which task stalls is what varies.

### Cited Findings
- **First source edit.** Run4: median call 13, 146 s. Run7: median call 17, 163 s. Paired over the 22 tasks both runs edited: Run7 later on 14 and earlier on 8. Median difference +2 calls, +15 s. — `Experiment.tasks` (`first_edit_call`, `first_edit_time_s`)
- **Never edited.**
  - Run4, 5 tasks: fastapi_14419, fastapi_14616, rich_4079, rich_3063, rich_3521.
  - Run7, 5 tasks: fastapi_14419, rich_3777, rich_3278, rich_3063, rich_3506.
  - Overlap: 2 tasks. — same frame
- **Edits.**
  - Source edits: Run4 48 (19 re-edits of an already-edited file, in 8 tasks); Run7 36 (9 re-edits, in 6 tasks).
  - Multi-file patches: Run4 4 tasks, Run7 2.
  - `git checkout/restore/stash` reverts: Run4 1, Run7 0.
  - Run4's re-edits are concentrated in rich_3676 (10 edits). There Run4 broke the file with a `SyntaxError` (a literal newline injected through a Python-fallback edit) and spent steps 28–41 repairing it. — [trace_rich_3676.json (Run4)](traces/traces_0.17_run4/trace_rich_3676.json)
- **Files read** (distinct, successful `read_file`): median 2 in both runs; mean 2.37 (Run4) vs 1.87 (Run7). Run7 used more `sed -n`/`grep` views.
- **Python runs before the first edit.** Run4 129 (27 tasks), Run7 158 (28 tasks). Run7's surplus sits in its no-edit tasks:

  | Task | Run7 python runs before first edit | Run4 |
  |---|---|---|
  | rich_3063 | 19 | 15 |
  | fastapi_14419 | 14 | 2 |
  | rich_3278 | 12 | 8 |
  | rich_3506 | 12 | 2 |
  | rich_4079 | 12 | 3 |

  Run4's surplus sits in its own no-edit tasks: fastapi_14616 17, rich_3521 14. — `Experiment.calls` (`command_kind == "python"`)
- **Gold coverage.** read_gold 29/30 in both runs (Run4 misses requests_6644; Run7 misses fastapi_14372). edited_gold 24 (Run4) vs 23 (Run7). Median first gold-surfacing call: 1 in both. — `Experiment.tasks`
- **When the runs diverge.** In 20/30 tasks the very first tool call differs. In 6 it is the second, in 4 the third. No task shares more than 2 leading calls. — raw traces

### Inferences
- The "stall" mechanism (repeated repro scripts or hand-tracing, no edit) is present at both temperatures with about the same frequency (5/30). Temperature 0.7 reshuffles *which* tasks it hits rather than changing how often it happens. This is the signature of diversity, not of extra chaos.
- Fewer re-edits in Run7 come mostly from Run4's rich_3676 syntax-repair loop and from fewer post-fix touch-ups. They are not evidence of more careful editing.

### Gaps
- Divergence at call 1 cannot be attributed to temperature alone, because the prompt's budget line differs (7 → 8 min, 35 → 40 calls).

## Q3. Thinking and output: token use, thinking cap, "Wait" loops, degenerate text, compactions, speed

### Takeaway
Total output is flat:
- 8,720 vs 8,802 mean tokens per task; 275 vs 293 per call.
- Generation speed is unchanged at about 33 s per 1k output tokens.

Temperature 0.7 raised the share of calls at the thinking cap from 5.4% to 7.3%, and that increase sits entirely in the failing tasks (7.0% → 11.6%; resolved tasks 4.5% → 4.9%). Capped thoughts are still all "Wait…" hand-tracing. There is no language drift. Degenerate text is limited to the same rare template leaks and runaway calls (Run4 had 3 runaways ≥ 2k tokens; Run7 had 1).

### Cited Findings
- **Output tokens.**
  - Totals: Run4 261,586 over 950 LLM calls; Run7 264,072 over 900.
  - Per task: median 9,869 vs 8,717.
  - Per call: median 130 vs 136; p90 726 vs 799. — `traces/*/trace_<task>.json` step `metrics`
- **Thinking cap (estimated thought ≥ 900).**
  - Run4: 51/950 = 5.4%, in 16 tasks.
  - Run7: 66/900 = 7.3%, in 20 tasks. Run5 (20 tasks): 73/713 = 10.2%.
  - By outcome: Run4 failures 7.0%, resolved 4.5%; Run7 failures 11.6%, resolved 4.9%.
  - Top Run7 tasks: rich_3506 10, fastapi_14419 8, rich_3278 6, fastapi_5624 5, rich_3772 5. Top Run4 tasks: rich_3521 9, rich_3063 7, fastapi_14419 6, rich_3278 5, rich_3772 5.
- **Shape of capped thoughts.** Every capped call contains "Wait" (51/51 in Run4, 66/66 in Run7). Ending mid-sentence: Run4 38/51 = 75%, which matches the earlier 74–78%; Run7 36/66 = 55%.
- **"Wait" frequency.**
  - Calls containing "Wait": Run4 42.6% (858 occurrences), Run7 45.6% (954).
  - Calls with ≥ 3 "Wait": 103 vs 143.
  - On failing tasks: 47% vs 54%. On resolved tasks: 40% vs 41%.
- **Runaway calls (≥ 2,000 completion tokens; thinking spilled into visible output with no tool call).**
  - Run4, 3 calls: fastapi_14419 step 7 (2,486 tokens, 71 s); rich_3506 step 8 (8,192 tokens, the max-output cap, about 234 s); rich_3772 step 18 (2,386 tokens).
  - Run7, 1 call: rich_3521 step 9 (8,169 tokens, about 230 s).
  - The two 8k runaways are where the decisive "pos overshoot" insight appeared, in the two `_split_cells` tasks (see Q4).
- **Language drift.** None found:
  - The 8 Run7 calls with CJK characters are Japanese test strings (`"こんにちは"`, `"あ"`) used to probe double-width splitting in rich_3506 and rich_3521. Run5 has 13 such calls on the same tasks.
  - Box-drawing characters in rich_2725 are console output.
  - The only real stray token is `증` at fastapi_9753 step 16 (Run7).
- **Repetition.** Calls with a sentence repeated ≥ 3 times: Run4 32, Run7 36. No looping generation was found beyond the runaways.
- **Compactions.** 36 (Run4) vs 35 (Run7), mean 1.2 per task in both. Max prompt 16,792 vs 15,696 tokens, well under the 32,768 − 8,192 ceiling. — `Experiment.tasks.n_compactions`
- **Compaction amnesia is visible in both runs.**
  - Run7 rich_3521 step 26: "I already applied it in a previous turn (which I don't see in the current history…)".
  - Run4 fastapi_14616 step 27: "Then why did the previous agent say it was the root cause?" — [trace_rich_3521.json (Run7)](traces/traces_0.17_run7/trace_rich_3521.json), [trace_fastapi_14616.json (Run4)](traces/traces_0.17_run4/trace_fastapi_14616.json)
- **Speed.** Generation gap (from the previous observation to the next tool call) divided by completion tokens: Run4 33.0 s/1k, Run7 32.9 s/1k, Run5 33.7 s/1k. A linear fit gives 28.6 vs 27.9 s/1k plus about 1.2–1.4 s per call. Seconds per LLM call: 9.4 (Run4) vs 9.9 (Run7).

### Inferences
- Temperature 0.7 adds hand-tracing on tasks the agent does not understand: more long "Wait…" thoughts on failures. It does not add it on tasks it solves. The extra capped calls are a symptom of being lost, not the cause; the same tasks top both runs' capped lists.
- The 8k runaways are a cross-temperature hazard: one in each run, each burning about 230 s. In both runs the runaway was where the correct `_split_cells` hypothesis surfaced. They are high-variance but not purely harmful.

### Gaps
- Thought tokens are estimated. The trace has no separate reasoning-token count (`trace_structs.Metrics`).
- The mid-sentence heuristic is crude. The drop from 75% to 55% may be noise.

## Q4. Flipped tasks and Run7 no-patch tasks: what changed, and is it temperature or the clock?

### Takeaway
Six of the seven flips come from a different hypothesis or a different reading strategy chosen early, which is temperature-style branching:
- 3 gained: fastapi_14616, rich_3521, rich_4079.
- 3 lost: rich_3772, rich_3506, rich_3278.

The seventh, rich_3676, is a sloppier edit made after an early, unrevisited type assumption.

The clock mattered for one gain: rich_4079's only edit landed at 454 s, which is past Run4's 420 s cap. The losses were not clock-bound in the sense of "almost there"; Run7 never found the fix in rich_3278 or rich_3506.

### Cited Findings

**Gained tasks.**
- **fastapi_14616** (Run4 no_patch/timeout → Run7 resolved at 216 s; Run5 also resolved).
  - Run4 probed `field_annotation_is_sequence(Json[list[str]])`, got `False`, and spiralled. Step 22: "Still `False`. I am confused." It made 17 python runs and no edit in 55 calls.
  - Run7 printed `field_info.metadata` at step 14: "Aha! In Pydantic v2, `Json` is added to `metadata`". It then patched `is_sequence_field` in `fastapi/_compat/v2.py` (not the gold `dependencies/utils.py`) at call 24 / 155 s, ran 3 repro variants and submitted.
  - Classification: different probe and hypothesis (temperature-style diversity). Not clock-bound. — [Run4](traces/traces_0.17_run4/trace_fastapi_14616.json), [Run7](traces/traces_0.17_run7/trace_fastapi_14616.json)
- **rich_4079** ("Inline table code", link-only; Run4 no_patch, Run5 wrong_file).
  - Run4 grepped for "table"/"inline" across `pretty.py`, `repr.py` and `table.py`, and lost 5 calls to glued `read_file` args. It reached `markdown.py` only at about step 37, then submitted an empty diff at step 64: "I've used all my tool calls… Wait, I didn't make any changes."
  - Run7 opened `rich/markdown.py` at step 16 ("`rich/markdown.py` handles markdown tables by converting them to `rich.table.Table`"), traced `TableDataElement.on_text` against `TextElement.on_text`, and edited the gold function at call 51 / **454 s**. It ended without submitting at 459 s and resolved.
  - Classification: different early search branch (diversity), but **only possible with the 8th minute**. — [Run4](traces/traces_0.17_run4/trace_rich_4079.json), [Run7](traces/traces_0.17_run7/trace_rich_4079.json)
- **rich_3521** ("Segment.split_cells fix", link-only; Run4 no_patch, Run5 resolved).
  - Run4 chased a zero-width-joiner hypothesis (`"A‍B"`) through 9 capped calls and never edited.
  - Run7 read `_split_cells` in 5 short reads, then produced one 8,169-token runaway (step 9, about 230 s) that hand-traced `"こんにちは"`. In it the model found that the initial `pos` estimate can overshoot.
  - Run7 edited at 324 s, then at step 13: "set `pos = 0` and `cell_pos = 0` if the initial `cell_pos > cut`". It verified with 4 repro checks and ran to 473 s without submitting.
  - Classification: different hypothesis (diversity). The edit came before 420 s, so the extra minute was not required. — [Run4](traces/traces_0.17_run4/trace_rich_3521.json), [Run7](traces/traces_0.17_run7/trace_rich_3521.json)

**Lost tasks.**
- **rich_3772** ("Fix traceback recursion", link-only; Run4 resolved; Run5 wrong_file).
  - Run4 built a cyclic `__cause__` repro that hit `timeout 15` (step 14: "Exit code 124 … a strong indication of an infinite loop!"). It added a seen-set to `Traceback.extract`, which is the gold mechanism.
  - Run7's first repro, through `install()`, did not hang (step 12: "Wait, it didn't recurse infinitely! It just printed \"Error in sys.excepthook\""). It pivoted to wrapping `excepthook` in `try/except` and falling back to `old_excepthook`, a wrong-mechanism fix in the right file, submitted at 425 s. The hidden test run hung: harness `exit_code` 124 (test_timeout).
  - Classification: different hypothesis from a different first repro (diversity, wrong branch). Not clock-bound. — [Run4](traces/traces_0.17_run4/trace_rich_3772.json), [Run7](traces/traces_0.17_run7/trace_rich_3772.json)
- **rich_3506** ("fix split cells", link-only; Run4 resolved; Run5 rfwf).
  - Run4 found the overshoot inside an 8,192-token runaway (step 8). That call leaked a tool call as text and took a nudge. Run4 then replaced the `pos` estimate with a start-from-zero scan at 320 s and resolved.
  - Run7 spent 10 capped calls testing edge cases and repeatedly concluding "Everything still seems correct". Twice it said "I think I found it!" (steps 25–26) about non-bugs: empty text, zero `cell_length`. It never edited and timed out at 443 s.
  - Classification: hypothesis lottery (the two runs swap with rich_3521, the sibling `_split_cells` task). Temperature-style variation; not clock-bound in any useful sense. — [Run4](traces/traces_0.17_run4/trace_rich_3506.json), [Run7](traces/traces_0.17_run7/trace_rich_3506.json)
- **rich_3278** (substantive issue; Run4 resolved; Run5 rfwf).
  - Both runs got confused about raw-string/VERBOSE regex escaping. Run4 converged and edited the character class at 300 s (call 16).
  - Run7 widened scope (step 25: "if we use `0-?`, we are still missing `), *, +, ,, -, ., /`"). It printed ASCII tables, ran `cat -A` on regex lines (steps 10–11, 29–33), and kept re-testing broken scratch regexes (step 28: "STILL `PLAIN`!"). It never edited and timed out at 476 s with 6 capped calls.
  - Classification: divergent, sloppier exploration (temperature-style drift). Run7 had more time than Run4 and still did not commit. — [Run4](traces/traces_0.17_run4/trace_rich_3278.json), [Run7](traces/traces_0.17_run7/trace_rich_3278.json)
- **rich_3676** ("Notes / Add support for Exception.__notes__"; Run4 resolved; Run7 partial_files).
  - Both runs first planned `notes: Optional[str]`. Run4 probed and corrected itself (step 13: "`__notes__` is a list of strings, not a single string!"). Its final patch stores the raw list, so the hidden test `notes == ["Hello", "World"]` passes, although Run4 also burned about 14 calls fixing a SyntaxError it had introduced.
  - Run7 never revisited the type. It wrapped notes in `safe_str(...)`, so the hidden test fails with `assert "['Hello', 'World']" == ['Hello', 'World']`. It put the style in `traceback_theme`, not `default_styles.py` (hence partial_files). It submitted at 171 s with more than 5 minutes left and never ran `tests/test_traceback.py`.
  - Classification: sloppier edit, early commitment, no type check. Not clock pressure. — [experiment_0.17_run7.parquet](experiment_logs/experiment_0.17_run7.parquet) `test_output_tail`; [Run7 trace](traces/traces_0.17_run7/trace_rich_3676.json)

**Run7 no_patch tasks (5).**
- **rich_3278** and **rich_3506**: see above.
- **fastapi_14419** (no_patch in Run4 too; Run5 resolved). 14 python probes of Security-scope caching, each 380–1,260 tokens, and 8 capped calls. Timed out at 459 s. This is the same repro loop Run4 had: 2 probes but 6 capped calls, including a 2,486-token runaway. Stable stall; temperature did not change the mechanism. — [Run7](traces/traces_0.17_run7/trace_fastapi_14419.json)
- **rich_3063** (no_patch in Run4 and Run5). 19 `/tmp/repro.py` rewrites hand-testing backslash escaping; timeout at 469 s. The same mechanism as Run4 (15 probes) and Run5 (12 capped calls). — [Run7](traces/traces_0.17_run7/trace_rich_3063.json)
- **rich_3777** (Run4 partial_files).
  - Run7 hit the **tool-call budget, not the clock**: 60 calls used by 378 s. Many were 10–20-line reads (steps 5–6, 26–27, 56–62) hunting for `Console.__init__`.
  - Its first attempted edit was call 61 and was rejected (`budget_exhausted`). Step 63: "Wait, I'm at 60 tool calls. I must submit now. Wait, I still haven't applied the fix!"
  - Run4 edited at call 36 / 146 s.
  - Classification: exploration drift. The prompt's "edit by Call 14" rule was ignored in both runs. — [Run7](traces/traces_0.17_run7/trace_rich_3777.json)

**Unchanged failures, for context.**
- **rich_4075**: identical failing diff in both runs (Jaccard 1.0). Run7 edited at call 60 / 404 s; Run4 at call 33.
- **rich_3480**: both runs missed the `append_text` sibling site again. Run7 also reordered span handling in `append`. It submitted at 324 s vs Run4's 153 s, with 8 repro runs after the edit vs 1. — [experiment_0.17_run7.parquet](experiment_logs/experiment_0.17_run7.parquet)

**Run7 tasks running past 420 s (Run4's cap).** 9 tasks:
- Resolved: rich_4079 (needed it), rich_3521 (edit at 324 s), fastapi_5077 (core fix at 173 s).
- Unresolved: fastapi_14419, rich_3278, rich_3063, rich_3506, rich_3772, rich_4075.
- Termination: Run4 had 5 session timeouts and 3 ended_no_submit; Run7 had 4 and 2. — `Experiment.tasks`

### Inferences
- Five of the seven flipped tasks are rich tasks with thin, link-only issues (rich_3506, rich_3521, rich_3772, rich_4079, rich_3676). There the first hypothesis decides the outcome. Temperature 0.7 samples a different first hypothesis, and wins and losses roughly cancel (+3/−4).
- This is "useful diversity" only if something downstream picks the better branch, such as multiple attempts or a verifier. In a single run it is a coin flip.
- The `_split_cells` pair (rich_3506 and rich_3521) shows the effect most clearly. Both runs solved exactly one of the two sibling tasks, each time through an 8k-token runaway trace.
- Run7's fastapi gain (fastapi_14616) came from a better empirical probe (`metadata`), not from luck in hand-tracing. Run7's rich_3278 and rich_3676 losses look like loss of focus: scope creep and an unchecked assumption. That is the "chaos" side of higher temperature, but it showed up in 2 tasks, not systematically.

### Gaps
- n = 7 flips. No claim about the net effect of temperature survives this sample (p = 1.0).
- Without a Run4 rerun at 8 min / temperature 0.2, rich_4079's gain cannot be split between temperature (it reached `markdown.py` 20 steps earlier) and the extra minute (the edit landed at 454 s).
- For rich_3772 and rich_3480, exit code 124 shows that the hidden tests hung. Which test hung was not identified.

## Q5. Always-solved tasks: same fix path? slower?

### Takeaway
Run7 kept all 11 always-solved tasks. 8/11 have the exact same changed lines as Run4. It was not slower on average:
- Mean solve time 214 s vs 245 s.
- Run4's mean is inflated by 2 tasks that ran to the clock without submitting.
- Run7's first edit came later: median 119 s vs 96 s.

One task, fastapi_5077, nearly used the full 8 minutes because of scope creep after a working fix.

### Cited Findings
- **Identical diffs** (Jaccard 1.0): rich_2725, fastapi_14301, requests_6644, rich_3043, fastapi_9555, rich_3067, rich_2943, rich_4077. rich_4077's hunk header moved from @55 to @53; same lines.
- **Different diffs:**
  - fastapi_5077: Run7 changed 15 lines incl. `fastapi/openapi/utils.py` vs Run4's 5.
  - fastapi_14458: same 3 hunks, different content (Jaccard 0.33).
  - fastapi_14372: Run7 patched only `params.py` (`__hash__` on `Depends`/`Security`); Run4 patched `dependencies/utils.py` + `params.py` (Jaccard 0.0).
- Among sometimes-solved tasks resolved in both runs, 3/7 diffs are identical (fastapi_11194, fastapi_14492, fastapi_14873). — `prediction` and `gold_fix` in both parquets
- **Timing (always-solved).**
  - Mean solve time: Run4 245 s, Run7 214 s.
  - Mean agent time: 240 s vs 211 s.
  - Run4's rich_2725 (417 s) and rich_3067 (412 s) kept going after a working fix and ended without submitting. Run7 submitted both at 165 s and 113 s.
  - Run7 was slower on: fastapi_5077 (468 s vs 248 s), rich_4077 (314 s vs 163 s), requests_6644 (275 s vs 215 s), rich_2943 (140 s vs 106 s).
- **fastapi_5077 (Run7).** Core fix edits at 173–178 s (the same function as Run4). Then it hunted `evaluate_forwardref` / `eval_type_lenient` across `_compat` (steps 40–52, about 12 grep calls, many returning no match), patched `openapi/utils.py` too, and submitted at 464 s with 58 calls. That is 16 s from the timeout. — [trace_fastapi_5077.json (Run7)](traces/traces_0.17_run7/trace_fastapi_5077.json)
- **Run totals on the 30 tasks.** Solve time 2.63 h (Run4) vs 2.69 h (Run7); mean 315 s vs 323 s. The sometimes-solved mean rose from 356 s to 386 s; the always-solved mean fell from 245 s to 214 s. — `Experiment.tasks.solve_time`

### Inferences
- On tasks with a clear fix, temperature 0.7 converges to the same patch, so there is little diversity where it would not matter anyway.
- Run7's slight total time increase (+0.06 h) comes from failing sometimes-solved tasks running to the 8-minute wall. That follows from the time cap more than from the temperature.
- The fastapi_5077 near-timeout is the single always-solved risk event: over-extension after a working fix.

### Gaps
- One run per arm. Whether the 3 diverging always-solved diffs reflect temperature or ordinary run-to-run variance at 0.2 is not identifiable.

## Q6. Verification behaviour: tests and repros after editing, submit timing

### Takeaway
Run7 verified less than Run4 after the first edit (73 vs 105 verify calls), with the same share of edited tasks verified (23/25 vs 24/25). Both almost never ran pytest: 1 invocation in Run7 vs 3 in Run4. As before, **no edited failure in either run ran pytest** (0/4 in Run7, 0/3 in Run4). Run7 submitted more often (24 vs 22) and slightly earlier (median 254 s vs 265 s).

### Cited Findings
- **Real `pytest` invocations.**
  - Run4: fastapi_11194 calls 20–21; rich_2725 call 15 (`tests/test_table.py`).
  - Run7: rich_3067 call 14 (`tests/test_highlighter.py`).
  - The analyzer's naive `pytest` substring also matches repro files that import TestClient-style code (fastapi_9425 in Run4; fastapi_14616 in Run7). Those are not test runs. — `Experiment.calls.command`
- **Verify-phase calls after the first source edit.** Run4 105, Run7 73. Edited tasks with at least one verify after the first edit: 24/25 vs 23/25. Run7 misses rich_4075 (edit was call 60, no budget left) and fastapi_14492 (also unverified in Run4). Large per-task drops: fastapi_9753 9 → 1, rich_3676 13 → 3, fastapi_14372 9 → 2, rich_3067 11 → 3. — `Experiment.calls.phase`
- **Edited failures and pytest.** Run7: rich_3676, rich_3772, rich_3480, rich_4075 (0 ran pytest). Run4: rich_3777, rich_3480, rich_4075 (0 ran pytest).
  - rich_3676's failing hidden test `test_notes` is new in `test_patch` (verified: `+def test_notes`). Running the existing `tests/test_traceback.py` would not have caught it.
  - rich_3772's hang would have needed a cyclic-exception repro, which Run4 wrote and Run7 did not.
- **Submit timing.** `submit_patch` succeeded in 22 Run4 tasks and 24 Run7 tasks. Median time at submit: 265 s vs 254 s. Run7 submitted rich_3676 at 171 s and rich_3480 at 324 s, both wrong. Run7's no-submit endings: rich_4079 and rich_3521, both resolved by working-tree scoring.

### Inferences
- Temperature did not change the agent's verification policy. It still treats a passing self-written repro as done.
- The two Run7 losses that made an edit (rich_3676, rich_3772) submitted with time left. A check against the issue's stated behaviour (the type of `__notes__`; a cyclic cause chain) was the missing step, not more time.

### Gaps
- Whether running the existing module tests would have caught any Run7 failure was not checked against `PASS_TO_PASS`. Only `test_output_tail` was read.
