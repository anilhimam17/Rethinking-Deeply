# Trace Vanilla Run-2 (V2_run2)

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `vanilla_run2` | `vanilla_run1` (direct); anchor `0.17_run3` | 75 (42 solvable), all shared with both | <ul><li>Architecture unchanged: main agent + `code_analyzer_agent` (read-only, called first)</li><li>Main prompt rewritten, 5,317 → 10,037 chars: exit-code table, Pydantic V2 primer, reproduction-script template, outdated-tests policy, "edit mandate", budget and tool name now correct</li><li>Analyzer prompt, 2,264 → 4,976 chars: same primer and exit-code table, ≤ 80 lines per read, "stop at 7 of 10 calls" rule</li><li>Max output: **8192 → 12288** (one sampling file, both agents)</li><li>Thinking: 2048 (main and sub-agent)</li><li>**Enforced:** 60 calls / 80 turns / 7 min / 300 s, shared by both agents</li></ul> | 0.12 | 0.240 (18/75); **0.429 solvable (18/42)** |

Numbers come from `notebooks/experiment_analyzer.ipynb` run on `EXPERIMENT = "vanilla_run2"`,
`PARENT = "0.17_run3"`, plus trace queries on `Experiment("vanilla_run2")` and
`Experiment("vanilla_run1")` noted inline. Every V2_run1 figure quoted next to a V2_run2 figure was
recomputed with the same query, so the pairs are comparable.
"Solvable" excludes the 33 env-broken tasks: 29 fastapi missing `inline_snapshot`/`dirty_equals`,
and 4 requests with mass collection errors.

---

## 0. Integrity

- **The audit flags one thing, on both agents:** `max_output_tokens=12288`. Any prompt above
  32,768 − 12,288 = **20,480 tokens** raises `ContextWindowExceededError`, and compaction only
  triggers at ~14.3k. It fired 11 times, all inside the sub-agent (section 3).
- **The V2_run1 prompt bugs are fixed:**
  - The main prompt now states the enforced budget (60 calls, 7 minutes). No task submitted early
    because of a budget mismatch.
  - The tool is named correctly (`code_analyzer_agent(request)`). Even so, 66 of 75 tasks
    delegated (V2_run1: 71). Five solvable tasks never did: `fastapi_14463`, `fastapi_14479`,
    `fastapi_14786`, `fastapi_14794`, `rich_3894`.
- **Variables against `vanilla_run1`: three.** Main prompt, analyzer prompt, and
  `max_output_tokens`. The prompt effects cannot be separated. The `max_output_tokens` effect can,
  because it acts mechanically through the overflow line.
- **Against the `0.17_run3` anchor:** architecture, both prompts, thinking 1024 → 2048, and
  `max_output_tokens` 8192 → 12288. Budgets are equal (60/80/7).
- **`context_util` is not comparable with V2_run1.** It is measured against 20,480 here and
  against 24,576 there. Raw token counts are quoted instead.
- **Measurement notes:**
  - `calls.delegate_report` stores the first 400 characters of each report. Rank-1
    `<FILE_PATH>` falls inside that window.
  - Sub-agent calls per delegation = budgeted sub-agent calls between the delegation call and its
    observation. On V2_run1 this gives 35 of 72 delegations over 10 calls; the V2_run1 debrief
    reported 36 of 71 with a per-task count. The tables below use the per-delegation count for both
    runs.

## 1. Headlines

| Metric | V2_run2 | V2_run1 (same 75) | Run3 (same 75) |
| --- | --- | --- | --- |
| Resolved | **18/75 (0.240); 18/42 solvable** | 22/75; 22/42 | 22/75; 22/42 |
| Patch rate / gold-hit rate | **0.65 / 0.61** | 0.79 / 0.72 | 0.88 / 0.76 |
| Submitted rate | **0.51** | 0.59 | 0.60 |
| Session timeouts | **38; 17 solvable** | 30 (+1); 13 (+1) | 28; 12 |
| Context-window errors (task-ending) | 0, but **11 inside the sub-agent** | 0, but 4 inside | 1 |
| Median tool calls / median agent time | 29 / **388 s** | 30 / 359 s | 29 / 345 s |
| Summed solve time | 6.90 h | 6.92 h | 6.72 h |
| Harness tool-count reconciliation | 75/75 | 75/75 | |

V2_run2 is the lowest of all six runs on the 75 shared tasks (the others resolve 20–22).

## 2. Solve funnel (42 solvable tasks)

| Stage | V2_run2 | Share | V2_run1 |
| --- | --- | --- | --- |
| Gold file surfaced in an observation | 39 | 93% | 41 |
| Gold file read | 39 | 93% | 40 |
| Source edit made | 28 | **67%** | 33 |
| Patch has a source change | 28 | 67% | 34 |
| Patch touches a gold file | 26 | 62% | 31 |
| Resolved | 18 | 43% | 22 |

- Localisation is unchanged: 93% read the gold file.
- **The read → edit drop doubled.** 12 tasks read the gold file and never edited (V2_run1: 8).
  14 solvable tasks never made an edit at all (V2_run1: 9; Run3 on the same 42: 5).

### Failure mode × termination (all 75)

| failure_mode | session_timeout | submitted | total |
| --- | --- | --- | --- |
| env_broken | 21 | 12 | 33 |
| no_patch | **12** | 1 | **13** |
| partial_files | 2 | 4 | 6 |
| resolved | 0 | 18 | 18 |
| right_file_wrong_fix | 3 | 1 | 4 |
| wrong_file | 0 | 1 | 1 |

- **No patch (13) is the largest solvable failure, up from 7.** Ten of the thirteen sit behind a
  delegation of 190 s or more, five of which ended in a sub-agent overflow:

| Task | Sub-agent calls | Delegation time | Delegation outcome | How it ended |
| --- | --- | --- | --- | --- |
| `fastapi_14616` | 34 | 364 s | **overflow** | timeout |
| `fastapi_9425` | 22 | 355 s | ok, rank 1 = gold | timeout |
| `rich_3180` | 14 | 294 s | ok | timeout |
| `rich_3935` | 18 | 275 s | ok | timeout |
| `rich_3934` | 12 | 267 s | ok | timeout |
| `rich_3938` | 33 | 267 s | **overflow** | timeout |
| `fastapi_14448` | 12 | 232 s | ok | timeout |
| `fastapi_5624` | 23 | 231 s | **overflow** | timeout |
| `fastapi_14419` | 23 | 216 s | **overflow** | timeout |
| `rich_3944` | 31 | 190 s | **overflow** | timeout |
| `fastapi_9753` | 9 | 78 s | ok, rank 1 = gold | timeout after 13 repro scripts, no edit |
| `fastapi_14306` | 18 | 72 s | ok | timeout |
| `fastapi_14492` | 7 | 50 s | ok, rank 1 wrong | submitted a docs-only patch |

- Partial (6), wrong fix (4) and wrong file (1) are within noise of V2_run1 (6 / 5 / 2).

### Failure mode by repo

| failure_mode | fastapi | httpx | requests | rich |
| --- | --- | --- | --- | --- |
| env_broken | 29 | 0 | 4 | 0 |
| no_patch | 8 | 0 | 0 | 5 |
| partial_files | 2 | 1 | 0 | 3 |
| resolved | **13** | 0 | 1 | 4 |
| right_file_wrong_fix | 3 | 0 | 0 | 1 |
| wrong_file | 1 | 0 | 0 | 0 |

- **All of the loss is in fastapi** (17 → 13), the repo the Pydantic/FastAPI primer was written
  for. Rich stays at 4/13.

## 3. The sub-agent: did the stronger cap bound it?

This was the question the V2_run1 debrief left for this run. **It did not. The sub-agent ran longer
under the stricter prompt.**

| | V2_run1 | V2_run2 |
| --- | --- | --- |
| Delegations (tasks) | 72 (71) | 66 (66) |
| Duration median / mean / max | 109 / 128 / 381 s | **120 / 140 / 365 s** |
| Sub-agent calls per delegation, median / p75 / max | 10 / 20 / 47 | **14 / 23 / 40** |
| Delegations over the 10-call cap | 35/72 (49%) | **44/66 (67%)** |
| Delegations that stopped by call 7 (the new bail-out rule) | 27 (38%) | **14 (21%)** |
| Delegations where the sub-agent called `get_status` | 2 | 7 |
| Sub-agent `read_file` / search calls | 378 / 528 | 443 / 572 |
| Sub-agent starting prompt (median tokens) | 1,057 | 1,803 |
| Failed delegations | 8 (4 overflow, 3 empty, 1 no observation) | **12 (11 overflow, 1 no observation), 18%** |
| Solvable tasks hit by a failure / resolved | 4 / 0 | 5 / 0 |
| Median duration, ok / overflowed delegations | 101 / 251 s | 96 / 267 s |

- **The "7 of 10" rule and the 80-line read limit did not bind.** The sub-agent did not count its
  calls: it checked `get_status` in 7 of 66 delegations. Smaller reads became more reads.
- **Across both V2 runs, 0 of 9 solvable tasks hit by a failed delegation resolved.** A failed
  delegation costs a median ~260 s, about 60% of the clock, and returns nothing.

### Overflow: caused by `max_output_tokens`, not by the prompt

- With 12,288 output tokens the overflow line is 20,480 prompt tokens. **All 11 overflowed
  sub-agents died with their last logged prompt between 19,442 and 20,477 tokens.**
- In V2_run1 (8,192 output, line at 24,576), **8 sub-agent contexts passed 20,480 and survived.**
  The 4 that died did so at 23.1–24.0k.
- The sub-agent's context is still never compacted: all 37 compactions were on the main agent.
- The prompt adds to the pressure: the primer raised the sub-agent's starting prompt by ~750
  tokens, and it made more calls. But the line moved by 4,096 tokens, which is what turned
  near-misses into failures.

### Cost (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Delegation time (share of agent time) | 60 s (24%) | **155 s (41%)** |
| Sub-agent tool calls (share of task calls) | 7.7 (27%) | **16.2 (46%)** |
| Main-agent tool calls | 14.2 | 17.9 |

Same shape as V2_run1 (63 s / 154 s; 7.2 / 16.2 calls).

### Report quality (first delegation, 37 solvable tasks)

| Report | Tasks | Resolved |
| --- | --- | --- |
| Rank-1 `<FILE_PATH>` is a gold file | 24 | 11 (46%) |
| Rank-1 wrong, missing, or delegation failed | 13 | 3 (23%) |

| Rank 1 is gold | Main agent patched rank 1 | V2_run2 | V2_run1 |
| --- | --- | --- | --- |
| yes | yes | **11/18** | 17/25 |
| yes | no | **0/6** | 1/3 |
| no | yes | 1/3 | 1/2 |
| no | no | 2/10 | 1/9 |

- **Six tasks got the right file and never patched it; none resolved.** Two examples:
  - `fastapi_9425`: the report was right, but it arrived after 355 s.
  - `fastapi_9753`: the report was right after 78 s. The main agent then ran 13 reproduction
    scripts in a row (calls 12–24) and timed out without an edit.
- XML compliance: 50 of 66 reports carry `<ANALYSIS_REPORT>` (the other 16 include the 12
  failures). No report said `<NO_FINDINGS>`, so Branch B of the main prompt never triggered.
- Wrong rank-1 files:
  - Same as V2_run1: `rich_3935` (`padding.py` vs `table.py`) and `requests_6644` (`models.py` vs
    `adapters.py`; it resolved anyway).
  - New: `fastapi_14492` (`docs/en/docs/index.md` vs `docs_src/metadata/tutorial001_1_py39.py`)
    and `fastapi_14487` (the wrong `docs_src` tutorial).
  - New but resolved anyway: `fastapi_14077` (`pyproject.toml`) and `fastapi_14851`
    (`applications.py` vs `routing.py`).
  - The new analyzer prompt dropped V2_run1's "in the `src/` or package directory". With one or
    two tasks per case, the cause cannot be established.
- **The main agent still re-explores:** 751 of its 1,187 calls after the report were exploration,
  about 3.9 searches and 7.5 reads per task (V2_run1: 4.0 / 7.0). "Do not waste turns
  re-searching" is ignored in both runs.

## 4. Budget use (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Agent time (time util) | 205 s (0.49) | 355 s (0.85) |
| Tool calls, both agents (tool util) | 21.9 (0.36) | 34.1 (0.57) |
| Main-agent LLM turns (turn util) | 17.1 (0.21) | 19.5 (0.24) |
| First source edit | call 13.4, 138 s | call 23.3, 215 s |
| Source edits / verified after edit | 1.7 / 89% | 1.5 / **21%** |
| Compactions (main) | 0.2 | 0.5 |
| Max prompt tokens, any agent | 13,718 | 16,672 |
| Harness overhead | 3 s | 17 s |

### Resolve rate by first-edit call

| First edit at call | 1–10 | 11–15 | 16–20 | 21–30 | 31–60 | never |
| --- | --- | --- | --- | --- | --- | --- |
| Tasks | 10 | 5 | 6 | 3 | 4 | **14** |
| Resolve rate | 90% | 40% | 50% | 67% | 25% | 7% |

- Fast edits still resolve (9 of 10 by call 10). The difference from V2_run1 is the "never" bucket:
  14 tasks against 9.
- The median first edit moved from call 17.5 to call 19, though the prompt now demands an edit
  "before Call 20" and "immediately" once the location is known.

### Reproduction before the edit

The new prompt puts a long reproduction-script template ahead of the protocol steps and routes
low-confidence reports to "write a repro first" (Branch B).

| Run (same 42 solvable) | Main-agent repro runs before the first edit, per task | Tasks with ≥ 5 | In no-patch tasks |
| --- | --- | --- | --- |
| `0.17_run1` | 3.3 | 12 | 5.5 |
| `0.17_run3` | 3.0 | 11 | 8.6 |
| `vanilla_run1` | **1.8** | **3** | 3.7 |
| `vanilla_run2` | 2.6 | 8 | 4.2 |

- V2_run1's short prompt had cut pre-edit reproduction roughly in half against V1. V2_run2 brings
  most of it back. `fastapi_9753` is the clearest loss to it.
- The prompt changed in many places at once, so this is a likely mechanism, not an isolated one.

## 5. Context and time

**Context:**
- The main agent compacts rarely, as in V2_run1: 15 compactions over 42 solvable tasks.
- The doubled prompt raised the main agent's starting prompt from 3,603 to 4,847 tokens (median).
- **The main agent came close to its own overflow.** Its peak was 19,099 tokens, and 6 tasks went
  above 18k, within 1.4k of the 20,480 line. None crossed it.
- Edit before the first compaction: 17/38 resolved, against 1/4 when compaction came first
  (V2_run1 with the same query: 21/38 and 1/4). As in V2_run1, this split mostly separates fast
  tasks from slow ones.

**Time:**

| | V2_run2 | V2_run1 |
| --- | --- | --- |
| Median / mean / p99 seconds between calls (both agents, excl. delegation call) | 4.1 / 9.5 / 63 | 4.3 / 10.2 / 63 |
| Slow-turn seconds (> 40 s) per task | 73 | 73 |
| Slow-turn seconds per unresolved / resolved task | 100 / 36 | 117 / 34 |

- **Generation speed is unchanged** (thinking 2048 in both). The extra timeouts come from
  delegations and pre-edit reproduction, not from slower turns.
- **10 of 17 solvable timeouts had a delegation of ≥ 160 s** (V2_run1: 9 of 13).
- Timed-out sessions took **4.51 of 6.90 h (65%)** of eval time, up from 3.57 of 6.92 h (52%).
- Scaled to 129 tasks, 6.90 h projects to **~11.9 h**, the same 12-hour-cap risk as V2_run1 and
  Run3.

## 6. Tool use and errors

- 2,421 tool calls (both agents); 280 non-ok (11.6%). Misuse is 1.4% (V2_run1: 0.8%).

| Outcome | code_analyzer_agent | edit_file | read_file | run_command | write_file | total |
| --- | --- | --- | --- | --- | --- | --- |
| ok | 54 | 128 | 954 | 1004 | 1 | 2141 |
| search_no_match | | | | 155 | | 155 |
| python_error | | | | 49 | | 49 |
| missing / malformed args | | **30** | | | | 30 |
| edit_no_match / edit_failed | | 15 | | | | 15 |
| error_other (sub-agent context overflow) | **11** | | | | | 11 |
| command_failed / not found | | | | 7 | | 7 |
| read_failed | | | 6 | | | 6 |
| test_failed / timeout | | | | 5 | | 5 |
| budget_exhausted | | 1 | | | | 1 |
| no_observation | 1 | | | | | 1 |

- **`edit_file` argument corruption is back, but only in env-broken tasks.**
  - All 30 rejected calls are in 4 env-broken fastapi tasks: `fastapi_14605` (13; it also had 5 in
    V2_run1), `fastapi_14262` (9), `fastapi_14609` (6), `fastapi_13207` (2).
  - The pattern is the known one: an annotated parameter
    (`override_mode: Union[Literal[...]]`) splits at `: ` into stray argument keys.
  - On solvable tasks: 0 rejected of 89 edit calls (V2_run1: 2 of 79), but 9 `edit_no_match` /
    `edit_failed` (V2_run1: 1).
  - So V2_run1's near-zero rejection rate was task mix, not a fix. Run C's rule (signature or
    annotated-parameter changes go through the Python fallback) targets exactly this pattern.
- **`read_file`: 6 failures.** Four are the argument merge (`utils.py`,start_line:151`) in
  `fastapi_13207`, and two have `start_line` greater than `end_line`.
- **`write_file`**: no blocked `/tmp` writes this time (V2_run1: 3), because the template writes
  repro scripts through heredocs. `requests_6592` (env-broken) wrote `tests/test_status_codes.py`,
  which the harness resets before scoring.
- **`command_failed` fell from 19 to 6**, 17 → 4 inside the sub-agent. That fits the exit-code
  table, but `search_no_match` did not fall (147 → 155). This is a small gain at most.

### Calls by phase (budgeted calls, both agents)

| Phase | Resolved | Not resolved |
| --- | --- | --- |
| explore | 72.3% | **78.8%** |
| verify | 16.8% | 13.3% |
| edit | 7.9% | 6.8% |
| review | 3.0% | 1.0% |

- The same profile as V2_run1 (71.9 / 78.8% explore): the sub-agent explores, then the main agent
  explores again.

## 7. Against the parents

### Against `vanilla_run1` (the direct parent; 75 shared tasks)

| Group | n | V2_run1 | V2_run2 | Both | Gained | Lost | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 75 | 0.293 | 0.240 | 18 | 0 | **4** | 0.125 |
| fastapi | 56 | 0.304 | 0.232 | 13 | 0 | 4 | 0.125 |
| rich | 13 | 0.308 | 0.308 | 4 | 0 | 0 | 1.000 |

| Task | V2_run1 | V2_run2 | Mechanism |
| --- | --- | --- | --- |
| `fastapi_9425` | 22 sub-agent calls in 188 s, edit at call 28, resolved | Same report file, 22 sub-agent calls in **355 s**; 65 s left, no edit | Slow delegation |
| `fastapi_5624` | 5 sub-agent calls in 78 s, edit at call 8, resolved | **Sub-agent overflow** after 231 s and 23 calls; main agent re-explored and ran 5 repros, no edit | `max_output_tokens` |
| `fastapi_9753` | Report in 117 s, edit at call 20, resolved | Right report in 78 s, then **13 repro scripts** and no edit | Repro before edit |
| `fastapi_14492` | Report named `docs_src/metadata/tutorial001_1_py39.py`, resolved in 52 s | Report named `docs/en/docs/index.md`; main agent edited 12 translated `index.md` files and submitted a docs-only patch | Localisation |

- Mode shift: no_patch +6, right_file_wrong_fix −1, wrong_file −1.
- p = 0.125 does not reach significance on its own. But all four flips go the same way, none is
  offset by a gain, and each has a traced mechanism tied to something this run changed.

### Against `0.17_run3` (anchor) and `0.17_run1`

- **Against `0.17_run3`: 0 gained, 4 lost** (`fastapi_14492`, `fastapi_5624`, `fastapi_14419`,
  `fastapi_9425`). `fastapi_14419` was lost in V2_run1 too, to an empty report; here the
  sub-agent overflowed on it.
- **Against `0.17_run1`: identical to the V2_run1 comparison**, because V2_run1 and `0.17_run1`
  resolve the same 22 tasks.
- V2_run2 resolves no task that V2_run1, `0.17_run1` or the anchor missed. The primer and the
  rewritten prompts unlocked nothing new.

## 8. Did the V2_run2 changes work?

| V2_run2 change | Intended effect | Observed | Verdict |
| --- | --- | --- | --- |
| Analyzer "stop at 7 of 10" + ≤ 80-line reads | Bounded delegation | Median 10 → 14 calls; over-cap 49% → 67%; reads +17% | **Failed: prompt caps do not bind** |
| `max_output_tokens` 8192 → 12288 | Room for longer outputs | Sub-agent overflows 4 → 11, all at the 20,480 line; main peak within 1.4k of it | **Harmful** |
| Pydantic/FastAPI primer (both prompts) | Better fastapi fixes | fastapi 17 → 13, 0 gained; +750 tokens on every sub-agent turn | **No gain** |
| Reproduction-script template + Branch B | Reliable verification | Repro runs before the first edit 1.8 → 2.6 per task; `fastapi_9753` lost to it; Branch B never triggered | **Harmful direction**, not isolated |
| "Edit mandate", edit before call 20 | Earlier edits | Median first edit 17.5 → 19; never edited 9 → 14 | Ignored |
| Exit-code table | Fewer wasted calls on non-zero exits | `command_failed` 19 → 6; `search_no_match` unchanged | Small gain at most |
| Outdated-workspace-tests policy | Don't revert correct fixes | 8 test runs in the whole run | Not measurable |
| "Do not waste turns re-searching" (kept) | Main agent goes straight to the edit | 3.9 searches and 7.5 reads per task after the report | Ignored (again) |
| Budget stated correctly; tool named correctly | Fix V2_run1 bugs | No budget-mismatch submits | **Works** |

## Bottom line

1. **V2_run2 is the weakest run on the shared 75 tasks:** 18/75, 0 gained and 4 lost against both
   V2_run1 and the Run3 anchor. That matches the direction of its 0.12 LB result. All four losses
   are fastapi no-patch tasks with a traced cause.
2. **The answer to the V2_run1 debrief's question is no.** A stricter prompt cap made the analyzer
   run longer (median 14 calls, 67% of delegations over the cap). Across two runs and two prompt
   designs, **no prompt-only cap bounds a sub-agent.** The bundle has no config field that can.
3. **`max_output_tokens` 12288 nearly tripled sub-agent overflows** (4 → 11, 18% of delegations),
   all exactly at the 20,480-token line. In both V2 runs, 0 of 9 solvable tasks hit by a failed
   delegation resolved. Keep the main agent at ≤ 8192 and sub-agents at 4096.
4. **Doubling the prompt bought nothing and moved work ahead of the edit.** Pre-edit
   reproduction rose, and never-edited tasks went from 9 to 14. The domain primer gained no
   fastapi task.
5. **The analyzer-first design is now measured twice: ±0 and −4 against the anchor**, at the same
   ~11.9 h projected eval time. It does not pay for its share of the clock.

---

## Next steps

This debrief completes the analysis of every archived quality run. The plan below consolidates the
Run3 and V2_run1 debriefs and adds what V2_run2 settles.

### 1. Decisions this run settles

| Decision | Evidence | Applies to |
| --- | --- | --- |
| **Close the analyzer-first line.** No future bundle carries `code_analyzer_agent`. | V2_run1 ±0, V2_run2 −4 against the anchor; no task gained in either; a prompt cap failed twice | All runs |
| **Do not run `submission_vanilla_run3`.** | Its `prompts/analyzer.md` (4,975 chars) is essentially V2_run2's analyzer prompt, plus two prompt-capped sub-agents on one clock | Already advised by the V2_run1 debrief; now confirmed |
| **`max_output_tokens`: 8192 for the main agent, 4096 for any sub-agent.** | 11/11 overflows at the 20,480 line; 8 V2_run1 sub-agents survived above it at 8192 | Runs C and V |
| **No domain primers or templates in the main prompt.** | No fastapi gain; +1.2k starting tokens; repro-before-edit up | Run C prompt already has none: keep it that way |
| **Any sub-agent needs a hard kill rule, decided before the run.** | Prompt caps ignored in 49% and 67% of delegations | Run V |

### 2. Experiment queue (all on 129 tasks, 7 minutes, 60 / 80 / 300 s)

| Order | Run | Parent | Single change | Defined in | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | **C: `0.17_run4`** | `0.17_run3` | `prompts/system.md` cleanup + delete the two unused analyzer files | Run3 debrief, "Next steps" | Not run; the bundle is fully specified |
| 2 | **V: `vanilla_run4`** | `0.17_run4` | Add `code_verifier_agent` + one verification step | V2_run1 debrief, "Next steps"; amended below | Waits for Run C |
| 3 | After Run C: thinking 1024 vs 2048 | `0.17_run4` | `configs/sampling.yaml` only | Run3 debrief, "After Run C" | Waits for Run C |
| 4 | After Run C: fixed edit strategy (always the Python fallback) | `0.17_run4` | `prompts/system.md`, edit section only | Run3 debrief, "After Run C" | Waits for Run C |

- **Run C goes first, unchanged.** Nothing in V2_run2 changes it. V2_run2 adds one piece of
  evidence for Run C's annotated-parameter rule: the 30 rejected edits here are that exact pattern.
- **Runs 3 and 4 do not depend on Run V.** If Run C passes its gate, they can run in either order
  alongside Run V. Each is one variable against Run C.
- The open problem after these runs is still the wrong fix in the right file. Plan the skill /
  LoRA family for it separately, as the Run3 debrief says.

### 3. Amendments to Run V from this debrief

The verifier was the one V2 component worth testing, because it targets regressions and import
errors, not localisation. V2_run2 shows that a prompt-capped sub-agent will wander if it can, so
Run V should remove the means to wander rather than ask it not to.

| Amendment | Evidence | Change |
| --- | --- | --- |
| **Drop `read_file` from the verifier's tools** | Its five checks (`git diff`, imports, repro, pytest, the `/tmp/base` pytest) need only `run_command`. In V2_run2 the analyzer's extra calls were mostly reads (378 → 443) | `sub_agents/code_verifier.yaml`; remove the `read_file` line from `prompts/verifier.md`'s tool list |
| Keep verifier `max_output_tokens` 4096 | Overflow line at 28,672. A ~1.6k-token prompt plus ≤ 6 outputs of ≤ 5,000 chars stays near 10k | Unchanged from `vanilla_run3` |
| Report delegation p90, not just the median | In both V2 runs the cost sat in the tail: delegations ≥ 160 s were behind 9/13 and 10/17 solvable timeouts | Analysis only |
| Tighter kill rule | See below | Decision rule |

This stays a single variable against Run C: "add a verifier", with its tool list fixed before
the run.

**Revised decision rule for Run V** (replaces the V2_run1 debrief's kill line, keeps its adopt line):
- **Kill the V2 sub-agent line** if any of the following holds:
  - the verifier's median exceeds 10 tool calls or 120 s;
  - more than 25% of verifier delegations exceed 10 calls;
  - verifier delegation p90 exceeds 180 s;
  - more than 2 verifier delegations overflow or return empty.
- **Adopt Run V** if the regression and import targets are met, the time stays within its limits,
  and paired flips against Run C are net ≥ 0.
- A net change within ±4 is noise.
- Run `Experiment("vanilla_run4").audit()` before zipping; it must come back clean.

### Bundle file: `sub_agents/code_verifier.yaml` (Run V)

```yaml
name: code_verifier_agent
description: Runs the reproduction script and the existing tests against the current patch and reports what failed.
model: gemma-4-31b-it-qat-w4a16-ct
adapter: null
instruction: !include '../prompts/verifier.md'
tools:
- run_command
- get_status
generate_content_config: !include '../configs/verifier_sampling.yaml'
```

### Bundle file: `prompts/verifier.md` (Run V)

Copy from `submission_logs/submission_vanilla_run3/prompts/verifier.md` and delete one line in
`# AVAILABLE TOOLS`:

```markdown
- `read_file(filepath, start_line, end_line)`: Counts towards budget. Line-bounded reader.
```

No other line in the prompt refers to `read_file`. Everything else in Run V (`agent.yaml`,
`prompts/system.md`, `configs/verifier_sampling.yaml`) stays as the V2_run1 debrief specifies.
