# Trace 0.17 Run-4

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `0.17_run4` (logs and traces were named `v1_run4` when this was written; since renamed) | `0.17_run3` | 129 (87 solvable); same task set as parent | <ul><li>Prompt: Run C from the Run3 debrief (the only change)</li><li>Unused `prompts/analyzer.md` and `sub_agents/code_analyzer.yaml` deleted</li><li>Thinking: 1024</li><li>Max output: 8192</li><li>**Enforced:** 60 calls / 80 turns / 7 min / 300 s per command</li></ul> | 0.13 | 0.271 (35/129); **0.402 solvable (35/87)**; 22/75 on the shared subset |

Numbers come from `notebooks/experiment_analyzer.ipynb` run on `EXPERIMENT = "v1_run4"`,
`PARENT = "0.17_run3"`, plus trace queries on
`Experiment("v1_run4", bundle_dir=Path("submission_logs/submission_0.17_run4"))` noted inline.
"Solvable" excludes the 42 env-broken tasks: 34 fastapi missing `inline_snapshot`/`dirty_equals`,
and 8 requests with mass collection errors.

---

## 0. Integrity: a clean single-variable run, but the notebook could not see the bundle

- **Name mismatch.** The parquet and traces are named `v1_run4`; the bundle is
  `submission_logs/submission_0.17_run4`. `Experiment("v1_run4")` therefore finds no bundle:
  - the notebook audit prints only `no bundle at .../submission_v1_run4`;
  - **`config_diff(parent, exp)` comes back empty because there was nothing to diff**, not
    because the configs match.
- **Checked by hand with `bundle_dir` pointed at the right folder:**
  - `audit()` is clean (enforced and archived limits agree: 60 / 80 / 7 min / 300 s).
  - `agent.yaml`, `configs/sampling.yaml` and `eval_config.yaml` are byte-identical to Run3.
  - `prompts/system.md` is the Run C prompt from the Run3 debrief, verbatim (one leading blank
    line differs). It is 8,108 chars against Run3's 8,480.
  - The two unused files are gone. Neither was referenced, so behaviour is unchanged.
- **Run3 → Run4 is a prompt-only comparison on the same 129 tasks.** It is the cleanest pair in
  the V1 series.
- Every limit was 7 minutes in both runs, so the 7-vs-8-minute confound of `0.17_run1` does not
  touch this pair (it does matter for the LB question in section 9).

## 1. Headlines

| Metric | Run4 (129) | Run3 (129) |
| --- | --- | --- |
| Resolved | 35/129 (0.271); 35/87 solvable (0.402) | 36/129 (0.279); 36/87 (0.414) |
| Patch rate / gold-hit rate | 0.85 / 0.77 | 0.90 / 0.80 |
| Submitted rate | 0.67 | 0.62 |
| Session timeouts (+ ended without submit) | 42 (+4); **23 (+4) solvable** | 45 (+5); 26 (+5) solvable |
| Context-window errors | 0 | 1 |
| Median tool calls / median agent time | 26 / 343 s | 28 / 346 s |
| Summed solve time | **11.29 h, 94% of the 12 h cap** | 11.74 h (98%) |
| Tool misuse rate | 2.1% | 3.5% |
| Harness tool-count reconciliation | 129/129 | 129/129 |

## 2. Solve funnel (87 solvable tasks)

| Stage | Tasks | Share | Run3 share |
| --- | --- | --- | --- |
| Gold file surfaced in an observation | 82 | 94% | 94% |
| Gold file read | 80 | 92% | 93% |
| Source edit made | 74 | 85% | 91% |
| Patch has a source change | 74 | 85% | 90% |
| Patch touches a gold file | 67 | 77% | 80% |
| Resolved | 35 | **40%** | 41% |

- Localisation is unchanged: 92% read the gold file.
- Five fewer tasks reach a source edit (74 vs 79). The 13 tasks that never edit are all lost.
- The conversion that matters is the same as in Run3: **67 patches touch a gold file, 35 resolve.**

### Failure mode × termination (all 129)

| failure_mode | ended_no_submit | session_timeout | submitted | total |
| --- | --- | --- | --- | --- |
| env_broken | 0 | 19 | 23 | 42 |
| no_patch | 0 | 12 | **1** | 13 |
| partial_files | 0 | 3 | 10 | 13 |
| resolved | 4 | 0 | 31 | 35 |
| right_file_import_error | 0 | 0 | 1 | 1 |
| right_file_wrong_fix | 0 | 5 | 14 | **19** |
| wrong_file | 0 | 3 | 3 | 6 |

- **Right file, wrong fix fell from 25 to 19**, but no_patch (9 → 13) and partial_files (9 → 13)
  rose by the same amount. Failures moved between buckets; they did not turn into resolves.
- **The wrong fixes are the same shape as before:** median 4 changed lines against 15 in the gold
  patch (resolved tasks: 4 vs 4). 95% of them ran a check after editing, so they are confident,
  verified and incomplete.
- **One empty submission: `rich_4079`.** It is not a choice against rule 4. The agent made 59
  exploring calls (mostly `git grep`, 5.8 s per call), its first edit attempt was call 60, the
  harness returned `budget_exhausted`, and `submit_patch` went out with an empty diff. The
  **60-call cap**, not the clock, ended the session. That happened in 2 Run4 tasks (`rich_4079`,
  `rich_3472`) and in none in Run3. Run3 resolved `rich_4079` with its first edit at call 52.
  (Run2's one empty submission, `rich_3472`, was the same call-cap case.)
- **`ended_no_submit` (4) still resolves 4/4**: the harness scores the working tree.

### Failure mode by repo

| failure_mode | fastapi | httpx | requests | rich |
| --- | --- | --- | --- | --- |
| env_broken | 34 | 0 | 8 | 0 |
| no_patch | 4 | 0 | 0 | 9 |
| partial_files | 4 | 1 | 0 | 8 |
| resolved | 18 | 0 | 1 | 16 |
| right_file_import_error | 1 | 0 | 0 | 0 |
| right_file_wrong_fix | 4 | 0 | 4 | 11 |
| wrong_file | 2 | 0 | 0 | 4 |

- Solvable resolve rate: fastapi 18/33 (55%, same as Run3), rich 16/48 (33%, Run3 35%),
  requests 1/5, httpx 0/1. Every flip in section 7 except one is a rich task.

## 3. Budget use (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Agent time (time util) | 230 s (0.55) | 332 s (0.79) |
| Tool calls (tool util) | 23.3 (0.39) | 35.0 (0.58) |
| LLM turns (turn util) | 26.1 (0.33) | 36.9 (0.46) |
| First source edit | call 12.2, 128 s | call 20.6, 192 s |
| Source edits / verified after edit | 1.9 / 94% | 1.9 / 60% |
| Compactions | 0.9 | 1.7 |
| Max prompt tokens | 13,759 | 14,618 |
| Harness overhead | 4 s | 21 s |

- Resolved tasks got faster: 230 s and 23 calls, against 245 s and 27 calls in Run3.
- Unresolved tasks got longer in calls (35.0 vs 32.4) at the same time use. Calls became cheaper,
  and the saving was spent on more calls, not on finishing sooner (section 5).

### Resolve rate by first-edit call

| First edit at call | 1–10 | 11–15 | 16–20 | 21–30 | 31–60 | never |
| --- | --- | --- | --- | --- | --- | --- |
| Tasks | 31 | 13 | 12 | 7 | 11 | 13 |
| Resolve rate | 65% | 46% | 33% | 57% | 9% | 0% |
| Run3 tasks / rate | 27 / 63% | 17 / 53% | 10 / 20% | 14 / 36% | 11 / 27% | 8 / 0% |

- 44/87 edited by call 15, exactly as in Run3. Median first edit moved from call 14 to 12.5.
- More tasks now edit very early (31 vs 27 by call 10), and more never edit at all (13 vs 8). The
  middle of the distribution emptied in both directions.

## 4. Context compaction

- Median starting prompt: **4,265 tokens vs 4,311** in Run3 (same measure on both; the Run3
  debrief's 4,395 used a different one). The Run C prompt removed STATE and the completeness pass
  but added tool examples, so it is only 372 chars shorter. The `< 4,100` target was never
  reachable with this text.
- First compaction in resolved tasks: median 168 s (Run3 177 s).

**Resolve rate by number of compactions:**

| Compactions | 0 | 1 | 2 | 3+ |
| --- | --- | --- | --- | --- |
| Run4 | 11/19 | 17/32 | 7/26 | 0/10 |
| Run3 | 10/15 | 18/41 | 4/22 | 4/9 |

**Timing:**

| Ordering | Run4 | Run3 |
| --- | --- | --- |
| First edit before the first compaction (or none) | 28/50 (56%) | 25/45 (56%) |
| First compaction before the first edit | 7/37 (19%) | 11/42 (26%) |

- **Removing the STATE line cost nothing measurable.** The edit-first group resolves at the same
  56%. The compaction-first group fell from 26% to 19%, a difference of four tasks.
- No task with three or more compactions resolved (0/10). These are the long explorers that
  later time out.

## 5. Time: cheaper calls, the same clock-outs

| | Run4 | Run3 |
| --- | --- | --- |
| Median / mean / p90 / p99 seconds between calls (solvable) | 4.2 / 9.3 / 28 / 49 | 4.7 / 9.8 / 29 / 49 |
| Slow turns (> 40 s) per unresolved task | 0.6 (32 s) | 0.7 (38 s) |
| Solvable sessions hitting the clock (timeout + ended without submit) | **27** | 31 |
| Tool calls per solvable clock-out (median) | **41** | 34 |
| Seconds per call in clock-outs (mean) | 11.2 | 13.6 |
| Solvable tasks past 35 calls (submitted / resolved) | 31 (13 / 6) | 27 (12 / 7) |
| Hours in non-submitted sessions | 5.55 h (49%) | 6.2 h (53%) |

- **The clock-outs are explorers that never commit.**
  - 72% of their calls are `explore`; 5% are edits.
  - Median first edit is call 28, and **12 of 27 never edited at all**.
  - They now make 41 calls before the clock stops them (Run3: 34), because each call is cheaper.
- **"Plan for about 35 calls" did not change behaviour.** More solvable tasks went past call 35
  (31 vs 27).
- **`get_status` works when it is called, and it is rarely called.**
  - 32 of 87 solvable tasks called it (Run3: 10), **each exactly once**. The "right after
    Call 25" second check never happened in any task.
  - The median reading was 245 s remaining, so most calls came too early to trigger the stop.
  - All 9 readings under 120 s led straight to `submit_patch`. Four of those nine resolved.
  - **Only 1 of the 27 clock-outs ever called `get_status`.** The tasks that need the clock are
    exactly the ones that never look at it.
- Timeouts still hold half the eval time, and each carries ~26 s of harness overhead against
  12 s for a submitted session.

## 6. Tool use and errors

- 4,037 tool calls; 501 non-ok (12.4%). Misuse fell from 3.5% to 2.1% of calls.

| Outcome | edit_file | read_file | run_command | write_file | total |
| --- | --- | --- | --- | --- | --- |
| ok | 152 | 1387 | 1996 | 1 | 3536 |
| search_no_match | | | 217 | | 217 |
| python_error | | | 133 | | 133 |
| read_failed | | 28 | | | 28 |
| missing_args | 13 | 10 | | | 23 |
| command_failed | | | 21 | | 21 |
| malformed_args | 18 | 1 | | | 19 |
| test_failed | | | 19 | | 19 |
| edit_no_match | 13 | | | | 13 |
| timeout | | | 13 | | 13 |
| edit_failed | 10 | | | | 10 |
| write_blocked | | | | 3 | 3 |
| budget_exhausted | | | 2 | | 2 |

- **The edit strategy change worked, partly.**

  | | Run4 | Run3 |
  | --- | --- | --- |
  | `edit_file` calls per solvable task | 1.47 | 3.07 |
  | Rejected share of `edit_file` (malformed + missing, solvable) | **15.6%** | 28.5% |
  | Tasks with any rejected edit | 10 | 26 |
  | Python-fallback edit calls (tasks) | **141 (62)** | 46 (27) |
  | Python-fallback failures | 14 (10%) | 3 |
  | Longest run of failed `edit_file` calls with nothing between | 6 (`fastapi_14605`) | 8 |

  - The agent now reaches for the fallback first in 62 tasks.
  - Fallback failures are mostly the script's own `assert ... "Ambiguous or missing match"`. That
    is the safe way to fail: nothing is written, and the message says what went wrong.
  - The remaining `edit_file` rejections are the same `: ` JSON split as before (the notebook
    example puts `for field in body_fields` in as an argument key). They now come from the few
    tasks that kept using `edit_file` on multi-line code despite the 1–3 line rule.
- **`read_file` failures went up: 22 → 28 (2.0% of reads).** Every one is the same argument merge,
  `filepath = 'fastapi/utils.py`,end_line:140,start_line:100'`. The new line "never put line
  numbers, commas or backticks inside `filepath`" had no effect. This is how the model serialises
  the call, and instructions do not reach it.
- **`write_file('/tmp/repro.py')` still happens: 3 blocked calls** (Run3: 4), despite the explicit
  "`write_file` cannot write outside `/workspace`" rule.
- `python_error` (133) and `test_failed` (19) are repro scripts and narrow tests during
  verification, as before.

### Calls by phase (budgeted calls)

| Phase | Resolved | Not resolved | Run3 resolved / not |
| --- | --- | --- | --- |
| explore | 56.1% | 72.4% | 67.9% / 69.4% |
| verify | 29.2% | 17.9% | 20.7% / 18.7% |
| edit | 9.3% | 7.8% | 8.0% / 9.6% |
| review | 5.3% | 2.0% | 3.3% / 2.1% |

- Resolved tasks are back to Run1's shape: less exploring, more verifying (29% vs Run1's 27%).
- Unresolved tasks explore even more than before (72%).

## 7. Against the parent

### Against `0.17_run3` (129 tasks, prompt only)

| Group | n | Run3 | Run4 | Both | Gained | Lost | Net | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | 129 | 0.279 | 0.271 | 31 | 4 | 5 | −1 | 1.000 |
| fastapi | 67 | 0.269 | 0.269 | 17 | 1 | 1 | 0 | 1.000 |
| rich | 48 | 0.354 | 0.333 | 13 | 3 | 4 | −1 | 1.000 |

| Task | Run3 | Run4 | Mechanism |
| --- | --- | --- | --- |
| `fastapi_9753` gained | wrong_file, submitted | resolved, submitted | Edit landed in the gold file this time |
| `rich_3772` gained | wrong fix, **timeout** (34 calls) | resolved, submitted (24) | Read the clock at 18 s left and submitted |
| `rich_3506` gained | no_patch, **timeout** | resolved, submitted (9 calls) | Edit at call 7; one 260 s generation turn, then submitted |
| `rich_3278` gained | wrong fix, **timeout** | resolved, submitted (18) | Submitted at 354 s instead of timing out |
| `fastapi_14419` lost | resolved (first edit call 19) | no_patch, timeout | 27 explore calls, two compactions, never edited |
| `rich_4079` lost | resolved (first edit **call 52**) | no_patch, empty submit | Hit the 60-call cap before the first edit |
| `rich_4075` lost | resolved (first edit **call 51**) | wrong fix, timeout | |
| `rich_3777` lost | resolved, **ended without submit** (410 s) | partial, submitted | |
| `rich_3480` lost | resolved, **ended without submit** (413 s) | wrong fix, **submitted at call 18, 157 s** | Followed "Call 24+: SUBMIT" pressure with 4 minutes left |

- **The prompt traded late wins for early ones.**
  - Three of the four gains were Run3 timeouts that Run4 turned into a submission.
  - Four of the five losses were Run3 wins that came from going long: a first edit at call 51–52,
    or a working tree scored after the clock ran out.
- Mode shift: right_file_wrong_fix −6, no_patch +4, partial_files +4, wrong_file −1.
- Net −1 on 87 solvable is inside the Run2 → Run3 flip range (8 flips, net +2).

### Run-to-run noise, now with three 129-task runs

| Pair | Gained | Lost | Flips |
| --- | --- | --- | --- |
| Run2 → Run3 | 5 | 3 | 8 |
| Run3 → Run4 | 4 | 5 | 9 |
| Run2 → Run4 | 5 | 4 | 9 |

- 13 of 87 solvable tasks (15%) are solved in some of the three runs and not in others.
- Treating each task as a coin with the rate seen across the three runs, one run's total has a
  standard deviation of **about 2.1 tasks** (0.024 on the solvable rate). A difference of ±4 tasks
  between two runs is ordinary.

### Against `0.17_run1` (75 shared tasks)

- **Identical resolved sets: 22 and 22, 0 gained, 0 lost.** Run1 had thinking 2048, 8 minutes,
  50/75 caps and the Run1 prompt. Run4 has thinking 1024, 7 minutes, 60/80 caps and the Run C
  prompt. None of those changes moved a single task on this subset.

## 8. Did the Run C changes work?

| Run C change | Intended effect | Observed | Verdict |
| --- | --- | --- | --- |
| `old_string` limited to 1–3 lines; signatures and any rejection go to the Python fallback | Fewer failed edits | Rejected share 28.5% → 15.6%; edit_file per task 3.07 → 1.47; fallback used in 62 tasks; tasks with rejections 26 → 10 | **Works, keep.** Not yet at ≤ 10% |
| Named-argument examples; no line numbers in `filepath` | Fewer `read_failed` | 22 → 28, all the same path merge | No effect; serialisation, not instruction |
| `write_file` cannot reach `/tmp` | 0 `write_blocked` | 4 → 3, all `/tmp/repro.py` | Ignored |
| `get_status` after Call 15 and Call 25 | Clock awareness | 10 → 32/87 tasks, once each; second check never; 1/27 clock-outs called it | Half-followed; misses the tasks that need it |
| Timeline ends at Call 24 + time stop under 120 s | Fewer timeouts | Clock-outs 31 → 27; all 9 sub-120 s readings submitted; past-35-call tasks 27 → 31 | Stop works when seen; call plan ignored |
| Rule 1: 10 s per call, "plan for about 35 calls" | Fewer long sessions | Clock-outs make 41 calls (Run3 34) | No effect |
| STATE line removed | Shorter prompt, no loss | Starting prompt −46 tokens; edit-first resolve rate unchanged (56%) | Neutral, keep removed |
| Completeness pass removed, folded into lock-in | Fewer calls | Wrong fix −6, partial +4, no_patch +4; wrong-fix patches still 4 vs 15 gold lines | Neutral |
| 40–80 line reads; `head` on searches | Later compaction | Reads per task 10.2 → 10.6; compactions 1.37 → 1.38 | No effect |
| Kept: rule 4 (never submit an empty diff) | No empty submissions | 1, caused by the 60-call cap | Still works |

**Run3 debrief predictions:**

| Metric | Run3 | Target | Run4 | Met |
| --- | --- | --- | --- | --- |
| Solvable timeouts + ended without submit | 31 | ≤ 24 | 27 | No |
| Summed solve time | 11.74 h | ≤ 11.0 h | 11.29 h | No |
| `edit_file` rejected share (solvable) | 28.5% | ≤ 10% | 15.6% | No (halved) |
| Longest run of failed edits (same measure on both) | 8 | ≤ 2 | 6 | No |
| `write_blocked` | 4 | 0 | 3 | No |
| `read_failed` | 22 | ≤ 5 | 28 | No (worse) |
| Empty-diff submissions | 0 | 0 | 1 | No (call cap) |
| Median starting prompt tokens (same measure) | 4,311 | < 4,100 | 4,265 | No |
| Solvable tasks calling `get_status` | 10 | ≥ 60 | 32 | No |

**Decision rule.** The rule asked for ≤ 11.0 h, the misuse targets, and net ≥ 0. Run4 misses all
three, narrowly on time (−0.45 h instead of −0.74 h) and score (−1, inside noise). Strictly it is
not adopted.

In practice Run4 is the better base: the same score within noise, 0.45 h further from the 12-hour
cap, half the edit rejections, four fewer clock-outs, and a prompt with three dead rules removed.
`vanilla_run3` already uses it as its parent, which is consistent with this.

## 9. Why the LB moves when local does not

The LB history of the single-agent family, plus `vanilla_run2`:

| Submission | Thinking | Session (enforced locally) | Prompt | LB | Local, 75 shared tasks |
| --- | --- | --- | --- | --- | --- |
| `0.15_run1` | 4096 | 7 min | Claude mod | 0.15 | 20 |
| `0.17_run1` | 2048 | 7 min on the LB (uploaded zip); **8 min locally** | Gemini mod | **0.17** | 22 (at 8 min) |
| `0.17_run3` | 1024 | 7 min | Run3 | 0.13 | 22 |
| `0.17_run4` | 1024 | 7 min | Run C | 0.13 | 22 |
| `vanilla_run2` | 2048 | 7 min | V2 rewrite + analyzer | 0.12 | 18 |

**1. The thinking budget is not what separates the LB scores.**
- Locally, Run1 (2048) and Run4 (1024) resolve **exactly the same 22 tasks** of the shared 75.
  Run3 is +1 −1.
- On the LB the budget does not line up with the score either: 4096 scored 0.15, 2048 scored
  0.17 once and 0.12 once, and 1024 scored 0.13 twice.
- The one firm local effect of 1024 is on time: slow-turn time per unresolved task fell from
  147 s (Run1) to ~30 s. On a clock-bound task set that helps.

**2. The spread of LB scores is what noise alone would produce.**
- The five LB scores have a mean of 0.14 and a standard deviation of 0.02.
- Local noise gives an expected per-task variance of about 0.05 (section 7). If the LB has a
  similar share of "sometimes solved" tasks, one LB score has a standard deviation of roughly:

  | LB tasks | SD of one score | SD of a difference between two runs |
  | --- | --- | --- |
  | 50 | 0.032 | 0.045 |
  | 100 | 0.022 | 0.032 |
  | 200 | 0.016 | 0.022 |

- The 0.04 gap between 0.17 and 0.13 is under 2 SD at any of those sizes. An LB of about 100–125
  tasks with this flip rate predicts the 0.02 spread we observe without any config effect.
- **Winner's curse:** 0.17 is the best of five draws. The expected maximum of five draws with a
  mean of 0.14 and an SD of 0.02 is about 0.163. "Our best submission" is selected for luck, so
  later submissions tend to fall back towards the mean even when nothing got worse.
- Caveat: this assumes the LB tasks have a local-like flip rate, and the LB size is unknown. It
  shows the data cannot rule noise out. It does not prove the configs are equal.

**3. The uploaded 0.17 zip ran at 7 minutes, so an extra minute does not explain it.**
- The re-downloaded `submission_0.17.zip` (sha256 `a647907b…51bc0d7`) is **byte-identical** to
  `submission_logs/submission_0.17_run1`: 7 min, 50 calls, 75 turns, thinking 2048, max output 8192.
- **The local `0.17_run1` traces are not that bundle.** They ran 2026-11-05 17:13 → 2026-11-06
  00:01 (trace timestamps, UTC) and enforced 8 minutes (16/16 timeouts say "8.0 min"). The zip
  entries show `prompts/system.md` modified 2026-11-06 07:58 and `eval_config.yaml` modified
  2026-11-07 08:21, both after the local run ended. Zip entry times are local wall-clock, but the
  order holds for any timezone. The prompt edit is cosmetic: the traced prompt differs only by two
  typos ("DISCOVERD", "yeilds"). The config edit changed the session from 8 to 7 minutes.
- **Consequences:**
  - **The exact LB 0.17 configuration has never been run locally.** Every local number for
    "Run1" is the 8-minute variant.
  - **On the LB, the 0.17 prompt was wrong about its own clock.** It tells the agent the clock
    "stops at 8 minutes" while the harness stopped it at 7, and it still scored highest.
  - **Against Run4, the LB pair differs in prompt, thinking (2048 vs 1024) and caps (50/75 vs
    60/80), not time.** Thinking stays on the candidate list. Locally the caps are not binding
    (2 tasks reached 60 calls), so prompt or thinking remain the candidates if the gap is real.
- None of this weakens point 2: one draw of each config cannot separate a 0.04 effect from noise.

**4. What local cannot see, and might be real:**
- **A third of the local set is unmeasurable.** 42/129 tasks are env-broken locally (34 fastapi
  tasks need `inline_snapshot`/`dirty_equals`). On the LB these presumably run. Effects that only
  show on snapshot-style tests, or on repos outside the local four, are invisible here.
- **Unknown LB task mix, compaction settings and serving latency.** A slower LB server would
  make the 7-minute clock bind harder, and that would favour *less* thinking, not more.

**Conclusion.** The local data are consistent across five V1 runs (20–22 on the shared 75) and
cannot separate thinking 1024 from 2048. The LB drop from 0.17 to 0.13 is most likely noise plus
selection of the best score. The uploaded zip rules out an 8-minute session, so if the gap is real
it comes from the prompt or from thinking 2048, and the LB config has never been measured locally.
Until LB noise is measured, treat LB differences under ~0.05 as unresolved and make decisions on
local paired flips.

## Bottom line

1. **Score-neutral against Run3 (35 vs 36, +4 −5, p = 1.0) and identical to Run1 on the shared
   75.** Five V1 configurations now sit at 20–22 of 75 locally.
2. **The prompt traded late wins for early ones.** Three gains were Run3 timeouts turned into
   submissions; four losses were Run3 wins that needed a first edit past call 50 or a working tree
   scored after the clock.
3. **Edit misuse halved** with the fallback-first rule (28.5% → 15.6% rejections, 26 → 10 tasks).
   The rules about `read_file` paths and `write_file` to `/tmp` did nothing.
4. **The clock is still the problem, and the agent does not watch it.** 27 of 87 solvable
   sessions hit 7 minutes; 26 of them never called `get_status`. When the agent did see under
   120 s left, it submitted every time.
5. **Eval time fell to 11.29 h** (−0.45 h), still 94% of the 12-hour cap.
6. **The LB gap (0.17 vs 0.13) fits noise plus winner's curse.** The uploaded 0.17 zip ran at
   7 minutes, so time is ruled out. If the gap is real it comes from the prompt or thinking 2048,
   and that exact config has never been run locally (local Run1 ran at 8 minutes).

---

## Next steps

| Run | Parent | Single change | Purpose |
| --- | --- | --- | --- |
| **LB replicate** | `0.17_run1` | none: resubmit `submission_0.17.zip` unchanged (sha256 `a647907b…51bc0d7`) | Measures LB noise directly. If it scores ≤ 0.14, the 0.17 was luck and LB differences of 0.04 are noise. If it scores ≥ 0.16 again, the prompt or thinking 2048 is doing something the local set cannot see |
| **Local replicate** (optional) | `0.17_run1` | none: the same zip at its real 7 minutes, 129 tasks | The first local measurement of the LB 0.17 config; paired against Run4 it is the local test of "prompt + thinking 2048". Check the eval-hour projection first |
| `vanilla_run3` (planned) | `0.17_run4` | `code_verifier_agent` + intent comments | Already parented on Run4, which this debrief supports |

- **The uploaded 0.17 zip has been checked:** 7 minutes, identical to the archive. The open
  question from the Run1 debrief is closed.
- **For every future LB submission,** record the zip's sha256 next to the LB score and run the
  local experiment from that exact zip. The 0.17 case shows that editing the bundle after the local
  run breaks the link between the two.
- **Candidate single variables against Run4, in order:**
  1. **A clock that does not depend on the agent remembering it.** For example, ask for
     `get_status` in the same turn as every fifth call. It costs no budget, but the turn cost has
     to be measured. Target: clock-outs ≤ 20 of 87.
  2. **Fallback-only edits** (drop `edit_file` from `tools` in `agent.yaml`). The remaining
     rejections come from tasks that ignored the 1–3 line rule; the fallback fails safely.
  3. **Thinking 2048 at 7 minutes**, only if the LB replicate suggests thinking matters. Local
     evidence says it will move time, not score, and Run3 already sat at 11.74 h.
- **Not worth another prompt rule:** `read_file` path merges and `write_file('/tmp/...')`. Three
  rounds of wording have not moved either; together they cost ~31 calls across 129 tasks.
- **Analyzer fixes (added to `progress/fix_backlog.md`):** experiment and bundle names must match
  (or the notebook must take `bundle_dir`), and `Experiment.trace()` prints `nan` for every
  non-`run_command` call.
