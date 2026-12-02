# Audit of `notebooks/experiment_analyzer.ipynb` outputs for `0.17_run7`

Scope: saved outputs of the notebook (read from the .ipynb JSON, not re-executed), checked against
`experiment_logs/experiment_0.17_run7.parquet`, `experiment_logs/experiment_0.17_run4.parquet`,
`traces/traces_0.17_run7/`, `traces/traces_0.17_run4/` and the bundles in `submission_logs/`.
Recomputation scripts are in `/tmp/r7audit/` (`dump.py`, `raw.py`, `ends.py`, `indep.py`, `pair.py`);
they parse the parquet and trace JSON directly and do not use the analyzer, except where marked
"(analyzer frame)". "Cell N" = 0-based index in the notebook's `cells` list.

## 1. What did the notebook compare, and is the setup clean?

### Takeaway
The notebook ran `EXPERIMENT = "0.17_run7"` against `PARENT = "0.17_run4"`. The paired sections
(cells 31-34) correctly limit themselves to the 30 shared tasks. But Run4 is not a one-variable
parent: it also differs in the time cap (7 vs 8 min) and the prompt's budget line. The planned parent
(`V1_run6`, the Run4 prompt at 8 min) has no local results. The bundle audit is clean, and the
temperature change (0.2 to 0.7) appears only in `config_diff` (cell 32).

### Cited Findings
- Cell 2 sets `EXPERIMENT = "0.17_run7"` and `PARENT = "0.17_run4"`, loads every experiment in `experiment_logs/` into `ALL`, and prints `Experiment('0.17_run7', tasks=30)`. There is no task filter in the notebook: the 30 tasks are simply the rows of the Run7 parquet. — [notebook cell 2](notebooks/experiment_analyzer.ipynb)
- The 30 parquet ids are exactly the 30 ids in `analysis_logs/temp07_task_ids.txt`, with no duplicates (14 fastapi, 15 rich, 1 requests; `fastapi_14851` is not in the set). — [experiment_0.17_run7.parquet](experiment_logs/experiment_0.17_run7.parquet); [temp07_task_ids.txt](analysis_logs/temp07_task_ids.txt)
- `compare`, `flip_table` and `mode_shift` pair on `a.index.intersection(b.index)`, so the comparison uses n = 30, not Run4's 129. Cell 31 shows `n=30`, `parent_rate 0.733` (22/30), `child_rate 0.700` (21/30). — [src/rethinking_deeply/compare.py `_paired`](src/rethinking_deeply/compare.py); [notebook cell 31](notebooks/experiment_analyzer.ipynb)
- Cell 6: the limits enforced in the traces are `max_tool_calls 60, max_time_minutes 8.0, max_turns 80, timeout_seconds 300`, and the archived eval_config holds the same values. The audit prints `- clean`. — [notebook cell 6](notebooks/experiment_analyzer.ipynb); [submission_0.17_run7/eval_config.yaml](submission_logs/submission_0.17_run7/eval_config.yaml)
- Cell 32 (`config_diff`) lists `max_time_minutes 7.0 → 8.0` and `root.temperature 0.2 → 0.7`. Cells 5 and 6 do not show the temperature. — [notebook cell 32](notebooks/experiment_analyzer.ipynb)
- `diff -r` of the two bundles shows three differences: `sampling.yaml` temperature 0.2 → 0.7, `eval_config.yaml` max_time_minutes 7 → 8, and the prompt budget line "7-minute ... about 35 calls" → "8-minute ... about 40 calls". `config_diff` misses the prompt edit because it only compares `prompt_chars`, which is the same length in both prompts. — [submission_0.17_run4/](submission_logs/submission_0.17_run4/); [submission_0.17_run7/](submission_logs/submission_0.17_run7/); [submission.py `Bundle.summary`](src/rethinking_deeply/submission.py)
- `progress/experiment_runs.md` gives the intended parent as the `V1_run6` bundle (the `0.17_run4` prompt at Max Time 8) and states "Only change: temperature 0.2 → 0.7". It also notes "Baseline `0.17_run4` mixes 7 min with 0.2". No `experiment_V1_run6.parquet` exists in `experiment_logs/`. — [progress/experiment_runs.md, row trace_0.17_run7](progress/experiment_runs.md)

### Inferences
- The paired numbers are computed correctly, but cells 31-34 attribute flips to "temperature" when the time cap also changed. Only `rich_4079` provably needed the eighth minute: its only source edit is at t = 454 s, after 420 s (analyzer calls frame, confirmed by the trace's elapsed times). The other two gains edited early: `fastapi_14616` at 155-160 s and `rich_3521` at 324 s.

### Gaps
- No 8-minute, temperature-0.2 run exists on these 30 tasks, so the effect of temperature cannot be separated from the effect of the extra minute.

## 2. Independent recomputation: which numbers hold?

### Takeaway
Every count and mean in the notebook that I recomputed matches the raw data. Two figures are
misleading through definition rather than arithmetic: "session_timeouts 4" (6 sessions actually
ended on the clock) and the all-runs summary rows, which set Run7's 30-task rate against 129-task
rates. The notebook does not report mean solve time, output tokens, or time per output token; I
computed them.

### Cited Findings
Recomputed from the parquet and traces, Run7 (30 tasks):

| Metric | Notebook (cell) | Recomputed | Verdict |
|---|---|---|---|
| resolved / rate | 21 / 0.700 (cell 5) | 21 / 0.700 | match |
| rate_solvable / n_env_broken | 0.700 / 0 (cell 5) | 0.700; none of the 30 is in the pooled 42-task env-broken set | match |
| patch_rate | 0.833 (cell 5) | 25/30 patches with a source change | match |
| gold_hit_rate | 0.767 (cell 5) | 23/30 (21 all, 2 partial) | match |
| submitted_rate | 0.8 (cell 5) | 24/30 traces call `submit_patch` | match |
| session_timeouts | 4 (cell 5) | 4 with the harness error string; **6** sessions cut by the clock (+`rich_3521`, `rich_4079`) | misleading (see section 3) |
| median tool calls | 25.5 (cell 5) | 25.5 (mean 27.6) | match |
| median agent time | 286.0 s (cell 5) | 286.0 s (mean 296.5 s) | match |
| total solve time | 2.69 h (cell 5) | 2.695 h; mean solve_time 323.4 s, median 289.2 s | match |
| tool_count_match | 30/30 (cell 5) | not independently re-derived | n/a |
| funnel: patch src / touches gold / resolved | 25 / 23 / 21 (cell 8) | 25 / 23 / 21; gold read 29 (`fastapi_14372` never `read_file`s its gold file) | match |
| means, unresolved / resolved: agent_time_s | 404.07 / 250.45 (cell 14) | 404.07 / 250.45 | match |
| tool_calls | 34.67 / 24.57 (cell 14) | 34.67 / 24.57 | match |
| llm_calls_main (turns) | 36.56 / 27.19 (cell 14) | 36.56 / 27.19; max 64 (`rich_3777`), so no task hit the 80-turn cap | match |
| n_compactions | 1.67 / 0.95 (cell 14); 1.17 overall (cell 36) | 1.67 / 0.95; 35 in total, mean 1.17 | match |
| compaction distribution | 0: 4R; 1: 14R/5U; 2: 3R/2U; 3: 2U (cell 25) | same | match |
| max_prompt_tokens | 15039.78 / 14212.57 (cell 14); p90 15417 (cell 36) | 15039.78 / 14212.57; p90 15417 | match |
| overhead_s, unresolved | 78.09 (cell 14) | 78.1. Two test timeouts dominate it: `rich_3480` 631.0 − 328.5 = 302.5 s, `rich_3772` 732.8 − 431.0 = 301.8 s | match, but see inferences |
| error table totals | 836 work calls; edit_file 27, read_file 268, run_command 541 (cell 18) | same; run_command errors 71 = 37 no-match + 30 python + 2 timeout + 1 budget + 1 failed | match |
| misuse | edit_file 0.222, read_file 0.015 (cell 19); 7 rejected calls in 4 tasks (cell 20) | 6/27 edit_file rejected (malformed args), 3 read errors + 1 missing-arg read; 10/836 = **1.20 % pooled**; task-mean **1.66 %** (cell 36 shows 0.017) | match |
| run_command timeouts | 2 (cell 18) | both in `rich_3480` (budget idx 4 and 14): the agent's own `timeout 15` returning 124, not the 300 s harness limit | match (but not harness timeouts) |
| paired flips | both 18, gained 3, lost 4, neither 5, net −1, p = 1.000 (cell 31) | same; exact McNemar on 3/4 gives 1.0 | match |
| per-repo flips | fastapi +1/−0, p = 1.0; rich +2/−4, p = 0.688; requests 0/0 (cell 31) | rich: 2·(1+6+15)/64 = 0.6875 | match |
| gained / lost tasks | gained `fastapi_14616`, `rich_4079`, `rich_3521`; lost `rich_3772`, `rich_3676`, `rich_3506`, `rich_3278` (cell 34) | same | match |
| mode_shift on 30 | Run4: 22 resolved, 5 no_patch, 2 rcwf, 1 partial; Run7: 21 / 5 / 3 / 1 (cell 33) | same | match |

Recomputed but not shown in the notebook (paired on the same 30 tasks, Run4 → Run7, from `/tmp/r7audit/pair.py`):

| Metric | Run4 (7 min, T=0.2) | Run7 (8 min, T=0.7) |
|---|---|---|
| mean solve_time | 315.4 s | 323.4 s (+8.0 s, +2.5 %) |
| median solve_time | 361.5 s | 289.2 s |
| total solve time | 2.628 h | 2.695 h (+0.067 h) |
| mean / median agent time | 297.2 / 348.3 s | 296.5 / 286.0 s |
| mean tool calls; tasks at 60 calls | 29.57; 2 | 27.60; 2 (`rich_3777`, `rich_4075`) |
| mean turns (LLM calls) | 31.67 | 30.00 |
| mean compactions | 1.20 | 1.17 |
| output tokens, total / per task | 261,586 / 8,720 | 264,072 / 8,802 |
| agent seconds per 1k output tokens | 34.08 | 33.69 (36.7 using solve_time) |
| misuse pooled / task-mean | 16/892 = 1.79 % / 2.12 % | 10/836 = 1.20 % / 1.66 % |
| edit_file rejected (malformed args) | 3 of 27 edit calls (+2 edit errors) | 6 of 27 |
| harness session-timeout errors / clock cut-offs | 5 / 8 | 4 / 6 |
| hidden-test timeouts (exit 124) | 1 | 2 |
| continuation nudges | 2 | 1 |

— sources: [experiment_0.17_run7.parquet](experiment_logs/experiment_0.17_run7.parquet), [experiment_0.17_run4.parquet](experiment_logs/experiment_0.17_run4.parquet), [traces_0.17_run7/](traces/traces_0.17_run7/), [traces_0.17_run4/](traces/traces_0.17_run4/), [notebook cells 5, 8, 14, 18-20, 25, 31, 33, 34, 36](notebooks/experiment_analyzer.ipynb)

- Cell 36 (`summary_table` over all runs) puts `0.17_run7` (n = 30, rate 0.700) next to `0.17_run4` (n = 129, rate 0.271, rate_solvable 0.402), and does the same for med_time_s (286 vs 343) and eval_hours (2.69 vs 11.29). These rows describe different task sets. — [notebook cell 36](notebooks/experiment_analyzer.ipynb)
- Cell 37 restricts to the intersection of all 11 runs, which is now only **9 tasks** (the chart title reads "Resolve rate on the 9 shared tasks"). Run7 scores 8/9 and Run4 7/9 there. — [notebook cell 37](notebooks/experiment_analyzer.ipynb)

### Inferences
- Agent behaviour hardly moved. Mean agent time, turns, compactions and output tokens per task are all within about 1-6 % of Run4, so temperature 0.7 did not make the model noticeably wordier or slower per token.
- The rise in mean solve time comes from sandbox overhead, not from the agent: two hidden-test timeouts each add about 300 s outside the agent clock. Mean agent time is flat (297.2 → 296.5 s).
- Misuse fell overall (fewer read_file errors), but malformed `edit_file` arguments doubled, 3 → 6. Six events are too few to call this a temperature effect.

### Gaps
- `tool_count_match` (30/30) and the phase and message-mode shares (cells 21, 29) were not re-derived without the analyzer; they depend on its call classification.
- First-edit bucket counts (cell 16) were checked only for the "never edited" bucket (5: `fastapi_14419`, `rich_3777`, `rich_3506`, `rich_3278`, `rich_3063`, all no_patch).

## 3. Do the failure and termination labels agree with the traces?

### Takeaway
All 9 failure-mode labels match a diff of the patch against the gold fix. Several termination labels
hide what actually ended the session. Two resolved tasks labelled `ended_no_submit` were cut off by
the 8-minute clock. Two tasks labelled `submitted` had used up the 60-call budget. Two
`right_file_wrong_fix` tasks actually hung the hidden tests (exit 124). No task hit the 80-turn cap,
so the `rich_3469`-style mislabel does not occur here.

### Cited Findings
Per-task check of each Run7 non-resolve (gold files exclude tests; patch files from `prediction`):

| Task | Notebook mode / termination (cells 9, 34, saved tasks frame) | Trace end and gold diff | Verdict |
|---|---|---|---|
| `fastapi_14419` | no_patch / session_timeout | error "session timeout (8.0 min)"; last step 458.7 s with a pending call; empty patch; gold = `fastapi/dependencies/models.py`, `utils.py` | correct |
| `rich_3063` | no_patch / session_timeout | timeout error at 469.5 s; empty patch; gold `rich/markup.py` | correct |
| `rich_3278` | no_patch / session_timeout | timeout error at 476.3 s; empty patch; gold `rich/ansi.py`. Run4 resolved it at 356.5 s | correct |
| `rich_3506` | no_patch / session_timeout | timeout error at 443.1 s; empty patch; gold `rich/segment.py`. Run4 resolved it at 372.0 s | correct |
| `rich_3777` | no_patch / **submitted** | 60/60 calls; call 61 returns `BudgetExceeded`; then `submit_patch` → `patch_size 0`. The agent writes "I still haven't applied the fix!" | mode correct; the termination hides the tool-budget exhaustion (an empty submit) |
| `rich_4075` | right_file_wrong_fix / **submitted** | 60/60 calls used (the last one applies the fix), submitted 714 bytes on `rich/console.py` = gold; tests_failed (exit 1) | mode correct; it also hit the tool budget, which the termination does not show |
| `rich_3676` | partial_files / submitted | patch touches `rich/traceback.py` only; gold also needs `rich/default_styles.py`; exit 1 | correct |
| `rich_3480` | right_file_wrong_fix / submitted | patch on `rich/text.py` (gold) fixes `append` only; gold also changes `append_text` (`text._spans.copy()`); hidden tests **exit 124** (test timeout) with empty output; solve_time 631.0 vs agent 328.5 s | mode is technically right, but the real mechanism is an incomplete fix that hangs the tests |
| `rich_3772` | right_file_wrong_fix / submitted | patch on `rich/traceback.py` (gold); hidden tests **exit 124** after `...................s..`; solve_time 732.8 vs agent 431.0 s | same: the tests time out, not a plain wrong fix |

Resolved tasks with misleading terminations:
- `rich_3521` (resolved, labelled `ended_no_submit`): no `submit_patch`. Its last step at 472.5 s is a thinking step with a `run_command`, and solve_time is 485.3 s, the same as the four error-flagged timeouts (481.9-486.5 s). — [traces_0.17_run7/trace_rich_3521.json](traces/traces_0.17_run7/trace_rich_3521.json)
- `rich_4079` (resolved, labelled `ended_no_submit`): no submit; last step at 459.3 s carries a budget warning "Only 8 tool call(s) remaining (52/60 used)"; solve_time 485.4 s; its only source edit is at 454 s. — [traces_0.17_run7/trace_rich_4079.json](traces/traces_0.17_run7/trace_rich_4079.json)
- Across all 11 parquets in `experiment_logs/`, no resolved task has a non-empty `error`, while 4 to 45 unresolved tasks per run carry "session timeout". So the harness records the timeout error only on failures, and `_termination` (which keys on the error string) labels clock-cut resolved tasks as `ended_no_submit`. — [experiment_logs/*.parquet](experiment_logs/); [trace_analysis.py `_termination`](src/rethinking_deeply/trace_analysis.py)
- The same mislabel hits the parent. Run4's `rich_3676` (resolved, `parent_termination ended_no_submit` in cell 34) has no submit and a last step at 419.9 s with solve 426.8 s, so it was clock-cut at 7 min. Run4's `rich_2725` and `rich_3067` match the same pattern. — [traces_0.17_run4/](traces/traces_0.17_run4/); [notebook cell 34](notebooks/experiment_analyzer.ipynb)
- `_termination` checks `submitted` before `budget_exhausted`, and has no turn-budget or test-timeout state. — [trace_analysis.py `_termination`](src/rethinking_deeply/trace_analysis.py)

### Inferences
- Corrected Run7 session endings: 6 clock cut-offs (4 no-patch failures and 2 resolved), 2 tool-budget exhaustions (`rich_3777` empty submit, `rich_4075` last-call submit), 22 voluntary submits. Of those 22, two had patches that made the hidden tests time out.
- Corrected failure mechanisms for the 9 losses: 4 ran out of clock before any edit, 1 ran out of tool calls before any edit, 2 left incomplete fixes that hang the tests, 1 edited the right file with a wrong fix after using all 60 calls, and 1 missed a second gold file.
- `rich_3772` hits a test timeout in 6 of 7 runs (Run4 is the only success, exit 0). Losing it looks like regression to the mean, not a temperature effect.

### Gaps
- Exit 124 does not say which hidden test hung. The tails are empty or nearly so, so a slow suite cannot be ruled out, though `rich_3480`'s missing `append_text` fix is a plausible infinite loop (self-append).

## 4. Errors, stale outputs, warnings

### Takeaway
There are no cell errors and no stale outputs from another run. Execution counts run 1-32 in order
and every printed name is `0.17_run7`. Three cells give misleading or empty results because of code
or text that predates 30-task subsets. The known `trace()` "nan" bug is still visible.

### Cited Findings
- No outputs of type `error`, no stderr streams, no warnings; code cells 2-43 executed in order (exec 1-32); cell 44 is empty and unexecuted. — [notebook](notebooks/experiment_analyzer.ipynb)
- Cell 38 prints `env-broken: 0` because it builds the env mask from Run7's `tasks` (30 tasks, none env-broken) instead of the matrix's 129 tasks. Its "never" column (85; fastapi 47, requests 12) therefore includes the 42 pooled env-broken tasks. Only 43 never-solved tasks are solvable (rich 25, fastapi 13, requests 4, httpx 1). — [notebook cell 38](notebooks/experiment_analyzer.ipynb); recomputed from all parquets + `env_broken_tasks()`
- Cell 40 ("Solvable tasks no run has ever resolved") returns an empty DataFrame because it filters Run7's `tasks`, and the temp07 set has no never-solved tasks by design. — [notebook cell 40](notebooks/experiment_analyzer.ipynb); [experiment_runs.md](progress/experiment_runs.md)
- Stale markdown: cell 35 says the second table restricts "to the 75 tasks they all share", but the output covers 9 tasks. Cell 30 says "A net change of 2 on 129 tasks", but the comparison is 30 tasks. — [notebook cells 30, 35, 37](notebooks/experiment_analyzer.ipynb)
- Cell 42 (`exp.trace("rich_3772")`) prints `read_file: nan` for every read, the open backlog bug (`r.command` is a float NaN, so `r.command or r.filepath` never reaches the path). — [notebook cell 42](notebooks/experiment_analyzer.ipynb); [progress/fix_backlog.md](progress/fix_backlog.md)
- Cell 43 overwrote `analysis_logs/tasks_0.17_run7.parquet`, `calls_0.17_run7.parquet` and `summary_all.csv` (intended behaviour). — [notebook cell 43](notebooks/experiment_analyzer.ipynb)

### Inferences
- Cells 38-40 compute task-level filters from the current experiment's `tasks` while the matrix spans all runs. This was harmless when every run had 129 tasks, but it is wrong for 30-task subsets.

### Gaps
- None.

## 5. What the notebook says about Run7, corrected

### Takeaway
Run7 resolved 21/30 against Run4's 22/30 on the same tasks: +3 / −4, net −1, McNemar p = 1.0. That is
exactly the 21.1 the history predicted, and within noise. By the pre-registered rule in
`experiment_runs.md` (adopt only at +3 net; reject if mean solve time rises) temperature 0.7 is not
adopted. Agent effort and verbosity are unchanged. All losses are rich tasks: two of Run4's
mid-length solves ran out of the clock before any edit, and two failed on the gold file (an
incomplete fix and a hidden-test timeout).

### Cited Findings
- Headline: 21/30 = 0.700, 25 patches, 23 touch a gold file, 24 submitted. — [notebook cell 5](notebooks/experiment_analyzer.ipynb)
- Paired: fastapi 13/14 (+1, `fastapi_14616`); rich 7/15 vs Run4's 9/15 (+2 `rich_4079`, `rich_3521`; −4 `rich_3772`, `rich_3676`, `rich_3506`, `rich_3278`); requests 1/1. — [notebook cells 31, 34](notebooks/experiment_analyzer.ipynb)
- Decision rule in `experiment_runs.md`: "Reject if it loses an always-solved task, raises the tool misuse rate above 2.1%, or raises mean solve time ... Adopt only at +3 net or better". The 11 previously always-solved tasks (`fastapi_14301`, `14372`, `14458`, `5077`, `9555`, `requests_6644`, `rich_2725`, `2943`, `3043`, `3067`, `4077`) all resolved in Run7. Misuse is 1.66 % task-mean / 1.20 % pooled, below 2.1 %. Mean solve_time rose 315.4 → 323.4 s. Net is −1. — [progress/experiment_runs.md](progress/experiment_runs.md); recomputed (section 2)
- Losses: `rich_3506` and `rich_3278` were solved by Run4 in 372 s and 357 s, but in Run7 they reached 8 minutes with no edit (24 and 31 calls). `rich_3676` missed `rich/default_styles.py`. `rich_3772` hung the tests (exit 124). — section 3 table
- Unresolved tasks use more clock (agent 404 s vs 250 s), edit later (first edit call 28.75 vs 16.67), edit less (0.56 vs 1.48 source edits) and verify less after editing (0.33 vs 0.90). — [notebook cell 14](notebooks/experiment_analyzer.ipynb)
- Resolve rate falls with later first edits: 100 % of 6 when the first edit is at calls 1-10, 50 % of 2 at calls 31-60, and 0 % of the 5 tasks that never edited. — [notebook cell 16](notebooks/experiment_analyzer.ipynb)
- Funnel: the gold file surfaces in 30/30 and is read in 29/30. The biggest drop is "read → source edit made" (29 → 25), then "touches gold → resolved" (23 → 21). — [notebook cell 8](notebooks/experiment_analyzer.ipynb)

### Inferences
- What to correct in the debrief:
  - Say 6 clock cut-offs, not 4. Run4 had 8 on the same tasks, so the eighth minute helped only marginally.
  - Say the parent differs in two knobs plus the prompt budget line.
  - Do not use cell 36's 0.700 vs 0.271/0.402 or cell 37's 9-task chart as evidence.
  - Treat the cell 38 "never" counts as including env-broken tasks.
- What matters for the debrief:
  - Temperature 0.7 left output tokens, turns, compactions and time per token unchanged. It shuffled which "sometimes" rich tasks get solved: 6 of the 7 flips are rich tasks with historical solve shares of 0.14-0.50 (cell 39). That is consistent with run-to-run variance, not a systematic effect.
  - The extra solve time is test-time overhead (two exit-124 runs at about 300 s each). That counts toward the 12-hour cap even though the agent clock is flat.

### Gaps
- Separating the temperature effect from the 7 → 8 minute effect needs a `V1_run6` (8 min, T = 0.2) local run on the same 30 tasks.
- With a single run per configuration there is no noise floor. Cell 39 shows that most of these 30 tasks flip between runs anyway.
