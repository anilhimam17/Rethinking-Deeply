# Thinking budget vs. wrong-fix / partial-files failures in `0.17_run5`

Scope: local trace data only. "Sources" are repo files, cited by path and task ID. Paths are relative to
the repo root. The scratch scripts that produced the numbers lived in the session scratchpad and are not in
the repo. Every number below can be rebuilt from `experiment_logs/experiment_<run>.parquet`,
`traces/traces_<run>/trace_<task>.json` and `Experiment("<run>")` from `src/rethinking_deeply/trace_analysis.py`.

How things were measured:
- **Thought tokens.** The trace metrics hold only `prompt/completion/cached/total_tokens` (`src/rethinking_deeply/trace_structs.py`, `Metrics`). There is no separate reasoning count. Agent steps have `event_type: "thinking"` and carry the thought text in `message`. A least-squares fit on every main-agent call gives completion ≈ 0.29 tokens per message character + 0.25–0.28 tokens per tool-argument character + about 25 (residual SD 43–63 tokens; Run4 123). Thought tokens are estimated as `completion − 0.26 × arg_chars − 25`. In this note, "capped" means an estimated thought of at least 900 tokens.
- **Gold files** come from `gold_fix`, through the analyzer's `_gold_files`. Failure modes come from `Experiment.tasks.failure_mode`.
- **"Thin issue"** is my own heuristic. It counts the characters left in `problem_statement` after removing URLs, HTML comments, checklists and markdown headers. Under 120 characters counts as thin.

**Correction to the premise.** In Run5 all five always-solved tasks were resolved: fastapi_14301, fastapi_5077, rich_2725, rich_3043 and requests_6644 ([experiment_0.17_run5.parquet](experiment_logs/experiment_0.17_run5.parquet)). Run4 resolved three tasks that Run5 lost: rich_3506, rich_3772 and rich_3278, all from the sometimes-solved stratum. Run5 gained three Run4 no_patch tasks: fastapi_14419, fastapi_14616 and rich_3521. Net: 14/30 in both runs, +3/−3.

## (a) Why did Run5's unresolved tasks fail when the agent read or edited the gold file?

### Takeaway
11 of Run5's 16 failures read the gold file. 9 of those 11 are `rich`. They fail for four reasons:
- misunderstanding a link-only issue (wrong file or wrong logic);
- over-broad fixes that break existing tests the agent never ran;
- one missed sibling site;
- one hidden-test dependency on a new helper name.

Only one of the 11 is a true partial_files failure (rich_3938), and it is not a "missed second file" the agent could have found by thinking longer. In 3 of the 10 edited tasks the edit came from a call that hit the thinking cap. In each of those 3, the faulty choice of location or approach had been made in earlier calls. Most of Run5's "gold read → wrong fix" cases are Run4 no_patch tasks that the stall rule now forces to produce a patch: Run4 had 11 no_patch failures on this set, Run5 has 2.

### Cited Findings

**Per-task classification.** Run5 failures where the gold file was read (`read_gold` or `edited_gold`). "Capped" = estimated thought ≥ 900 tokens.

| Task | Run5 mode / end | Classification | Evidence (diff vs gold, test tail, trace) | Capped calls / LLM calls; edit call | Other runs |
|---|---|---|---|---|---|
| rich_3506 | right_file_wrong_fix; session timeout (602 s) | Wrong bug (misdiagnosis), then out of time | Gold changes the `pos` formula in `Segment._split_cells`. Run5 added a `cut <= 0` guard to the public `split_cells` instead (a zero-width edge case it found itself). Hidden `test_split_cells_mixed` fails with `assert 9 == 7`. The issue is "fix split cells" plus a link (64 chars). At step 11 the thought decides "the `pos` calculation being slightly off doesn't seem to cause a bug" and is cut off mid-sentence ("Wait, let me"). The edit landed at 602 s. | 12/28 (43%); the edit call was capped (~1,017) | Run4 **resolved** at 369 s with 2 capped calls (same 1024 budget); Run2/3 no_patch |
| rich_3772 | wrong_file (`rich/pretty.py`); test_timeout | Misread issue | Gold adds a visited-exceptions set in `rich/traceback.py`. Run5 read traceback.py but wrapped a `repr_callable` in `pretty.py`. The issue is "Fix traceback recursion" plus two links (35 chars). | 2/61; edit not capped | Run4 **resolved** (seen-set in traceback.py); Run2/3 rfwf |
| rich_4075 | right_file_wrong_fix; submitted | Over-broad, broke other tests, out of tool calls | Removed the `NewLine()` default in both `print` and `log` and rewrote `_collect_renderables`. 6 tests fail: the target `test_print_empty_with_end` and 5 that are not new in test_patch (`test_print_empty`, `test_justify_renderable_none`, `test_screen_update`, `test_screen_update_class`, `test_reset_height`). The edit was tool call 60/60 (`budget_warning: 0 remaining`), so no verification was possible. | 5/62; the edit call was capped (~1,077; the thought ends mid hand-trace) | Run4 rfwf; Run3 **resolved**; Run2 no_patch |
| rich_3063 | no_patch; session timeout | Hand-tracing loop, never edited | Gold is a 3-line trailing-backslash fix in `markup.escape`. 12 capped calls (steps 13–40) all simulate backslash escaping by hand ("Wait, `render(r'hello \\[bold]')` is…"). No edit despite the stall rule. | 12/38 (32%) | Run2 **resolved**; Run3/4 no_patch |
| rich_4079 | wrong_file (`rich/pretty.py`) | Misread issue | Gold changes `on_text` in `rich/markdown.py`. The issue is "Inline table code" plus a link (23 chars). The agent read markdown.py and then patched pretty.py. | 1/61; edit not capped (~293) | Run3 **resolved**; Run2/4 no_patch |
| rich_3278 | right_file_wrong_fix | Over-broad, broke an existing test | Its regex change is close to Run4's resolving one-line patch. It also added an `_ansi_tokenize` branch that drops the OSC-8 link span, so `test_decode` (not new in test_patch) fails. The issue is substantive (595 chars). | 5/22; edits not capped (~568, ~504) | Run4 and Run2 **resolved**; Run3 rfwf |
| rich_3480 | right_file_wrong_fix; test_timeout | Under-broad: missed the sibling site in the same file | Gold applies `text._spans.copy()` in both `append` and `append_text`. Run5 fixed only `append` (`list(text._spans)`), and the hidden test loops forever. It submitted at **138 s of 600**. | 1/17; edit not capped (~348) | Run2/3 **resolved**; Run4 rfwf |
| rich_3782 | right_file_wrong_fix | Wrong logic (misread issue) | Gold adds a `PaddingProperty` descriptor that unpacks padding. Run5 changed the width arithmetic in `__rich_measure__`. The issue is "Syntax padding" plus a link (20 chars). | 2/39; edit not capped (~656) | Never resolved (Run2 nop, Run3 rfwf, Run4 nop) |
| rich_3938 | partial_files; session timeout | Wrong function; the hidden tests need a new API | Gold changes `Console.print` and adds `Segment.split_lines_terminator`, which the hidden tests call directly (`AttributeError`). Run5 rewrote `Console._render_buffer`, which also broke 3 tests that are not new (`test_markup_switch`, `test_emoji_switch`, `test_append_tokens`). The issue is 41 chars. | 6/48; both edit calls capped (~924, ~964), but the plan to rewrite `_render_buffer` was already set in the thought ("So my proposed `_render_buffer` should work") | Never resolved in 8 runs (no_patch in the other 7) |
| requests_7427 | right_file_wrong_fix | Probably a local environment problem | The logic is close to gold. Run2, Run3, Run4 and Run5 all fail the **same 7 tests** with four different patches. 6 of them have nothing to do with `no_proxy` (`test_empty_default_credentials_ignored`, 4× `test__parse_content_type_header`, `test_get_encoding_from_headers`). | 4/20; edit not capped | rfwf in every run |
| fastapi_15763 | right_file_wrong_fix | Over-broad, broke other tests | Edited 4 sites in `routing.py` and deleted the prefixless validation loop. 3 tests that are not new fail, plus 2 new ones. First edit at 47 s (call 3). | 1/60; edits not capped | Never resolved in 8 runs |

Sources: [experiment_0.17_run5.parquet](experiment_logs/experiment_0.17_run5.parquet) (`gold_fix`, `prediction`, `test_output_tail`, `test_patch`); [traces_0.17_run5](traces/traces_0.17_run5/) (trace_rich_3506.json steps 5–30, trace_rich_3063.json steps 13–40, trace_rich_4075.json step 62, trace_rich_3938.json steps 42/46); [experiment_0.17_run4.parquet](experiment_logs/experiment_0.17_run4.parquet).

**Tally over the 11 tasks:**
- Misread or thin issue (wrong file or wrong logic): 4 (rich_3772, rich_4079, rich_3782, rich_3506).
- Over-broad fix that broke existing tests: 3 (rich_4075, rich_3278, fastapi_15763). rich_3938 also broke existing tests.
- Under-broad, missed sibling site: 1 (rich_3480).
- New helper API required by the hidden tests: 1 (rich_3938).
- Hand-tracing loop with no edit: 1 (rich_3063).
- Likely environment problem: 1 (requests_7427).
- Time ran out mid-fix: 3 timeouts (rich_3506, rich_3063, rich_3938). rich_4075 ran out of tool calls instead.

**Verification.** None of the 10 Run5 failures that made an edit ran `pytest` at any point. Across the 30 tasks, only 5 ran pytest, and 4 of those 5 resolved. In Run4, 12/87 solvable tasks ran pytest. The prompt says "never search `tests/` to solve the task problem" (line 32) and suggests verifying with "a short inline reproduction script or a narrow test" (line 34). Sources: [prompts/system.md](submission_logs/submission_0.17_run5/prompts/system.md); `Experiment.calls` (`command` contains `pytest`).

**Issue richness (rich).** Across Run2–Run4, rich tasks with a thin issue resolve 4/28, 6/28 and 5/28 (14–21%). Tasks with a substantive issue resolve 13/20, 11/20 and 11/20 (55–65%).
- In Run5, 12 of the 15 rich tasks are thin, and only 1 of them resolved (rich_3521).
- The two always-solved rich tasks have substantive issues (rich_2725: 1,180 chars; rich_3043: 282).
- Source: `problem_statement` in [experiment_0.17_run4.parquet](experiment_logs/experiment_0.17_run4.parquet), with the heuristic above.

**Failure-mode shift Run4 → Run5 on the 30 tasks.** Run4: 11 no_patch, 3 rfwf, 2 wf. Run5: 2 no_patch, 7 rfwf, 6 wf, 1 partial. ([tasks frame](experiment_logs/experiment_0.17_run5.parquet))

### Inferences
- The "gold read → wrong fix" pattern is mostly the stall rule at work. Tasks that used to end with no patch now end with a best-guess patch. Their failure label moved from no_patch to rfwf/wf, but the underlying problem (not knowing the fix) did not change.
- Most of these failures come from missing information or missing checks, not from short reasoning:
  - Link-only issues leave the expected behaviour unstated.
  - The prompt forbids reading `tests/`, which is where the expected behaviour of the touched function is written down.
  - Nobody runs the module's existing tests, so over-broad patches ship.
- The three tasks Run4 resolved and Run5 lost (rich_3506, rich_3772, rich_3278) all ran at the same 1024 budget in both runs. Those losses come from run-to-run variance and the stall rule, not from the thinking budget.

### Gaps
- Whether a failing test is "pre-existing" is inferred from its name not appearing as a new `+def test_` in `test_patch`. Modified tests and the official PASS_TO_PASS list were not checked.
- requests_7427's environment cause is not confirmed. It is inferred from identical unrelated failures across four runs with different patches (for example, a proxy variable set in the sandbox could explain the `prelocalhost` case). The analyzer does not flag it as `env_broken` because it has fewer than 100 errors.
- The thin-issue threshold (120 chars) is arbitrary and not validated on fastapi.

## (b-1) How much thinking is used, and is it truncated at the moments that matter?

### Takeaway
The 1024 cap binds on about 5–8% of calls. Those thoughts are cut off mid-sentence about 75% of the time. They are almost all long "Wait, …" loops that trace code by hand. Rich tasks and failing tasks hit the cap more often. At the edits that mattered, the cap was hit in only 3 of 10 edited Run5 failures, and in those 3 the wrong approach had been chosen before the capped call.

### Cited Findings

**Completion tokens per main-agent LLM call.** "960–1100" is the band where the 1024 cap piles calls up.

| Run | Budget | Calls | Median | p99 | Max | % ≥1024 completion | % thought in 960–1100 band | % thought >1100 |
|---|---|---|---|---|---|---|---|---|
| 0.15_run1 | 4096 | 2,349 | 124 | 2,520 | 5,046 | 5.2 | 0.8 | 4.0 |
| 0.17_run1 | 2048 | 2,411 | 128 | 2,218 | 2,937 | 5.9 | 0.8 | 4.5 |
| vanilla_run1 | 2048 | 1,507 | 152 | 2,171 | 3,135 | 4.6 | 0.4 | 3.3 |
| vanilla_run2 | 2048 | 1,469 | 157 | 2,086 | 3,768 | 4.2 | 0.4 | 2.5 |
| 0.17_run2 | 1024 | 4,074 | 132 | 1,301 | 2,728 | 6.2 | 5.4 | 0.1 |
| 0.17_run3 | 1024 | 4,204 | 135 | 1,262 | 3,266 | 6.3 | 5.8 | 0.1 |
| 0.17_run4 | 1024 | 4,301 | 119 | 1,350 | 8,192 | 6.0 | 4.9 | 0.1 |
| 0.17_run5 | 1024 | 1,176 | 152 | 1,427 | 2,133 | 8.7 | 7.6 | 0.3 |

Source: `metrics` and `message` in [traces/](traces/), main agent `swe_baseline_agent` only.

**Truncation signature.** A thought counts as "clean" if it ends with `. ! ? : )` or a code fence.
- Thoughts in the 950–1100 band end clean only 26% of the time in Run4 (n=216) and 22% in Run5 (n=89).
- The same band ends clean 90% of the time in 0.17_run1 (n=20) and 100% in 0.15_run1 (n=19).
- Thoughts of 300–900 tokens end clean 99–100% of the time in every run.
- Conclusion: at 1024, the cap cuts thoughts mid-sentence. At 2048 and 4096 it rarely does. ([traces/](traces/))

**What the long thoughts contain.** Thoughts of 900 tokens or more average 4.1 (Run4), 4.6 (Run5) and 6.0 (0.17_run1, budget 2048) occurrences of "Wait". Other thoughts average 0.6–0.7. 77–90% of the long thoughts have 3 or more. Examples: trace_rich_3506.json steps 8–23 trace `pos = int((cut / cell_length) * (len(text) - 1))` by hand. trace_rich_3063.json steps 20–40 trace backslash escapes by hand. ([traces_0.17_run5](traces/traces_0.17_run5/))

**By repo.** Share of calls with thought ≥ 900:

| Run | rich | fastapi | requests |
|---|---|---|---|
| 0.17_run4 | 6.2% | 5.2% | 3.5% |
| 0.17_run3 | 8.2% | 5.7% | 3.5% |
| 0.17_run5 | 9.7% | 6.9% | 10.9% (46 calls only) |
| 0.17_run1 | 9.9% | 5.1% | 2.9% |

**By outcome.** Calls with thought ≥ 900, per task:

| Run | Unresolved | Resolved |
|---|---|---|
| 0.17_run4 | 2.13 | 0.97 |
| 0.17_run5 | 4.00 | 2.57 |
| 0.17_run1 | 2.13 | 1.05 |
| 0.15_run1 | 1.91 | 0.80 |

Failing tasks think long more often whatever the budget, including at 4096.

**Run5 per-task concentration.** The share of calls at the cap is highest on rich_3506 (12/28), rich_3063 (12/38), rich_3521 (6/21, resolved) and rich_3278 (5/22). The two always-solved rich tasks hit the cap 0 times (rich_2725 0/15, rich_3043 0/24).

**At the edits that mattered.** Among Run5 failures with an edit, the call that wrote the edit was capped in:
- rich_3506 (~1,017). The guard it applied was decided at capped step 19.
- rich_4075 (~1,077). It was tool call 60/60.
- rich_3938 (~924 and ~964). The plan to rewrite `_render_buffer` was already set.
- Outside the gold-read set: rich_3935 (~1,014), fastapi_13920 (~936) and fastapi_15661 (~1,127 and ~1,142).

It was not capped in rich_3772, rich_4079, rich_3278, rich_3480, rich_3782, requests_7427 or fastapi_15763.

### Inferences
- Truncation is real, but it hits self-verification loops that trace code by hand, not the step where the agent picks the file and the approach. The one place where truncation may have cut short a useful doubt is rich_3506 step 11 ("…doesn't seem to cause a bug… Wait, let me"). The agent then had 7 more capped calls and still did not revisit it. Run4 solved the same task at 1024 with 2 capped calls.
- The 2048 run makes the long thoughts longer and more loop-like (6.0 "Wait"s per long thought), not different in kind. That fits extra budget going into more hand simulation, when running a 3-line Python check would answer the question.

### Gaps
- Thought tokens are estimated, not measured. The fit residual is about ±50 tokens, so the "≥900" threshold is approximate.
- The traces don't show what the server does when the budget is hit: whether it forces the thought to end, or whether the harness's MAX_TOKENS nudge fires. Only the mid-sentence endings are observed.

## (b-2) Cross-run evidence: does a bigger budget resolve more rich or partial-files tasks, and what does it cost?

### Takeaway
On the 42 solvable tasks shared by every run, the 4096, 2048 and 1024 configurations resolve 18–22 tasks. **The same 4 of the 13 rich tasks** are resolved in all seven configurations, and partial_files counts do not fall with more budget. Going from 1024 to 2048 would add about 25 s per task on average, and about 55 s per task on a Run5-like rich-heavy set (up to about 200 s on the worst tasks). At an 8-minute cap that time comes straight out of tool calls.

### Cited Findings

**42 shared solvable tasks** (75-task set minus env-broken), source [tasks frames](experiment_logs/):

| Run | Budget | Other differences | Resolved | Rich resolved | partial_files (all / rich) | rfwf | wf | no_patch | Read gold but unresolved |
|---|---|---|---|---|---|---|---|---|---|
| 0.15_run1 | 4096 | 0.15 prompt, 7 min, 50/75 caps | 20 | 4/13 | 5 / 1 | 5 | 2 | 10 | 18 |
| 0.17_run1 | 2048 | Run1 prompt, **8 min locally**, 50/75 | 22 | 4/13 | 7 / 3 | 3 | 4 | 6 | 17 |
| vanilla_run1 | 2048 | sub-agents | 22 | 4/13 | 6 / 3 | 5 | 2 | 7 | 18 |
| vanilla_run2 | 2048 | sub-agents, max output 12,288 | 18 | 4/13 | 6 / 3 | 4 | 1 | 13 | 21 |
| 0.17_run2 | 1024 | max output 16,384 | 21 | 4/13 | 7 / 2 | 4 | 5 | 4 | 17 |
| 0.17_run3 | 1024 | Run3 prompt | 22 | 4/13 | 5 / 3 | 5 | 4 | 5 | 17 |
| 0.17_run4 | 1024 | Run C prompt, 7 min | 22 | 4/13 | 8 / 4 | 2 | 4 | 5 | 17 |

**Paired flips:**

| Comparison | Gained | Lost | p (two-sided sign test) |
|---|---|---|---|
| 0.17_run1 (2048) → 0.17_run4 (1024) | 0 | 0 | identical resolved sets |
| 0.17_run1 → 0.17_run3 | 1 | 1 | 1.0 |
| 0.17_run1 → 0.17_run2 | 0 | 1 | 1.0 |
| 0.15_run1 (4096) → 0.17_run1 (2048) | 3 | 1 | 0.63 |
| 0.15_run1 (4096) → 0.17_run4 (1024) | 3 | 1 | 0.63 |

This matches the earlier write-up: "Identical resolved sets: 22 and 22, 0 gained, 0 lost" ([trace_0.17_run4.md §7](experiment_debrief/trace_0.17_run4.md)).

**Rich tasks are fixed in outcome across budgets.**
- Resolved in all 7 configurations: rich_3718, rich_3882, rich_3894, rich_3905. Their issues have 189–831 substantive chars.
- rich_3953 is rfwf in all 7. rich_3930 is partial_files in all 7: its gold touches 26 files, mostly new `rich/_unicode_data/unicode*.py` tables. The 4096 run is no exception.
- 7 of the 9 failing shared rich tasks have thin issues (15–97 chars). The other two (rich_3180 at 742 chars, rich_3930 at 1,123) are multi-file features.

**Partial_files on rich in the 129-task runs (all 1024).** The missing file is usually a second module the hidden tests import, or a new helper:
- rich_3535: cells.py + segment.py.
- rich_3675 and rich_3777: console.py + diagnose.py.
- rich_3942: default_styles.py + markdown.py.
- rich_3486: default_styles.py + syntax.py + traceback.py. This one is also partial at 2048 in 0.17_run1, vanilla_run1 and vanilla_run2.

Rich solvable totals: Run2 17/48 (5 partial), Run3 17/48 (6), Run4 16/48 (8). ([tasks frames](experiment_logs/))

**Cost of thinking on L4.**
- Latency fits ≈ 4 s + **29 s per 1,000 completion tokens** in every run (slope 28.7–29.4), which is about 34 tok/s decode. Prompt size has a negligible effect.
- Calls with at least 1,000 completion tokens: median 33 s at 1024 (Run4, Run5) vs 46 s at 2048 (0.17_run1) and 43.5 s at 4096.
- Source: [traces/](traces/); latency = first tool-call timestamp minus the previous step's last event.

**What 1024 → 2048 would add.** Using the 2048/4096 thought distributions and holding the number of calls fixed:
- In 0.15_run1, 4.3% of calls want more than 1024 thought tokens and 1.19% want more than 2048. In 0.17_run1 the figures are 5.1% and 0.71%.
- Given that a call wants more than 1024, it would use about 570 more tokens (567 / 579).
- Per task that is +771 tokens on average (0.15_run1) or +956 (0.17_run1), which is **+22–28 s** at 29 s per 1k. At the p90 it is +2,008 to +2,484 tokens, **+58–72 s**.
- On Run5's mix (3.33 capped calls per task): about 1,900 tokens, **about 55 s per task**.
- rich_3506 and rich_3063 (12 capped calls each): about 6,800 tokens, **about 200 s**.
- An earlier write-up measured time in slow turns (>40 s) per unresolved task: 147 s in 0.17_run1 (2048, 8 min) vs 33 s in Run3 (1024) ([trace_0.17_run3.md §5](experiment_debrief/trace_0.17_run3.md)).
- Time spent in calls with thought ≥ 900, per task: Run5 120 s of 413 s total LLM time; Run4 65 s of 290 s; 0.17_run1 94 s of 313 s.

**8-minute cap applied to Run5.** 8 Run5 tasks ran past 480 s: fastapi_15589, fastapi_5624, rich_3506, rich_3063, rich_3938, rich_3105, rich_3935 and fastapi_15661. Two of them resolved:
- fastapi_15589 made its first edit at 521 s, so it would be lost at 8 minutes.
- fastapi_5624 made its only edit at 131 s.

### Inferences
- There is no local evidence that 2048 (or 4096) converts rich failures or partial_files failures. Rich outcomes are the same across 4096 / 2048 / 1024 on the shared tasks, and partial_files counts are flat to noisy (5–8 of 42).
- The comparison is heavily confounded:
  - 0.15_run1 and 0.17_run1 also differ in prompt and caps.
  - 0.17_run1's local traces ran 8 minutes.
  - vanilla uses sub-agents.
  - No run changes only the thinking budget.
  - The shared rich sample is 13 tasks.
- Even so, a 0/0 flip between 0.17_run1 and Run4 leaves little room for a large effect.
- At 8 minutes with 2048, the extra ~55 s on rich-heavy tasks is about 11% of the session. Time was already binding: 8 of 30 Run5 tasks ran past 480 s. Expect fewer tool calls and more timeouts on exactly the thinking-heavy rich tasks, a smaller effect on fastapi, and a 12-hour risk on the LB. Run4 took 11.29 h for 129 tasks at 7 minutes (experiment_runs.md). Adding ~25 s × 129 is at most about 0.9 h; the real increase is smaller because tasks that hit the clock cannot use more time.

### Gaps
- No local run varies only `thinking_budget`. A clean test would be Run5's bundle at 8 minutes with budget 1024 vs 2048 on the same 30 tasks.
- The 2048 runs contain few rich tasks from the 129-task set (13 shared). There are no 2048 traces at all for rich_3506, rich_3063, rich_3278, rich_3480, rich_3782, rich_4075 or rich_4079.
- The added-time estimate assumes the number of calls stays the same. Longer thoughts might reduce calls (fewer "Wait" re-checks) or increase compaction.

## (b-3) Context pressure: does more thinking risk the 32,768 limit or extra compaction?

### Takeaway
Earlier thoughts stay in the history the model sees. Each thought character adds about 0.3 prompt tokens to later calls, the same rate as observation text, so 2048-token thoughts would fill the 14,336-token compaction threshold sooner. The hard 32,768 limit is not at risk with `max_output_tokens: 8192`.

### Cited Findings

**Thoughts are carried in the history.** Prompt growth between consecutive calls (no compaction in between) fits ≈ 0.29–0.32 tokens per character of the previous thought + 0.26–0.30 per tool-argument character + 0.28–0.30 per observation character. This holds in 0.15_run1, 0.17_run1, Run4 and Run5. ([traces/](traces/))

**Maximum prompt tokens per task**, and the count of `ContextWindowExceeded` terminations:

| Run | Budget / max output | Max prompt | p90 | Context-window errors |
|---|---|---|---|---|
| 0.15_run1 | 4096 / 8192 | 17,815 | 16,624 | 0 |
| 0.17_run1 | 2048 / 8192 | 17,597 | 16,374 | 0 |
| vanilla_run1 | 2048 / 8192 | 23,971 | 21,188 | 0 |
| 0.17_run2 | 1024 / 16,384 | 16,379 | 15,504 | 3 |
| 0.17_run3 | 1024 / 8192 | 21,089 | 15,735 | 1 |
| 0.17_run4 | 1024 / 8192 | 19,585 | 15,625 | 0 |
| 0.17_run5 | 1024 / 8192 | 21,248 (rich_3105) | 15,641 | 0 |

No task had max prompt + 8,192 above 32,768. (`Experiment.tasks`)

**Compactions per task** (prompt falling below 80% of the previous call): 1.44 (4096), 1.47 (2048, 8 min), 1.22–1.38 (1024 Run2–4, 7 min) and 2.10 (Run5, 10 min). In Run5 the failing rich tasks compacted 2–4 times (rich_3506: 2; rich_4075, rich_3938, rich_3772: 3; rich_4079: 4).

### Inferences
- With history carried over, a run of capped 2048-token thoughts adds about 1,000 more prompt tokens per such call than at 1024. That reaches the 14,336 threshold several calls earlier, and compaction drops earlier file reads. That is the opposite of "more context for partial files". The observed compaction difference between budgets is small (1.38 vs 1.44–1.47), but those runs also differ in session length.
- The 32,768 limit only came into play when `max_output_tokens` was 16,384 (Run2). Keep 8,192.

### Gaps
- Compaction settings on the leaderboard evaluator are unknown (AGENTS.md). Whether the server strips earlier thoughts before the chat template is applied is not settled; the regression only shows that they count toward `prompt_tokens`.

## (c) Bottom line: is thinking the binding constraint, and what would address these failures?

### Takeaway
No. The budget does bind on about 6–9% of calls, but those calls are self-check loops that trace code by hand. Across 4096 / 2048 / 1024 the same rich tasks are resolved and the same ones fail. The Run5 failures with the gold file read trace back to:
- link-only issues the agent misreads;
- no regression run, so over-broad patches ship;
- a missed sibling site;
- hidden tests that need new helper APIs;
- the stall rule turning unsolved no_patch tasks into wrong patches.

Thinking 2048 would cost about 25–55 s per task on L4 at an 8-minute cap, with no measured gain.

### Cited Findings
- On the shared tasks: same rich set at every budget, and 0 gained / 0 lost between 2048 and 1024 (section b-2).
- Rich resolve rate: thin issues 14–21% vs substantive 55–65% (Run2–4). In Run5, 12 of the 15 rich tasks are thin (section a).
- 0 of the 10 edited Run5 failures ran pytest. 3–4 of them broke tests that are not new: rich_4075, rich_3278, rich_3938, fastapi_15763. The prompt forbids searching `tests/` ([system.md](submission_logs/submission_0.17_run5/prompts/system.md), lines 32 and 34).
- rich_3480 fixed one of two identical sites and submitted at 138 s of 600 (section a).
- At 1024, 74–78% of capped thoughts are cut mid-sentence. Long thoughts are "Wait" loops (4–6 per thought). Each capped call costs about 32 s (sections b-1, b-2).
- The earlier debrief concluded that "thinking 2048 (effect too small to see, costs time on L4)" should be dropped ([experiment_runs.md](progress/experiment_runs.md), Endgame Run Plan).

### Inferences
Changes that target the observed mechanisms, each testable against Run5 or Run4 on the 30-task set with one variable:

1. **Allow reading, not editing, the existing tests of the touched module.** Replace "never search `tests/`" with "read the existing tests for the function you change, and grep them for the issue's key terms". This is the only in-repo source of expected behaviour when the issue is a link. Targets: rich_3772, rich_4079, rich_3782, rich_3506 (whose test file already holds `_split_cells` cases; the agent read tests/test_segment.py once, at step 15).
2. **One regression run before submit.** `timeout 60 python -m pytest -x -q tests/test_<module>.py`, and revert any hunk that turns a passing test red. Targets: rich_4075, rich_3278, rich_3938, fastapi_15763. It costs one call, about 10–20 s.
3. **Sibling-site sweep after the first edit.** Grep the file or repo for the exact pattern that was changed. Targets: rich_3480, and the second-file partial_files cases (rich_3535, rich_3675, rich_3942).
4. **Replace hand-tracing with execution.** "If you are about to trace code by hand for more than 3 steps, run a 3-line Python check instead." This targets the 12-capped-call loops in rich_3063 and rich_3506. It would also save more time than 2048 thinking would cost.
5. **Keep thinking at 1024, or test 2048 cleanly.** If the user still wants to test 2048, run Run5's bundle at 8 minutes with only `thinking_budget` changed, on the 30 tasks. Expect the clock to take a few rich tasks. Judge by paired flips; with 30 tasks, only an effect of 4 or more tasks would be visible.
6. **Treat requests_7427 (and rich_3930, fastapi_15763, rich_3938) as unwinnable locally** when reading the 30-task results.

### Gaps
- None of these recommendations have been tested. The gains are estimated from the mechanism, not measured.
- I did not check whether the per-task time saved by fewer "Wait" loops would offset an extra pytest call.
- LB task mix and serving speed are unknown. A slower LB server makes every extra thought token more expensive.
