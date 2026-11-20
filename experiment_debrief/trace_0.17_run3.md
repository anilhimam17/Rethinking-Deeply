# Trace 0.17 Run-3

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `0.17_run3` | `0.17_run1` | 129 (87 solvable); 75 shared with parent | <ul><li>Prompt: Run1 + Claude mod (STATE line, "bug always exists", edit by call 14, completeness pass, hard stop at call 35)</li><li>Thinking: 1024 (parent 2048)</li><li>Max output: 8192</li><li>**Enforced:** 60 calls / 80 turns / 7 min / 300 s per command</li></ul> | 0.13 | 0.279 (36/129); **0.414 solvable (36/87)**; 22/75 on the shared subset |

Numbers come from `notebooks/experiment_analyzer.ipynb` run on `EXPERIMENT = "0.17_run3"`,
`PARENT = "0.17_run1"`, plus trace queries on `Experiment("0.17_run3")` noted inline.
"Solvable" excludes the 42 env-broken tasks: 34 fastapi missing `inline_snapshot`/`dirty_equals`,
and 8 requests with mass collection errors.

---

## 0. Integrity: five variables changed, not four

- **The audit flags only bundle hygiene:**
  - `prompts/analyzer.md` and `sub_agents/code_analyzer.yaml` (`{}`) are unused.
  - Enforced and archived limits agree: 60 / 80 / 7 min.
- **`config_diff` against Run1 reports four knobs:**
  - `max_tool_calls` 50 → 60
  - `max_turns` 75 → 80
  - prompt 6,030 → 8,480 chars
  - `thinking_budget` 2048 → 1024
- **It misses the fifth: session time 8 → 7 minutes.** Run1's archived config says 7, but its
  traces enforced 8 (see the Run1 debrief). Run3 against Run1 therefore changes prompt, thinking,
  call cap, turn cap and time together. No single one of them can be credited or blamed.
- **`0.17_run2` is the cleaner reference for the prompt.** It has the Run1 prompt with the same
  thinking (1024) and budgets (60/80/7) on the same 129 tasks. The only other difference is
  `max_output_tokens` 16384 vs 8192, which only affects context-window errors. Run2 → Run3 is
  therefore close to a prompt-only comparison (section 7).

## 1. Headlines

| Metric | Run3 (129) | Run1 (75) |
| --- | --- | --- |
| Resolved | 36/129 (0.279); 36/87 solvable (0.414) | 22/75; 22/42 solvable (0.524) |
| Patch rate / gold-hit rate | 0.90 / 0.80 | 0.84 / 0.75 |
| Submitted rate | **0.62** | 0.77 |
| Session timeouts (+ ended without submit) | **45 (+5)**; 26 (+5) solvable | 16; 9 solvable |
| Context-window errors | 1 (`rich_3944`) | 0 |
| Median tool calls / median agent time | 28 / 346 s | 28 / 342 s |
| Summed solve time | **11.74 h, 98% of the 12 h cap** | 6.94 h |
| Harness tool-count reconciliation | 129/129 | 75/75 |

The solvable rates are not comparable across the two columns. Run3's 129-task set adds 45 solvable
tasks, 35 of them `rich`, and those are harder than the 75-task subset. On the shared 75 tasks both
runs resolve 22.

## 2. Solve funnel (87 solvable tasks)

| Stage | Tasks | Share | Run1 share |
| --- | --- | --- | --- |
| Gold file surfaced in an observation | 82 | 94% | 95% |
| Gold file read | 81 | 93% | 88% |
| Source edit made | 79 | 91% | 83% |
| Patch has a source change | 78 | 90% | 83% |
| Patch touches a gold file | 70 | 80% | 69% |
| Resolved | 36 | **41%** | 52% |

- Localisation is even better than in Run1: 93% read the gold file, and 80% put a patch on it.
- The loss is concentrated in one step: **70 patches touch a gold file, 36 resolve.** Run3 reaches
  the right code and then writes the wrong or an incomplete fix.

### Failure mode × termination (all 129)

| failure_mode | context_window | ended_no_submit | session_timeout | submitted | total |
| --- | --- | --- | --- | --- | --- |
| env_broken | 0 | 0 | 19 | 23 | 42 |
| no_patch | 1 | 0 | 8 | 0 | 9 |
| partial_files | 0 | 0 | 4 | 5 | 9 |
| resolved | 0 | 5 | 0 | 31 | 36 |
| right_file_import_error | 0 | 0 | 1 | 0 | 1 |
| right_file_wrong_fix | 0 | 0 | 9 | 16 | **25** |
| wrong_file | 0 | 0 | 4 | 3 | 7 |

- **No empty submissions.** All 9 no-patch tasks ran out of time (8) or context (1). None
  submitted an empty diff; Run1 had 3. The "THE BUG ALWAYS EXISTS / never submit an empty diff"
  rule did its job.
- **`ended_no_submit` (5) is a timeout in disguise.** All five ended at 402–425 s with no submit
  and no harness error, and all five resolved because the harness scores the working tree.
  Counting them, **31 of 87 solvable sessions (36%) hit the clock.**
- **Right file, wrong fix is now the largest bucket: 25 tasks (29% of solvable).**
  - Repo split: 14 rich, 7 fastapi, 4 requests.
  - These are mostly single-file golds (1.08 gold files on average). The agent edited the right
    file, and 80% of them verified after editing.
  - **The patch is too small:** median 8 changed lines against 15 in the gold patch. For resolved
    tasks the two match (4 vs 4.5).
  - 16 of 25 fail only on the new hidden tests (the fix is incomplete or wrong); 7 also break an
    existing test.
  - The completeness pass in the prompt did not close this gap (section 8).
- **Partial files (9)** are mostly large multi-file golds: median 81 gold lines against 9 written.
  Examples are `rich_3930` (26-file unicode regeneration) and `fastapi_15800` (8 files).

### Failure mode by repo

| failure_mode | fastapi | httpx | requests | rich |
| --- | --- | --- | --- | --- |
| env_broken | 34 | 0 | 8 | 0 |
| no_patch | 2 | 0 | 0 | 7 |
| partial_files | 3 | 0 | 0 | 6 |
| resolved | 18 | 0 | 1 | 17 |
| right_file_import_error | 0 | 1 | 0 | 0 |
| right_file_wrong_fix | 7 | 0 | 4 | 14 |
| wrong_file | 3 | 0 | 0 | 4 |

- Solvable resolve rate: fastapi 18/33 (55%), rich 17/48 (35%), requests 1/5, httpx 0/1.
- Rich carries most of the losses: 14 wrong fixes, 7 no-patch, 6 partial.

## 3. Budget use (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Agent time (time util) | 245 s (0.58) | 342 s (0.81) |
| Tool calls (tool util) | 26.8 (0.45) | 32.4 (0.54) |
| LLM turns (turn util) | 29.7 (0.37) | 34.3 (0.43) |
| First source edit | call 15.5, 140 s | call 20, 205 s |
| Source edits / verified after edit | 2.0 / 86% | 2.6 / 63% |
| Compactions | 1.1 | 1.5 |
| Max prompt tokens (context util) | 14,216 (0.68) | 14,819 (0.70) |
| Harness overhead | 5 s | 24 s |

- Tool utilisation stays near 50% while time utilisation reaches 81%. **The 60-call cap is never
  the binding limit; the 7-minute clock is.**
  - Calls are 9.4 s apart on average, so 420 s holds roughly 45 calls.
  - Only 10 tasks went past 50 calls.

### Resolve rate by first-edit call

| First edit at call | 1–10 | 11–15 | 16–20 | 21–30 | 31–60 | never |
| --- | --- | --- | --- | --- | --- | --- |
| Tasks | 27 | 17 | 10 | 14 | 11 | 8 |
| Resolve rate | 63% | 53% | 20% | 36% | 27% | 0% |

- 44/87 (51%) edited by call 15, against 48% in Run1. The "edit on or before Call 14" rule did not
  move the timing.
- Early edits are also less decisive than in Run1 (63% vs 87% for calls 1–10). That fits a harder
  task mix in which the first edit is more often the wrong edit.

## 4. Context compaction

- The task starts at a median **4,395 prompt tokens**, 535 more than Run1 (3,860), because the
  prompt is 2.4k chars longer. That leaves about 9.9k tokens before the ~14,336 compaction
  threshold, or roughly one `read_file` (median 608 tokens) less.
- In resolved tasks the first compaction lands at a median 177 s (Run1: 185–230 s).

**Resolve rate by number of compactions:**

| Compactions | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| Resolved | 10/15 | 18/41 | 4/22 | 4/9 |

With 0–1 compactions 28/56 (50%) resolve; with 2 or more, 8/31 (26%).

**Timing:**

| Ordering | Resolved | Run1 |
| --- | --- | --- |
| First edit before the first compaction (or none) | 25/45 (56%) | 17/20 (85%) |
| First compaction before the first edit | 11/42 (26%) | 5/22 (23%) |
| Second compaction before the first edit | 4/14 | 1/11 |

**Within a call-count band:**

| Tool calls | 1 compaction resolved | 2 compactions resolved |
| --- | --- | --- |
| 21–30 | 47% (17) | 40% (5) |
| 31–40 | 57% (7) | 14% (7) |
| 41–60 | 0% (2) | 26% (19) |

- The direction holds, but the gap is much smaller than in Run1. Editing before compaction no
  longer guarantees a resolve, because the failures have moved to wrong fixes in the right file
  (section 2).
- **The STATE line did not carry localisation across compactions in a measurable way.**
  - Tasks that wrote one resolve 31/58; tasks that did not resolve 5/29. That is selection: an
    agent writes STATE once it has found the bug.
  - The median task wrote **one** STATE line, though the prompt asked for one after every edit.
  - With the STATE line in place, the compaction-first group resolves 26%, about Run1's 23%.

## 5. Time: fewer slow turns, more timeouts

| | Run3 | Run1 |
| --- | --- | --- |
| Median / mean / p90 / p99 seconds between calls (solvable) | 4.6 / 9.4 / 28 / 46 | 4.5 / 10.5 / 29 / 68 |
| Slow turns (> 40 s) per unresolved task | 0.6 (33 s) | 2.5 (147 s) |
| Slow-turn seconds per solvable timeout (median) | **45 s** | 155–346 s |
| Tool calls per solvable timeout (median) | 34 | 33 |
| Session clock | 420 s | 480 s |

- **Thinking 1024 removed the long generation turns.** p99 fell from 68 s to 46 s, and slow-turn
  time per unresolved task from 147 s to 33 s.
- **Timeouts did not fall, because the session lost a minute at the same time.**
  - Timed-out tasks make the same number of calls in both runs (median 33–34).
  - Run1 spent its extra time in long thinking turns. Run3 spends about the same per call
    (12 s on average) with 60 s less clock.
  - Hard tasks still take ~34 calls whatever the prompt says. At about 12 s per call that does not
    fit in 7 minutes.
  - The longer process in the prompt (five phases through call 32) and the higher call cap do
    nothing to cut that number.
- **The "HARD STOP at Call 35" was ignored.** 27 solvable tasks went past 35 calls, and only 12 of
  them submitted.
- **The clock check was barely used.** `get_status`, which the prompt makes the clock check, was
  called in 10 of 87 tasks.
- **Timeouts eat the 12-hour cap.**
  - The 50 timed-out sessions (incl. env-broken) took **6.1 of 11.74 h (52%)**.
  - Timeout sessions also carry 42 s of harness overhead each, against 3.6 s for a submitted one.

## 6. Tool use and errors

- 3,989 tool calls; 547 non-ok (13.7%).
- Real misuse is 3.5% overall but concentrated in two tools:

| Outcome | edit_file | read_file | run_command | write_file | total |
| --- | --- | --- | --- | --- | --- |
| ok | 273 | 1310 | 1858 | 1 | 3442 |
| search_no_match | | | 231 | | 231 |
| python_error | | | 116 | | 116 |
| missing_args | 52 | 1 | | 5 | 58 |
| malformed_args | 56 | | | | 56 |
| read_failed | | 22 | | | 22 |
| edit_no_match | 20 | | | | 20 |
| test_failed | | | 15 | | 15 |
| command_failed / not_found | | | 14 | | 14 |
| timeout | | | 8 | | 8 |
| write_blocked | | | | 4 | 4 |
| edit_failed | 3 | | | | 3 |

- **`edit_file` misuse doubled: 32% of calls (Run1: 19%).**
  - 114 calls in 28 tasks were rejected before running, 95% of them `edit_file`.
  - On solvable tasks the rejected share rose from 13.3% to **28.5%**, and edit calls per task from
    2.5 to 3.1. `edit_no_match` went from 4 to 13.
  - The corruption is the same as in Run1: a `: ` inside `old_string` splits the JSON into a stray
    key. Example: `{'old_string': '    override_mode: Union[Literal["validation"], None] = (\n        None', 'override_mode': 'Union[Literal["serialization"'}`.
  - The new instruction "Split a large change into several small `edit_file` calls" produced more
    `edit_file` calls on exactly the code (annotated signatures) that breaks them.
  - "If it fails once, switch to Python fallback" is followed **late**:
    - 22 of 26 tasks eventually used the fallback, but only after runs of up to **11 consecutive
      rejections** (`fastapi_14986`).
    - Four more tasks had runs of 8 (`fastapi_13713`, `rich_4070`, `fastapi_9555`, `rich_3454`).
- **`read_file`: 22 failures, 19 of them the Run1 argument merge.** The line range ends up inside
  the path (`fastapi/params.py`,start_line:766,end_line:800`). The rate fell from 4.9% to 1.7% of
  reads with no prompt change aimed at it, so it is probably noise or thinking-related.
- **`write_file`: 9 of 10 calls failed.**
  - 4 were `write_file('/tmp/repro.py')`, blocked as path traversal. Rule 6 still says "write
    temporary files ONLY to `/tmp/`".
  - 5 were calls missing `filepath` (3 in `fastapi_12942`).
- **`python_error` (116)** is all repro scripts during verification, as in Run1: mostly failing
  assertions and type or attribute errors from probing the bug. It is not a code-generation
  weakness.
- **Grep exit code 1 is unchanged.** The new heuristic ("exit code 1 means no matches") left the
  no-match rate where it was: 19% of searches against 21% in Run1. The agent was not misreading
  them before either.

### Calls by phase (budgeted calls)

| Phase | Resolved | Not resolved | Run1 resolved / not |
| --- | --- | --- | --- |
| explore | 67.9% | 69.4% | 61.5% / 70.1% |
| verify | 20.7% | 18.7% | 27.0% / 18.2% |
| edit | 8.0% | 9.6% | 7.6% / 9.5% |
| review | 3.3% | 2.1% | 3.7% / 2.1% |

- Resolved tasks now explore as much as unresolved ones (68% vs 69%) and verify less than Run1's
  resolved tasks did (21% vs 27%).
- The completeness pass shows up as more exploring (sibling searches), not as more review or
  verification.

## 7. Against the parents

### Against `0.17_run1` (75 shared tasks)

| Group | n | Run1 | Run3 | Both | Gained | Lost | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 75 | 0.293 | 0.293 | 21 | 1 | 1 | 1.000 |
| fastapi | 56 | 0.304 | 0.304 | 16 | 1 | 1 | 1.000 |
| rich | 13 | 0.308 | 0.308 | 4 | 0 | 0 | 1.000 |

| Task | Run1 | Run3 |
| --- | --- | --- |
| `fastapi_14419` gained | no_patch, session_timeout | resolved, submitted |
| `fastapi_9753` lost | resolved | wrong_file, submitted |

- `fastapi_9753` was lost to the wrong file: the gold is `fastapi/dependencies/models.py`, but
  the agent edited `fastapi/dependencies/utils.py` and `fastapi/openapi/utils.py`. It made ten
  `edit_file` calls (one no-match) and three failing repro scripts.
- Mode shift: partial_files −2, no_patch −1, right_file_wrong_fix +2, right_file_import_error +1.
- **No difference on the shared tasks.** Yet the LB went from 0.17 to 0.13. Local data cannot
  explain the 0.04 drop. The LB task count is unknown, and five variables changed at once.

### Against `0.17_run2` (129 tasks, nearly prompt-only)

| Group | n | Run2 | Run3 | Gained | Lost | Net | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 129 | 0.264 | 0.279 | 5 | 3 | +2 | 0.727 |
| fastapi | 67 | 0.239 | 0.269 | 2 | 0 | +2 | 0.500 |
| rich | 48 | 0.354 | 0.354 | 3 | 3 | 0 | 1.000 |

- **Gained:** `fastapi_15589`, `fastapi_14419`, `rich_4079`, `rich_4075`, `rich_3676`.
- **Lost:** `rich_4070`, `rich_3278` and `rich_3063`. The last two were lost to session timeouts.

| | Run2 | Run3 |
| --- | --- | --- |
| no_patch | 12 | 9 |
| partial_files | 11 | 9 |
| right_file_wrong_fix | 22 | 25 |
| Solvable timeouts (+ ended without submit) | 20 (+3) | 26 (+5) |
| Context errors | 3 | 1 |
| Summed solve time | 10.75 h | 11.74 h |

- The Run3 prompt turns some no-patch and partial tasks into wrong fixes in the right file.
- It also adds about six timeouts and an hour of eval time, for a net +2 that is not significant.
- **8 of 87 solvable tasks flipped between two nearly prompt-only runs.** That is the best estimate
  so far of how much one run differs from another.

## 8. Did the Run3 prompt additions work?

| Run3 addition | Intended effect | Observed | Verdict |
| --- | --- | --- | --- |
| Rule 4: the bug always exists, never submit an empty diff | No empty submissions | 0 empty submissions (Run1: 3) | **Keep** |
| Rule 3 / timeline: edit on or before Call 14 | Earlier first edit | 51% edit by call 15 (Run1: 48%); median first edit call 15 | No effect |
| Rule 7: STATE line | Survive compaction | Median one STATE line per task; compaction-first resolve rate 26% (Run1: 23%) | No measurable effect; costs ~535 prompt tokens per call with the rest of the additions |
| Step 3: completeness pass | Fewer partial / incomplete fixes | Partial −2, wrong fix +3 vs Run2; wrong-fix patches still half the gold size | No effect on completeness; adds calls |
| Hard stop at Call 35 + `get_status` once | Fewer timeouts | 27 tasks past call 35, 12 submitted; `get_status` in 10/87 tasks; timeouts 20 → 26 vs Run2 | Ignored |
| "Split a large change into several small `edit_file` calls" | Fewer failed edits | Rejected edit share 13% → 28.5%, runs of up to 11 rejections | **Harmful, remove** |
| Grep exit code 1 / exit 124 heuristics | Fewer wasted retries | No-match rate 19% (Run1: 21%) | Neutral, harmless |
| Thinking 1024 (config) | Less time in long turns | Slow-turn time per task 91 s → 22 s (shared tasks) | Works on time; no resolve gain |
| 60 calls / 80 turns (config) | More room | Clock binds first (~45 calls in 7 min); 10 tasks past 50 calls, 3 resolved | Unused headroom |

## Bottom line

1. **On the shared tasks Run3 equals Run1 (22/75, +1 −1), and against Run2 it is +2 and not
   significant.** The 0.13 LB result is not explained by anything local.
2. **The bottleneck has moved from finding the code to fixing it.**
   - 93% of solvable tasks read the gold file, and 80% patch it, but only 41% resolve.
   - Right-file-wrong-fix is now the largest failure mode (25 tasks).
   - Those patches are about half the size of the gold fix. Asking for a completeness pass in the
     prompt did not change that.
3. **One addition clearly worked: "never submit an empty diff"** (3 → 0 empty submissions). The
   others had no measurable effect, were ignored, or were harmful. "Split large edits" doubled
   `edit_file` rejections.
4. **Thinking 1024 fixed the slow turns but not the timeouts.**
   - 31 of 87 solvable sessions still hit the clock.
   - Hard tasks take ~34 calls in both runs. At ~12 s per call they do not fit in 7 minutes,
     however short the thinking.
   - Timeouts take 52% of eval time.
5. **The 129-task run used 11.74 h of the 12 h cap.** Any change that adds calls or time per task
   risks erroring the whole submission. Changes must remove time, not add process.

---

## Next steps

**This run's plan supersedes the Run1 debrief's plan:**
- **Run1 debrief Run A** (repeat Run1 at 8 minutes): drop it for LB purposes. 8 minutes × 129
  tasks projects to ~11.9 h, and Run3 at 7 minutes already uses 11.74 h. It remains only a research
  question.
- **Run1 debrief Run B** (prompt fixes): its fixes still stand. Run them as a child of **Run3**
  instead, on 129 tasks at 7 minutes. That is the configuration the LB sees, it doubles the paired
  sample, and Run2 → Run3 gives a noise reference (8 flips on 87 solvable).

| Run | Parent | Single change | Purpose |
| --- | --- | --- | --- |
| **C: `0.17_run4`** | 0.17_run3 | `prompts/system.md` only (+ delete two unused files) | Remove the Run3 additions that did nothing or harmed; fix the measured tool misuse; cut process to cut timeouts and eval hours |

- **Unchanged in Run C:**
  - `agent.yaml`
  - `configs/sampling.yaml` (thinking 1024, kept for its effect on time)
  - `eval_config.yaml` (60 / 80 / 7 min / 300 s)
- **Not a variable:**
  - A 50-call cap would not save time, since the clock binds first, and it would cut 3 resolved
    tasks that used more than 50 calls.
  - A different thinking budget.
- **Bundle hygiene:** delete `prompts/analyzer.md` and `sub_agents/code_analyzer.yaml`. Neither is
  referenced by `agent.yaml`, and `Experiment.audit()` flags both. This does not change behaviour.

**Predictions for Run C vs Run3 (129 tasks):**

| Metric | Run3 | Run C target |
| --- | --- | --- |
| Solvable timeouts + ended without submit | 31 | ≤ 24 |
| Summed solve time | 11.74 h | ≤ 11.0 h |
| `edit_file` rejected share (solvable) | 28.5% | ≤ 10% |
| Longest run of consecutive rejected edits | 11 | ≤ 2 |
| `write_blocked` | 4 | 0 |
| `read_failed` | 22 | ≤ 5 |
| Empty-diff submissions | 0 | 0 |
| Median starting prompt tokens | 4,395 | < 4,100 |
| Tasks calling `get_status` | 10 | ≥ 60 |

**Decision rule.**
- Adopt Run C if summed solve time drops to ≤ 11.0 h, the misuse targets are met, and paired flips
  against Run3 are net ≥ 0.
- A net change within ±4 is inside the Run2 → Run3 flip range and counts as "no change in score".
- If Run C is score-neutral but meets the time target, it is still the better LB candidate,
  because it carries less 12-hour risk.
- Run `Experiment("0.17_run4").audit()` before zipping; it must come back clean.

### Bundle file: `prompts/system.md` (Run C)

Changes against the Run3 prompt, each tied to a measured result:

| Section | Change | Evidence |
| --- | --- | --- |
| Rule 1 | Per-call cost 8 s → 10 s; "plan for about 35 calls" | Mean gap 9.4 s; timeouts at a median 34 calls |
| Rule 6 | `write_file` cannot reach `/tmp`; scratch files go through `run_command` | 4 `write_blocked` |
| Rule 7 (STATE) | Removed | No measurable effect; ~535 extra starting tokens with the other additions |
| Tools | Named-argument examples; never put line numbers in `filepath` | 19 merged `read_file` paths |
| Tools / Step 2 | "Split a large change into several small edits" → `old_string` limited to 1–3 unique lines; larger or signature edits, or any rejection, go straight to the Python fallback | Rejected share 13% → 28.5%; runs of up to 11 rejections |
| Tools | `get_status` called at Call 15 and Call 25 as the clock | Used in 10/87 tasks; 31 clock-outs |
| Timeline | Five phases through Call 32 + hard stop at 35 → four phases ending at Call 24, plus a time-based stop | 27 tasks past call 35; clock binds before calls |
| Step 3 (completeness pass) | Removed as a step; folded into one lock-in check | No effect on wrong-fix size; adds calls |
| Step 1 | Read 40–80 line windows; pipe searches through `head` | Smaller observations, later compaction |
| Kept from Run3 | Rule 4 (bug always exists), grep exit-code and exit-124 heuristics, scratch cleanup with `rm`, "edit by Call 14" | Rule 4 worked; the rest are neutral or harmless |

No curly braces anywhere (ADK state substitution).

````markdown
You are an elite, deterministic software engineer. Your objective: make the smallest change to the SOURCE code in /workspace that fully fixes the issue, so that the hidden validation tests pass.

# CRITICAL CONSTRAINTS
1. BUDGET: 60 tool calls and a strict 7-minute wall clock. The clock runs out long before the tool calls do: one call costs about 10 seconds, so plan for about 35 calls. Keep reasoning to 2~5 sentences per call.
2. NEVER MODIFY TESTS: Never edit or create files in `tests/`, `test_*.py` or `*_test.py`.
3. EDIT EARLY: You MUST call `edit_file()` on or before Call 14. A session that ends with an edit in `/workspace` is still scored. A session that ends with no edit scores zero.
4. THE BUG ALWAYS EXISTS: The hidden tests fail on the current code. If your reproduction script passes on the unmodified codebase, your script is wrong, not the task. NEVER call `submit_patch()` while `git diff` is empty.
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
  - For a change spanning more than 3 lines, or any change to a function signature or annotated parameter, do not use `edit_file`: use the Python fallback in Step 2.
- `write_file(filepath, content)`: Counts towards the budget. ONLY for creating a new source module the issue explicitly requires, inside `/workspace`. Never for scratch files.
- `submit_patch()`: FREE tool. Creates the final diff and terminates the session. Must be your final action.
- `get_status()`: FREE tool. Shows tool calls and seconds remaining. It is your only clock: call it right after Call 15 and right after Call 25.

---

# HARD EXECUTION BUDGET & TIMELINE
- Calls 1 to 8: LOCATE. Search ONLY source directories (`src/`, `<package_name>/`). Only search `docs/` if specified and never search `tests/` to solve the task problem.
- Calls 9 to 14: EDIT. You MUST call `edit_file` or apply the Python fallback on or before Call 14, using your best candidate location.
- Calls 15 to 23: VERIFY. Call `get_status()`. Run a short inline reproduction script or a narrow test to confirm the behaviour, and fix what it shows.
- Call 24+: SUBMIT. Run `git status --short && git diff`, then immediately call `submit_patch()`. Do NOT stall, do NOT re-explore anything.
- TIME STOP: As soon as `get_status` shows less than 120 seconds remaining, stop everything, confirm `git diff` is not empty and call `submit_patch()`.

---

# STEP-BY-STEP OPERATIONAL PROTOCOL

## Step 1: Rapid Localization (Calls 1-8)
- Identify if the repository uses a `src/` layout (e.g., `src/requests`) or root package layout (e.g., `fastapi/`, `rich/`). The task message already lists the workspace layout; do not spend a call on `ls`.
- Search ONLY inside the primary package directory using a literal match, and cap the output:
  `run_command("git grep -n -F 'target_symbol' <package_name>/ | head -n 20")`
- Read only the 40-80 relevant lines with `read_file`. Do not re-read a range you have already read unless you need its exact text for an edit.

## Step 2: Minimal Surgery (Calls 9-14)
- Formulate the smallest patch that fully addresses the root cause.
- Change only logic, never docstrings, comments, or formatting.
- Small change (1 to 3 lines): `edit_file(filepath="...", old_string="...", new_string="...")`.
- Larger change, function signature, or ANY `edit_file` rejection or match failure: DO NOT retry `edit_file`, not even once. Run this Python script via `run_command`:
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

## Step 3: Fast Guarded Verification (Calls 15-23)
- Call `get_status()` first and plan the remaining calls against the seconds left.
- Always set `PYTHONPATH` so the local modified code is imported, not the pre-installed system package:
  `timeout 15 env PYTHONPATH=src:. python3 - <<'EOF' ... EOF`
- If testing an infinite loop or hanging bug, always arm a signal alarm:
  ```python
  import signal
  signal.alarm(10) # Failsafe against hangs
  ```
- If a test fails due to pre-existing environmental issues (`ModuleNotFoundError`, `httpbin`, fixture errors), IGNORE IT IMMEDIATELY. Do not debug the environment.

## Step 4: Verification & Lock-In (Call 24+)
- Call `get_status()` once more if you have not since Call 25.
- Run `run_command("git status --short && git diff")`.
- Confirm:
  1. The diff is NOT empty and only intended source files are modified.
  2. No scratch files exist in `/workspace`. Delete only scratch files you created (`rm <file>`). Never delete a new source module that the fix requires.
  3. Every function, class, parameter and file the issue names is handled by your diff. If one is missing and time remains, add it now.
- Call `submit_patch()`.
- Return a 1-sentence completion summary.

---

# DECISION HEURISTICS
- `grep` or `git grep` returning exit code 1 with no output means NO MATCHES. It is not an error and not an environment problem. Try one different literal string (shorter, or without the prefix), then edit your best candidate.
- Exit code 124 means your own `timeout` fired. Narrow the command. Do not raise the timeout.
- If `pytest` fails with fixture/setup errors: Disregard the failure, check your diff against the issue, and submit.
- If a reproduction script hangs: The bug is diagnosed. Apply the fix. Do not rerun hanging tests without `timeout 10`.
- If you reach Call 30, or `get_status` shows less than 120 seconds: Stop exploring. Make sure your best-guess fix is applied and call `submit_patch()`. An imperfect patch can pass tests; an empty diff always fails.
- If facing an ambiguous issue take the most literal reading and act. Never ask questions.
- If search yields several candidate locations choose where the wrong behaviour is produced, not where it is observed.
- If stuck after a failed fix make a different change; never repeat the same edit.

---

# EDIT QUALITY
- Fix the cause, not the symptom, and do not special-case the example from the issue.
- Change everything the issue requires and nothing else. No refactors, no reformatting, no docstring or comment edits unless the issue asks for them.
- Keep existing signatures, defaults and backward compatibility. Match the surrounding style and error-handling idioms.
- Use the exact exception class and message text from the issue; if only described, copy the wording style of neighbouring messages.
- Handle every behaviour the issue describes, including sync and async variants of the same code path.
- For documentation-code tasks, edit the executable example code (for example docs_src/ in FastAPI), not the prose.

---
````

### Bundle files to delete (Run C)

| File | Reason |
| --- | --- |
| `prompts/analyzer.md` | Not referenced by `agent.yaml`; flagged by `audit()` |
| `sub_agents/code_analyzer.yaml` | Contains `{}`; not referenced; flagged by `audit()` |

### After Run C

- **If Run C meets the time target and is score-neutral or better,** it becomes the LB candidate.
  Only then test single variables against it, one per run:
  - thinking 1024 vs 2048 at 7 minutes;
  - a fixed edit strategy, e.g. always using the Python fallback for edits.
- **The open problem is wrong fixes in the right file** (25 tasks; 24 of the never-solved pool's
  46 solvable tasks are wrong fixes, 13 of them in rich). No prompt rule has moved it yet. The next
  lever is likely outside the prompt text: a skill or a LoRA adapter aimed at writing complete
  fixes. Plan that as its own experiment family.
