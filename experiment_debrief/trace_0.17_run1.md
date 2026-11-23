# Trace 0.17 Run-1

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `0.17_run1` | `0.15_run1` | 75 (42 solvable) | <ul><li>Prompt: baseline + Gemini mod</li><li>Thinking: 2048 (parent 4096)</li><li>Max output: 8192</li><li>**Enforced:** 50 calls / 75 turns / **8 min** / 300 s per command</li></ul> | 0.17 | 0.293 (22/75); **0.524 solvable (22/42)** |

Numbers come from `notebooks/experiment_analyzer.ipynb` run on `EXPERIMENT = "0.17_run1"`,
`PARENT = "0.15_run1"`, plus trace queries on `Experiment("0.17_run1")` noted inline.
"Solvable" excludes the 33 env-broken tasks (29 fastapi missing `inline_snapshot`/`dirty_equals`,
4 requests with mass collection errors).

---

## 0. Integrity: the archived bundle is not the one that ran

- `Experiment.audit()` flags two things:
  - The traces enforce **`max_time_minutes = 8.0`**, but the archived
    `submission_0.17_run1/eval_config.yaml` says 7.
  - The prompt says "stops at 8 minutes", which matches what ran but not the archive.
- The parent `0.15_run1` ran at 7 minutes, and so did every later run (`0.17_run2`, `0.17_run3`,
  `vanilla_*`). **0.17_run1 is the only run with an 8-minute session.**
- `config_diff` reports only `thinking_budget 4096 → 2048`, because it reads the archived config.
  The parent comparison therefore changed **two** variables: thinking budget and session time
  (section 7).
- `progress/experiment_runs.md` also lists "Max Time: 7" for this run and needs the same correction.
- ~~Unknown: whether the zip uploaded for LB 0.17 had 7 or 8 minutes.~~ **Resolved 2026-11-22:**
  the re-downloaded zip is byte-identical to the archive and has **7 minutes**. Its
  `eval_config.yaml` was edited after this local run finished, so the LB ran 7 minutes and these
  traces ran 8. See section 9 of the `0.17_run4` debrief.

## 1. Headlines

| Metric | Value |
| --- | --- |
| Resolved | 22/75 (0.293); 22/42 solvable (0.524) |
| Patch rate / gold-hit rate / submitted rate | 0.84 / 0.75 / 0.77 |
| Session timeouts | 16 (9 on solvable tasks) |
| Context-window errors | 0 |
| Median tool calls / median agent time | 28 / 342 s |
| Summed solve time | 6.94 h for 75 tasks |
| Harness tool-count reconciliation | 75/75 |

## 2. Solve funnel (42 solvable tasks)

| Stage | Tasks | Share |
| --- | --- | --- |
| Gold file surfaced in an observation | 40 | 95% |
| Gold file read | 37 | 88% |
| Source edit made | 35 | 83% |
| Patch has a source change | 35 | 83% |
| Patch touches a gold file | 29 | 69% |
| Resolved | 22 | 52% |

- The agent finds the right code: 88% of solvable tasks read the gold file.
- Tasks are lost in two places:
  - **Read → edit the right file** (37 → 29). Six tasks edit the wrong file or never edit.
  - **Right file → passing fix** (29 → 22).

### Failure mode × termination (all 75)

| failure_mode | sandbox_error | session_timeout | submitted | tool_budget | total |
| --- | --- | --- | --- | --- | --- |
| env_broken | 1 | 7 | 25 | 0 | 33 |
| no_patch | 0 | 3 | 3 | 0 | 6 |
| partial_files | 0 | 3 | 4 | 0 | 7 |
| resolved | 0 | 0 | 21 | 1 | 22 |
| right_file_wrong_fix | 0 | 0 | 3 | 0 | 3 |
| wrong_file | 0 | 3 | 1 | 0 | 4 |

- **No patch (6).**
  - Three timed out before any edit (`fastapi_14419`, `fastapi_14616`, `rich_3180`).
  - Three submitted an empty diff (`rich_3942`, `rich_3938`, `fastapi_15785`). Two of them
    concluded the code was already correct ("the current styles match the test expectations";
    "this behavior correctly preserves…"). Prompt rule 4 ("ALREADY FIXED BUGS … call
    `submit_patch()` immediately") allows exactly that. On this benchmark the `FAIL_TO_PASS`
    tests fail on the base commit by definition, so an empty diff is always wrong.
  - `fastapi_15785` used all 50 calls without an edit and then submitted.
- **Partial files (7).** These are mostly multi-file gold patches: `rich_3930` (26 files, a unicode
  table regeneration), `fastapi_15800` (8 files incl. `docs_src/`), `httpx_3672` (7 files),
  `rich_3486` (3). Some of these are probably out of reach in 8 minutes whatever the prompt says.
- **Right file, wrong fix (3)** and **wrong file (4)** are the reasoning failures. Three of the
  four wrong-file tasks also timed out.

### Failure mode by repo

| failure_mode | fastapi | httpx | requests | rich |
| --- | --- | --- | --- | --- |
| env_broken | 29 | 0 | 4 | 0 |
| no_patch | 3 | 0 | 0 | 3 |
| partial_files | 3 | 1 | 0 | 3 |
| resolved | 17 | 0 | 1 | 4 |
| right_file_wrong_fix | 2 | 0 | 0 | 1 |
| wrong_file | 2 | 0 | 0 | 2 |

- Rich is the weak repo: 4/13 resolved, against 17/27 on solvable fastapi.

## 3. Budget use (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Agent time (time util) | 231 s (0.48) | 403 s (0.84) |
| Tool calls (tool util) | 22.2 (0.44) | 33.7 (0.67) |
| LLM turns (turn util) | 24.7 (0.33) | 35.7 (0.48) |
| First source edit | call 12, 132 s | call 22, 261 s |
| Source edits / verified after edit | 1.6 / 91% | 2.6 / 40% |
| Compactions | 0.8 | 1.9 |
| Max prompt tokens (context util) | 13,968 (0.68) | 15,108 (0.71) |

### Resolve rate by first-edit call

| First edit at call | 1–10 | 11–15 | 16–20 | 21–30 | 31–60 | never |
| --- | --- | --- | --- | --- | --- | --- |
| Tasks | 15 | 5 | 5 | 6 | 4 | 7 |
| Resolve rate | 87% | 40% | 60% | 50% | 0% | 14% |

## 4. Context compaction: edit before the first compaction

Compaction fires when the prompt passes ~14,336 tokens. The task starts at a median **3,860
tokens** (system prompt plus issue), which leaves about 10.4k tokens of tool output. Median prompt
growth per call:

| Call | Median tokens added |
| --- | --- |
| `read_file` | 608 |
| inline python | 524 |
| `edit_file` | 432 |
| search | 235 |

That works out to roughly 15–20 calls before the first summary. In resolved tasks the first
compaction lands at 185–230 s.

**Resolve rate by number of compactions:**

| Compactions | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| Resolved | 7/7 | 12/16 | 3/18 | 0/1 |

- With 0–1 compactions, 19/23 tasks resolve. With **2 or more**, 3/19 do.

**Not just a stand-in for call count.** Within the same call-count band, a second compaction still
goes with failure:

| Tool calls | 1 compaction resolved | 2 compactions resolved |
| --- | --- | --- |
| 21–30 | 83% (6) | 25% (4) |
| 31–40 | 67% (3) | 0% (4) |

**Timing matters more than count.**

| Ordering | Resolved |
| --- | --- |
| First edit before the first compaction (or no compaction) | **17/20 (85%)** |
| First compaction before the first edit | **5/22 (23%)** |
| Second compaction before the first edit | 1/11 |

The compaction summary appears to drop the localisation detail (exact lines, the cause) before it
has become an edit. The agent then re-reads, compacts again, and runs out of time.

**Caveat from the other runs (section 8):**
- The 85% / 23% split holds in all six runs (63–85% vs 7–29%).
- Prompts that push for earlier edits did not change how many tasks edit before compacting: 20 in
  run1, 21 in `0.17_run3` with its "edit by call 14" and STATE-line rules.
- The sub-agent runs did raise that count to 27–32, but their resolve rate after an early edit fell
  to 63–66%.
- So part of the effect is selection: easy tasks localise fast. Forcing an earlier edit does not
  turn a hard task into an easy one. What can still be pulled is context spent per call and calls
  wasted on misuse (section 6).

## 5. Time: slow generation turns drive the timeouts

- Calls are a median **4.2 s apart**, but the tail is long (p90 27 s, p99 67 s).
- Gaps over 40 s between calls are long thinking or generation turns.
  - Solvable unresolved tasks: **2.5 per task, 147 s on average**.
  - Resolved tasks: 0.7 per task, 39 s.
- In the 9 solvable session timeouts, slow turns used **155–346 s of the 480 s budget**.
  - `rich_3180` made only 10 tool calls in 427 s.
- The prompt's "keep reasoning to 2~5 sentences" is not followed on hard tasks.
- `0.17_run2`/`run3` cut thinking to 1024, and slow-turn time fell from 91 s to 22–27 s per task.
  Resolves did not rise and timeouts did not fall, but those runs also had 7 minutes, not 8.

## 6. Tool use and errors

- 2,249 tool calls (all 75 tasks); 333 non-ok (14.8%).
- Most non-ok calls are normal debugging: 141 empty searches and 73 python errors.
- **Real misuse is 88 calls (3.9%).**

| Outcome | edit_file | read_file | run_command | write_file | total |
| --- | --- | --- | --- | --- | --- |
| ok | 162 | 762 | 985 | 7 | 1916 |
| search_no_match | | | 141 | | 141 |
| python_error | | | 73 | | 73 |
| read_failed | | 39 | | | 39 |
| missing_args | 17 | 1 | | 1 | 19 |
| budget_exhausted | 6 | | 7 | | 13 |
| malformed_args | 11 | | | | 11 |
| command_failed | | | 10 | | 10 |
| write_blocked | | | | 7 | 7 |
| edit_failed / edit_no_match | 12 | | | | 12 |
| test_failed / timeout | | | 8 | | 8 |

Corrections to the first-draft reading, from the traces:

- **`read_failed` (39/39) is argument corruption, not missing files.** The model puts the line
  range inside the path:
  `{'filepath': 'fastapi/dependencies/utils.py`,start_line:210,end_line:220'}`.
  The prompt shows the call as `` `read_file(filepath, start_line, end_line)` `` in backticks,
  and the model copies that style. This wastes 39 calls.
- **`edit_file` has the highest misuse rate of any tool: 19% (46/208 non-ok).**
  - 30 calls in 12 tasks were rejected by ADK before running (93% of them `edit_file`).
    Multi-line `old_string`s (for example a function signature) break the JSON into stray keys,
    so `old_string` goes missing.
  - `fastapi_14605` retried the broken call 10 times in a row, against the prompt's "DO NOT
    retry".
  - 5 more edits were ambiguous ("Target string occurs 2–8 times").
  - In contrast, `run_command` with a heredoc had **zero** argument rejections in 1,224 calls.
    Multi-line edits are safe through the Python fallback.
- **`write_file` failures are not budget exhaustion.** All 7 `write_blocked` are
  `write_file('/tmp/repro.py')`, rejected as path traversal. Prompt rule 6 ("Write temporary files
  ONLY to `/tmp/`") sends the model there.
  - Follow-up `python3 /tmp/repro.py` calls then fail and show up as `python_error`.
  - Five other `write_file` calls created `reproduction_script.py` or a test file inside
    `/workspace`, which ends up in the patch.
- **`python_error` (73) does not show weak Python.**
  - All 73 are verify-phase repro scripts.
  - Many are the intended outcome: scripts that print "Test failed" while the bug is present.
  - Others are "can't open file /tmp/repro.py" after the blocked write.
  - Only a handful are genuine `SyntaxError`s.
- **Budget exhaustion** cut off 13 calls (6 edits, 7 commands).

### Calls by phase (budgeted calls)

| Phase | Resolved | Not resolved |
| --- | --- | --- |
| explore | 61.5% | 70.1% |
| verify | 27.0% | 18.2% |
| edit | 7.6% | 9.5% |
| review | 3.7% | 2.1% |

- Unresolved tasks spend more of their calls exploring and less verifying. Verification happens
  only once an edit exists (91% vs 40% verified after edit).
- Repro runs before the first edit do not separate resolved from unresolved: 57% vs 48% in this
  run, reversed in `0.15_run1`. This is not a lever.

## 7. Against the parent (`0.15_run1`)

| Group | n | Parent | Child | Both | Gained | Lost | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 75 | 0.267 | 0.293 | 19 | 3 | 1 | 0.625 |
| fastapi | 56 | 0.268 | 0.304 | 14 | 3 | 1 | 0.625 |
| rich | 13 | 0.308 | 0.308 | 4 | 0 | 0 | 1.000 |

| Task | Parent | Child |
| --- | --- | --- |
| `fastapi_14851` gained | no_patch, session_timeout | resolved, submitted (398 s) |
| `fastapi_11194` gained | no_patch, session_timeout | resolved, submitted (292 s) |
| `fastapi_14873` gained | no_patch, submitted | resolved, tool budget (426 s) |
| `fastapi_14616` lost | resolved | no_patch, session_timeout (484 s) |

- The net +2 is **not significant** (p = 0.625).
- Shifts in failure mode: no_patch −4, right_file_wrong_fix −2, partial_files +2, wrong_file +2.
- Solvable timeouts fell from 14 to 9, and empty sessions from 3 to 0.
- Because the session also grew from 7 to 8 minutes, the gain cannot be credited to thinking 2048.
  - Only `fastapi_14873` finished after the 7-minute mark.
  - The other two gains finished inside 7 minutes, so the extra minute does not explain them
    directly.

## 8. What the later runs say (42 solvable tasks shared by all six runs)

| Run | Resolved | Edit before 1st compaction | Resolve rate, edit first | Resolve rate, compaction first | Timeouts | read_failed | write_blocked | Bad edit args | Slow-turn s / task |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.15_run1 | 20 | 21 | 0.81 | 0.14 | 14 | 10 | 8 | 13 | 83 |
| **0.17_run1** | **22** | 20 | **0.85** | 0.23 | 9 | 21 | 4 | 14 | 91 |
| 0.17_run2 | 21 | 22 | 0.77 | 0.20 | 9 | 17 | 4 | 13 | 27 |
| 0.17_run3 | 22 | 21 | 0.76 | 0.29 | 12 | 2 | 3 | 18 | 22 |
| vanilla_run1 | 22 | 32 | 0.66 | 0.10 | 13 | 3 | 3 | 2 | 140 |
| vanilla_run2 | 18 | 27 | 0.63 | 0.07 | 17 | 0 | 0 | 0 | 150 |

- Every single-agent variant lands at 20–22 of 42. Only 16 solvable tasks ever flip between runs,
  and no run has been repeated, so the noise floor is unknown.
- `0.17_run3` (LB 0.13) changed the prompt, thinking and budgets at once. Its STATE line, "bug
  always exists" rule and "edit by call 14" rule cannot be judged from it separately.

## Bottom line

1. **The agent finds the code; it loses the task after that.**
   - 88% of solvable tasks read the gold file, but only 52% resolve.
   - The loss sits between reading the right file and committing a correct, complete edit:
     6 never edit the right file, and 7 touch the gold file but fail.
2. **Edit before the first compaction.** Tasks that edit before the context is first summarised
   resolve 85% of the time; tasks that compact first resolve 23%. This repeats in every run.
   Prompt rules that only say "edit earlier" have not moved the share of tasks that manage it.
   The levers still available are:
   - spend fewer tokens per call (narrow reads, capped grep output);
   - waste fewer calls on misuse;
   - spend less wall clock on long turns.
3. **Roughly 50 calls across these 75 tasks were pure tool misuse, and the prompt caused much of it.**
   - `read_file` arguments merged into the path: 39 calls.
   - Multi-line `edit_file` arguments rejected or retried: 30 calls.
   - `write_file` to `/tmp`: 7 calls.
   - Each of these is a fixable instruction, not a model limit.
4. **Rule 4 ("already fixed → submit") is wrong for this benchmark** and produced two of the three
   empty submissions.
5. **Timeouts come from slow generation turns.** They took 155–346 s of each solvable timeout's
   480 s.
6. **This run's lead may come from the 8-minute session, not the thinking change.** That is
   unconfirmed until it is replicated.

---

## Next steps

Two runs on the same 75-task subset, paired against `0.17_run1`:

| Run | Parent | Single change | Purpose |
| --- | --- | --- | --- |
| **A: `0.17_run4` (replicate)** | 0.17_run1 | none: the run1 bundle as it actually ran (8 min) | First noise floor; shows whether 22/42 holds without the 7→8 confound |
| **B: `0.17_run5` (prompt fix)** | 0.17_run4 | `prompts/system.md` only | Removes measured tool misuse and the empty-submit rule; adds context economy |

- Run A uses the run1 `agent.yaml`, `configs/sampling.yaml` and `prompts/system.md` unchanged,
  with the corrected `eval_config.yaml` below.
- Run B uses that same `eval_config.yaml` with the new `prompts/system.md`.
- `agent.yaml` and `configs/sampling.yaml` are **unchanged** in both runs.
- Deliberately left out of B:
  - the STATE line and completeness pass from `0.17_run3` (untested on their own);
  - a lower thinking budget (tested in run2/run3 with no gain);
  - a cap on repro runs (no signal, section 6).

**Predictions for B vs A** (check from the traces even if the score moves within noise):

| Metric (solvable) | A expected | B target |
| --- | --- | --- |
| `read_failed` | ~20 | ≤ 3 |
| `write_blocked` | ~4 | 0 |
| `edit_file` missing/malformed args | ~14 | ≤ 5 |
| Empty-diff submissions | ~3 | 0 |
| Untracked scratch files in patches | > 0 | 0 |
| Median prompt tokens added per `read_file` | ~608 | < 500 |
| Tasks with first edit before first compaction | ~20 | ≥ 22 |

**Decision rule.**
- Adopt B if the misuse metrics hit their targets and paired flips against A are net ≥ 0.
  The score alone cannot separate a 2-task change on 42 tasks.
- If A itself drops below 20/42, treat 0.17_run1's 22 as noise. Then re-check the 7 vs 8 minute
  question before any further prompt work.

**12-hour cap.** At 8 minutes, 75 tasks took 6.94 h of summed solve time, which scales to ~11.9 h
for 129 tasks. That is too close to the cap. Before an LB submission, rerun the chosen bundle with
`max_time_minutes: 7` and change the budget line in the prompt to match. Only two lines change:
`eval_config.yaml` → `max_time_minutes: 7`, and rule 1 of `system.md` → "8-minute" becomes "7-minute".

Run `Experiment("<run>").audit()` on each bundle before zipping. It must come back clean.

### Bundle file: `eval_config.yaml` (runs A and B)

Records the limits the 0.17_run1 traces actually enforced.

```yaml
evaluation:
  timeout_seconds: 300
  verification_timeout_seconds: 300
  max_tool_calls: 50
  max_turns: 75
  max_time_minutes: 8
```

### Bundle file: `prompts/system.md` (run B)

Changes against the 0.17_run1 prompt, each tied to a measured failure:

| Section | Change | Evidence |
| --- | --- | --- |
| Rule 1 | States both limits plainly | Prompt and archive disagreed |
| Rule 3 | "before turn 16" → "on or before Call 15", matching the timeline | Rule and timeline disagreed |
| Rule 4 | "Already fixed → submit" → "the bug always exists; never submit an empty diff" | 2 of 3 empty submissions cite it |
| Rule 6 | `write_file` cannot reach `/tmp`; scratch files go through `run_command` | 7 `write_blocked` + follow-on python errors |
| Tools | Named-argument examples; never put line numbers in `filepath` | 39 `read_failed` |
| Tools / Step 2 | `old_string` limited to 1–3 unique lines; larger or signature edits go straight to the Python fallback | 30 rejected edit calls; 0 heredoc rejections |
| Tools / Step 1 | Read 40–80 line windows; pipe searches through `head` | `read_file` is the largest context consumer |
| Heuristics | Empty diff at Call 24 → edit best candidate before submitting | 3 empty submissions |
| Edit quality | "edge case you listed in step 1" → "the issue describes" (step 1 has no such list) | Dangling reference |

No curly braces anywhere (ADK state substitution).

````markdown
You are an elite, deterministic software engineer. Your objective: make the smallest correct change to the SOURCE code in /workspace to pass the hidden validation tests.

# CRITICAL CONSTRAINTS
1. BUDGET: 50 tool calls and a strict 8-minute wall clock that you cannot see. Long thinking costs more time than tool calls do. Keep reasoning to 2~5 sentences per call.
2. NEVER MODIFY TESTS: Never edit or create files in `tests/`, `test_*.py` or `*_test.py`.
3. EDIT EARLY: You MUST call `edit_file()` on or before Call 15. A session that only reads scores zero.
4. THE BUG ALWAYS EXISTS: The hidden tests fail on the current code. If your reproduction script passes on the unmodified codebase, your script does not exercise the bug: re-read the issue and edit your best candidate location. NEVER call `submit_patch()` while `git diff` is empty.
5. TIMEOUT SAFETY: Prefix all execution commands with `timeout 15`.
6. NO SCRATCH WORK IN WORKSPACE: Never create scratch files in `/workspace`; they end up in your patch. `write_file` cannot write outside `/workspace`, so never use it for scratch files. Run scripts inline with `python3 - <<'EOF'` through `run_command`. If you need a file, create it through `run_command` in `/tmp/`, for example `cat > /tmp/repro.py <<'EOF'`.

---

# AVAILABLE TOOLS
Every argument goes in its own named field. `filepath` holds only a path: never put line numbers, commas or backticks inside it.

- `run_command(command)`: Counts towards the budget. Executes non-interactive bash in `/workspace`. Keep output small: `git grep -n -F 'symbol' <package_name>/ | head -n 20`, `sed -n 'A,Bp' path/to/file.py`.
- `read_file(filepath, start_line, end_line)`: Counts towards the budget. Reads at most 150 lines, but read only 40 to 80 lines around what you need.
  Example: filepath="fastapi/routing.py", start_line=200, end_line=260
- `edit_file(filepath, old_string, new_string)`: Counts towards the budget. Replaces an EXACT snippet.
  - `old_string` is 1 to 3 lines copied exactly from the file, with the same indentation, and must occur only once in that file.
  - If the tool says the target occurs several times, add one neighbouring line to `old_string`.
  - For a change spanning more than 3 lines, or any change to a function signature, do not use `edit_file`: use the Python fallback in Step 2.
- `write_file(filepath, content)`: Counts towards the budget. ONLY for creating a new source module the issue explicitly requires, inside `/workspace`. Never for scratch files.
- `submit_patch()`: FREE tool. Creates the final diff and terminates the session. Must be your final action.
- `get_status()`: FREE tool. Shows budget remaining.

---

# HARD EXECUTION BUDGET & TIMELINE
- Calls 1 to 9: LOCATE. Search ONLY source directories (`src/`, `<package_name>/`). Only search `docs/` if specified and never search `tests/` to solve the task problem.
- Calls 10 to 15: EDIT. You MUST call `edit_file` or apply the Python fallback on or before Call 15, using your best candidate location.
- Calls 16 to 23: VERIFY. Run a short test or inline reproduction script to confirm the bug is fixed.
- Call 24+: SUBMIT. Run `git status --short && git diff`, then immediately call `submit_patch()`. Do NOT stall, do NOT re-explore anything.

---

# STEP-BY-STEP OPERATIONAL PROTOCOL

## Step 1: Rapid Localization (Calls 1-9)
- Identify if the repository uses a `src/` layout (e.g., `src/requests`) or root package layout (e.g., `fastapi/`, `rich/`).
- Search ONLY inside the primary package directory using a literal match, and cap the output:
  `run_command("git grep -n -F 'target_symbol' <package_name>/ | head -n 20")`
- Read only the 40-80 relevant lines with `read_file`. Do not re-read a range you have already read unless you need its exact text for an edit.

## Step 2: Minimal Surgery (Calls 10-15)
- Formulate the smallest correct patch addressing the root cause.
- Change only logic, never docstrings, comments, or formatting.
- Small change (1 to 3 lines): `edit_file(filepath="...", old_string="...", new_string="...")`.
- Larger change, function signature, or any `edit_file` failure: DO NOT retry `edit_file`. Run this Python script via `run_command`:
  ```bash
  python3 - <<'EOF'
  path = "target_file.py"
  with open(path, "r") as f:
      content = f.read()
  old = '''exact old lines
  copied from the file'''
  new = '''replacement lines'''
  assert content.count(old) == 1, "Ambiguous or missing match"
  with open(path, "w") as f:
      f.write(content.replace(old, new, 1))
  print("SUCCESS")
  EOF
  ```

## Step 3: Fast Guarded Verification (Calls 16-23)
- Always set `PYTHONPATH` so the local modified code is imported, not the pre-installed system package:
  `timeout 15 env PYTHONPATH=src:. python3 - <<'EOF' ... EOF`
- If testing an infinite loop or hanging bug, always arm a signal alarm:
  ```python
  import signal
  signal.alarm(10) # Failsafe against hangs
  ```
- If a test fails due to pre-existing environmental issues (`ModuleNotFoundError`, `httpbin`, fixture errors), IGNORE IT IMMEDIATELY. Do not debug the environment.

## Step 4: Verification & Lock-In (Calls 24+)
- Run `run_command("git status --short && git diff")`.
- Confirm:
  1. Only intended source files are modified.
  2. No untracked files exist in `/workspace` (remove any you created with `git clean -f`).
  3. The diff is not empty and directly implements the issue's requirements.
- Call `submit_patch()`.
- Return a 1-sentence completion summary.

---

# DECISION HEURISTICS
- If `pytest` fails with fixture/setup errors: Disregard the failure, check your diff against the issue, and submit.
- If a reproduction script hangs: The bug is diagnosed. Apply the fix. Do not rerun hanging tests without `timeout 10`.
- If approaching Call 24 or 5 minutes of elapsed time: Stop exploring. Apply your best-guess fix immediately and call `submit_patch()`. An imperfect patch can pass tests; an unsubmitted session always fails.
- If `git diff` is empty at Call 24: edit your best candidate location now, then submit. Never submit an empty diff.
- If facing an ambiguous issue take the most literal reading and act. Never ask questions.
- If search yields several candidate locations choose where the wrong behaviour is produced, not where it is observed.
- If search returned nothing try one different literal string, then edit your best candidate.
- If stuck after a failed fix make a different, smaller change; never repeat the same edit.

---

# EDIT QUALITY
- Fix the cause, not the symptom, and do not special-case the example from the issue.
- Change only what the issue requires. No refactors, no reformatting, no docstring or comment edits unless the issue asks for them.
- Keep existing signatures, defaults and backward compatibility. Match the surrounding style and error-handling idioms.
- Use the exact exception class and message text from the issue; if only described, copy the wording style of neighbouring messages.
- Handle every edge case the issue describes.
- For documentation-code tasks, edit the executable example code (for example docs_src/ in FastAPI), not the prose.

---
````
