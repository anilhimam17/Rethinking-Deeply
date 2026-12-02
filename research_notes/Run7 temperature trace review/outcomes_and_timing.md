# Run7 (temperature 0.7, 8 min) outcomes and timing vs Run4 / Run5 / history, 30-task set

Scope: the 30 tasks in `analysis_logs/temp07_task_ids.txt` (19 sometimes-solved, 11 always-solved). Numbers come from `Experiment("0.17_run4" | "0.17_run5" | "0.17_run7").tasks` / `.calls` (src/rethinking_deeply/trace_analysis.py), the raw `experiment_logs/experiment_<run>.parquet`, and `analysis_logs/solvable_history.parquet`. Scratch scripts were kept outside the repo. Bundle diff check: `submission_logs/submission_0.17_run7/` vs `submission_V1_run6/` differs only in `configs/sampling.yaml` (`temperature: 0.7` vs `0.2`). Run7 vs `submission_0.17_run4/` differs in temperature, `max_time_minutes` (8 vs 7) and the prompt's budget line ("8-minute ... about 40 calls" vs "7-minute ... about 35 calls"). Any Run4→Run7 difference therefore mixes the temperature change with the 7→8 min change.

## Q1. Resolved count, paired flips vs Run4, Run5 and history: is 21/30 a gain?

### Takeaway
No. Run7 resolved **21/30 (0.700)** against Run4's **22/30 (0.733)**: **net −1** (3 gained, 4 lost; exact McNemar p = 1.0). That is within run-to-run noise and matches the history expectation of 21.1, so the run shows no gain. Against Run5 on the 20 shared tasks it is a tie (13 vs 13, +1/−1).

### Cited Findings
- **Overall vs Run4:** Run4 22/30, Run7 21/30. Both resolved 18, neither resolved 5, gained 3, lost 4, McNemar p = 1.000. — `Experiment("0.17_run4").tasks`, `Experiment("0.17_run7").tasks`; `rethinking_deeply.compare.mcnemar_exact`
  - Gained (Run4 failed, Run7 resolved): **fastapi_14616** (Run4 no_patch, session timeout), **rich_4079** (Run4 no_patch, 60-call budget), **rich_3521** (Run4 no_patch, session timeout).
  - Lost (Run4 resolved, Run7 failed): **rich_3676** (→ partial_files), **rich_3278** (→ no_patch, session timeout), **rich_3506** (→ no_patch, session timeout), **rich_3772** (→ right_file_wrong_fix, hidden-test run exit 124).
- **By stratum:**
  - Sometimes-solved (n=19): Run4 11, Run7 10, +3/−4, p = 1.0.
  - Always-solved (n=11): Run4 11, Run7 11, 0/0. — same source
- **By repo:**
  - fastapi (n=14): Run4 12, Run7 13, +1/−0.
  - rich (n=15): Run4 9, Run7 7, +2/−4, p = 0.688.
  - requests (n=1): 1 → 1.
  - All four losses are rich tasks. — same source
- **Vs Run5** (stall-rule prompt, 10 min, temp 0.2) on its 20 overlapping tasks: Run5 13, Run7 13, gained **rich_4079**, lost **fastapi_14419**, p = 1.0. On those same 20 tasks Run4 also scores 13 (Run4→Run7 +3/−3; Run4→Run5 +3/−3). Run5's total on its own 30-task set is 14/30 (that set differs from this one).
  - The 10 tasks Run5 does not cover: fastapi_14492, fastapi_14873, rich_3777, rich_3676, fastapi_14458, fastapi_9555, fastapi_14372, rich_3067, rich_2943, rich_4077. — `Experiment("0.17_run5").tasks`
- **History expectation:**
  - The sum of per-task resolve rates over the 9 runs in `solvable_history.parquet` is **21.09**: 10.09 from sometimes-solved tasks, 11.0 from always-solved. Excluding Run4 gives 20.96.
  - Treating the per-task rates as a Poisson-binomial, the mean is 21.09 with SD 1.82. P(X ≤ 21) = 0.59, P(X = 21) = 0.217, P(X = 22) = 0.193. — `analysis_logs/solvable_history.parquet`
- **Earlier runs that cover all 30 tasks:**

  | Run | Resolved |
  |---|---|
  | 0.17_run2 | 20 |
  | 0.17_run3 | 23 |
  | 0.17_run4 | 22 |
  | v3_run1_lora16 | 21 |
  | vanilla_run3 (29 tasks only) | 22 of 29 |

  Run7's 21 ties v3_run1_lora16 and sits below Run3 and Run4. — `analysis_logs/solvable_history.parquet`
- **Historical noise level:** pairs among the four full-coverage runs flip 6–9 tasks each way in total:

  | Pair | Gained / lost |
  |---|---|
  | run2 → run3 | +5 / −2 |
  | run2 → run4 | +5 / −3 |
  | run2 → lora16 | +4 / −3 |
  | run3 → run4 | +4 / −5 |
  | run3 → lora16 | +2 / −4 |
  | run4 → lora16 | +4 / −5 |

  The expected number of discordant pairs between two independent runs, sum of 2p(1−p), is **6.6**. Run4→Run7 had 7. — `analysis_logs/solvable_history.parquet`
- **History rates of the flipped tasks:**
  - Gained tasks: fastapi_14616 0.22, rich_4079 0.40, rich_3521 0.20. These are low-rate tasks, so gaining them is luck in either direction.
  - Lost tasks: rich_3676 0.60, rich_3278 0.60, rich_3506 0.20, rich_3772 0.20. — `analysis_logs/solvable_history.parquet`

### Inferences
- 0.70 is not a gain. It is one task below the baseline Run4 (0.733) and equal to the history expectation (21.1/30 = 0.703). The 7 discordant pairs are what two independent runs of the same config would produce (expected 6.6; historical pairs 6–9), so the result cannot tell temperature 0.7 apart from 0.2 in either direction.
- The always-solved stratum holds no signal by construction: 11/11 in every full-coverage run. All discriminating information sits in the 19 sometimes-solved tasks, where Run7 is 10 against Run4's 11 and the history expectation of 10.09.

### Gaps
- Only one Run7 replicate exists, and Run4→Run7 confounds temperature with 7→8 min and the 35→40-call prompt line. The temperature effect on resolution cannot be isolated from this data.

## Q2. The user's claim: are the non-resolves all on sometimes-solved tasks, was any always-solved task lost, and did Run4 resolve any of them?

### Takeaway
The descriptive parts of the claim hold, but the conclusion does not:
- No always-solved task was lost (11/11).
- All 5 no_patch failures are on sometimes-solved tasks.
- Two of those no-patches (rich_3278, rich_3506) plus two other failures (rich_3676, rich_3772) were Run4 resolves. They are real paired losses, and they outweigh the 3 gains.

"Sometimes-solved" is exactly where gains and losses are counted, so failing there is not free.

### Cited Findings
All 9 Run7 non-resolves are sometimes-solved tasks. Sources: `Experiment("0.17_run7").tasks` (`failure_mode`, `termination`) and `experiment_logs/experiment_0.17_run7.parquet` (`exit_code`, `error`).

| Task | Run7 failure mode | How it ended | Run4 outcome | History rate |
|---|---|---|---|---|
| fastapi_14419 | no_patch | session timeout, 486 s, 26 calls | no_patch (Run5 resolved it) | 0.22 |
| rich_3777 | no_patch | submitted an empty patch after hitting **60/60 tool calls** (64 LLM turns) | partial_files | 0.80 |
| rich_3278 | no_patch | session timeout, 483 s, 31 calls | **resolved** | 0.60 |
| rich_3063 | no_patch | session timeout, 483 s, 32 calls | no_patch | 0.25 |
| rich_3506 | no_patch | session timeout, 482 s, 24 calls | **resolved** | 0.20 |
| rich_3676 | partial_files | patched rich/traceback.py only (gold also touches rich/default_styles.py); tests/test_traceback.py::test_notes failed, exit 1 | **resolved** | 0.60 |
| rich_3772 | right_file_wrong_fix | hidden-test run **exit 124** (test timeout); solve_time 733 s vs agent time 431 s | **resolved** | 0.20 |
| rich_3480 | right_file_wrong_fix | hidden-test run exit 124; solve_time 631 s vs agent time 328 s | same mode, also exit 124 | 0.60 |
| rich_4075 | right_file_wrong_fix | 44 tests failed; hit **60/60 tool calls** | right_file_wrong_fix | 0.20 |

- Failure-mode counts for Run7: 5 no_patch, 3 right_file_wrong_fix, 1 partial_files, 0 wrong_file.
- Failure-mode counts for Run4 on the same set: 5 no_patch, 2 right_file_wrong_fix, 1 partial_files.
- Of Run7's 5 no_patch tasks, Run4 resolved 2 (rich_3278, rich_3506). Of Run7's 4 non-no_patch failures, Run4 resolved 2 (rich_3676, rich_3772).

### Inferences
- "No always-solved task lost" is true, but it is the expected outcome under the null: those 11 tasks are 1.0 across all 9 history runs.
- "No-patches all on plausible tasks" is true but not evidence of a gain. Run4 resolved 4 of Run7's 9 failures, and three of Run7's four losses are rich tasks that ran out the clock or broke the hidden-test run (exit 124).
- The failure-mode profile is essentially unchanged from Run4 (5 no_patch in each). Temperature 0.7 shuffled which sometimes-solved tasks succeed rather than moving failures into a different category.

### Gaps
- Why rich_3278 and rich_3506 never edited in Run7 (0 source edits before the 8-minute timeout) when Run4 edited at ~320–326 s is a trace-mechanism question. Another researcher covers it.

## Q3. Suspicious resolves, empty or off-gold patches, and harness errors

### Takeaway
No resolve has an empty patch. Two Run7 resolves patch a non-gold file and one patches gold only partially; all three look like legitimate alternative fixes. There were no sandbox, context-window or turn-budget errors. Four tasks hit the session timeout and two more ended at the cap without an error string.

### Cited Findings
- **Every Run7 resolve has a non-empty patch:** `agent_patch_len` is 388–2409 for the 21 resolves. — `experiment_logs/experiment_0.17_run7.parquet`
- **fastapi_14616** (gold_hit = none) — resolved in Run7 (`prediction` column, same parquet).
  - The patch edits `fastapi/_compat/v2.py::is_sequence_field` to return False when `field_info.metadata` contains a `pydantic.Json` marker.
  - The gold fix adds `_is_json_field` in `fastapi/dependencies/utils.py::_get_multidict_value`. It is the same Json-not-sequence logic, at the caller rather than the callee.
- **requests_6644** (gold_hit = none) — resolved in both runs. — Run4/Run7 `.tasks` `patch_files`
  - The patch strips a leading `//` from the path in `src/requests/models.py`.
  - Gold does the same in `src/requests/adapters.py::request_url`.
  - Run4 also patched models.py, not adapters.py, and also resolved.
- **fastapi_14372** (gold_hit = partial) — resolved in both runs; Run4's patch touched both gold files. — same parquet
  - The patch adds `__hash__` to `Depends`/`Security` in `fastapi/params.py`.
  - Gold makes them `@dataclass(frozen=True)` and uses `dataclasses.replace` in `fastapi/dependencies/utils.py`.
- **No context-window or sandbox errors:** `context_errors` 0, and the maximum prompt was 15,696 tokens (fastapi_14419), context_util ≤ 0.73. The only harness error string is "Agent exceeded session timeout (8.0 min)", on 4 tasks: fastapi_14419, rich_3278, rich_3063, rich_3506. — `Experiment("0.17_run7").headline()`, `.tasks`, raw `error` column
- **Two resolves ended without calling submit_patch:** rich_4079 and rich_3521 end at ~485 s with an empty `error` string and termination `ended_no_submit`. Both were scored from the working tree. — `.tasks`, `.calls`
- **No task reached 80 turns.** Two hit the 60-call tool budget: rich_3777 and rich_4075 (Run4: rich_3777 and rich_4079). The highest turn_util was 0.80 (rich_3777, 64 LLM calls). — `.tasks` `tool_util`, `turn_util`, `llm_calls_main`
- **Hidden-test run timed out (exit 124)** on rich_3480 and rich_3772 in Run7, and on 2 tasks across Run4's full 129-task run. — raw parquets `exit_code`

### Inferences
- None of the resolves looks spurious. The two off-gold resolves are behaviour-equivalent fixes at a neighbouring call site. requests_6644 is resolved off-gold in every run, which is why it is "always-solved".
- Counting rich_4079 and rich_3521, which ended at about 485 s with no submit, Run7 effectively ran 6 tasks into the 8-minute cap.

### Gaps
- None for this question.

## Q4. Timing: solve time, timeouts, use of the 8th minute, tool calls and turns

### Takeaway
- Mean solve_time rose slightly: **323.4 s vs 315.4 s (+8.0 s, +2.5%)**. The sum on the 30 tasks is 2.695 h vs 2.628 h.
- Median solve_time fell: 289.2 s vs 361.5 s.
- Mean agent time is flat: 296.5 s vs 297.2 s.
- The rise in solve_time is entirely test-harness overhead (the rich_3772 exit-124 test run). The extra minute was spent on sometimes-solved tasks, and always-solved tasks finished faster.
- Only 1 resolve clearly needed the 8th minute (rich_4079). fastapi_5077 possibly did.
- None of these timing differences is statistically distinguishable from noise.

### Cited Findings
All figures below come from `Experiment(...).tasks` (`solve_time`, `agent_time_s`) and `.calls` (`t_call_s`, `edits_source`).

**Solve time and agent time**

| Measure | Run4 (7 min) | Run7 (8 min) |
|---|---|---|
| Mean solve_time | 315.4 s | 323.4 s |
| Median solve_time | 361.5 s | 289.2 s |
| Sum of solve_time | 2.628 h | 2.695 h |
| Mean agent time | 297.2 s | 296.5 s |
| Sum of agent time | 2.476 h | 2.471 h |
| Harness overhead (solve − agent), summed | 547 s | 805 s |

- Run7's extra harness overhead is driven by rich_3772: 733 s solve vs 431 s agent time, from a ~300 s hidden-test timeout.
- Paired difference in solve_time: mean +8.0 s, SD 139 s. Run7 was slower on 18 tasks and faster on 12 (sign test p = 0.36). The agent-time split is also 18 up / 12 down, with mean −0.6 s.

**By stratum and by outcome**

| Measure | Run4 | Run7 |
|---|---|---|
| Mean agent time, sometimes-solved | 330.3 s | 345.9 s |
| Mean agent time, always-solved | 239.9 s | 211.4 s |
| Mean solve_time, resolved tasks | 279.2 s (n=22) | 255.3 s (n=21) |
| Mean solve_time, unresolved tasks | 414.9 s | 482.2 s |

**How sessions ended**

| Measure | Run4 | Run7 |
|---|---|---|
| Submitted | 22 | 24 |
| Session timeout | 5 | 4 |
| Ended without submit | 3 | 2 |
| Tasks with solve_time > 420 s | 9 | 11 |
| Tasks at ≥ 90% of the time limit | 9 of 30 | 8 of 30 |

**Resolves that ran past 420 s in Run7**

There are 3 Run7 resolves with solve_time > 420 s. Times are the agent clock from `.calls`.
- **rich_4079**, 485 s: its only source edit came at 454 s, then the session ended without submit. This one needed the 8th minute.
- **rich_3521**, 485 s: its only source edit came at 324 s. It would likely still have been in the working tree at a 7-minute cut.
- **fastapi_5077**, 472 s, always-solved: first edit at 173 s, last at 454 s, submit at 464 s. It possibly needed the 8th minute. Run4 solved it in 251 s.

**Tool calls and turns**

| Measure | Run4 | Run7 |
|---|---|---|
| Mean tool calls | 29.6 | 27.6 |
| Median tool calls | 24.5 | 25.5 |
| Total tool calls | 887 | 828 |
| Mean main-agent LLM calls | 31.7 | 30.0 |
| Maximum turn_util | 0.81 | 0.80 |

Two tasks hit 60 calls in each run.

### Inferences
- Temperature 0.7 did not change how much agent time a task consumes on this set; the agent-time sum ratio is 0.998. The 8-minute cap is used almost only by tasks that fail anyway (unresolved mean 482 s). It turned into a resolve only for rich_4079, and possibly fastapi_5077.
- Stratum shift: always-solved tasks got about 28 s faster and sometimes-solved tasks about 16 s slower. With an SD of 139 s on the paired differences, neither shift is reliable.

### Gaps
- Whether fastapi_5077's 173 s patch alone would have passed is unknown; no intermediate patches were scored.

## Q5. Wall-time projection to 129 tasks at 8 minutes and temperature 0.7

### Takeaway
The projection is **about 11.6–12.2 h against the 12 h cap**. The cap-based estimate, which fits the 129-task mix best, is 12.16 h. This matches the earlier ~12.0 h projection for the Run4 prompt at 8 min, again with no headroom. Temperature itself adds nothing measurable; the time risk comes from the 8-minute cap.

### Cited Findings
- **Anchor:** Run4's 129 tasks at 7 min sum to **11.29 h** solve time (10.68 h agent time), mean 315.1 s per task. — `Experiment("0.17_run4").tasks`
- **Projections from that anchor:**

  | Method | Projected total |
  |---|---|
  | Ratio of solve-time sums on this set (Run7/Run4 = 1.025) | **11.57 h** |
  | Mean per-task ratio (1.067) | **12.05 h** |
  | Median per-task ratio (1.115) | 12.59 h |
  | Agent-time ratio (0.998) | 11.27 h |
  | Cap-based: +60 s for each Run4 task at ≥ 90% of the 7-min limit | **12.16 h** |

  - The cap-based figure counts 52 of Run4's 129 tasks as running to the limit (50 have solve_time ≥ 415 s).
  - The solve-time ratio is 1.084 on sometimes-solved tasks and 0.877 on always-solved tasks.
- **Hidden-test timeouts (exit 124, ~300 s each)** occurred on 2 tasks in Run4's 129 and on 2 of Run7's 30. — raw parquets `exit_code`

### Inferences
- Assumptions behind these projections:
  - The 129 local tasks stand in for the leaderboard set.
  - solve_time is the unit the 12 h cap measures; it includes the hidden-test run.
  - Tasks that hit the 7-minute cap in Run4 would use the full extra 60 s at 8 min.
- The 30-task set is the wrong mix for a ratio projection. It is 63% sometimes-solved. The 129-task set holds many never-solved and env_broken tasks, and 52 of 129 ran to the cap in Run4; those tasks consume the extra minute in full. The cap-based 12.16 h is therefore the more realistic figure, and the 11.57 h ratio figure is optimistic.
- Each additional exit-124 test hang adds about 5 minutes. Two such hangs in Run7's 30 tasks (vs 2 in Run4's 129) suggest the hang rate may be higher at 0.7, but n = 2 cannot establish that.
- Run4 at 7 min is the only configuration here that fits under 12 h with margin (about 0.7 h).

### Gaps
- There is no 129-task run at 8 min, so every projection is an extrapolation.
- The leaderboard task count and per-task overhead are unknown.

## Q6. The pre-registered decision rule, item by item

### Takeaway
**Reject temperature 0.7.** Two items pass:
- No always-solved task was lost.
- Tool misuse fell.

Two items fail:
- Mean solve time rose slightly (+8.0 s, within noise but a strict fail).
- The net paired flip is −1, far short of the +3 adoption bar.

### Cited Findings
1. **Lose any always-solved task → PASS.** 11/11 always-solved tasks resolved, 0 lost. — `Experiment("0.17_run7").tasks`
2. **Tool misuse rate above Run4's 2.1% → PASS.**

   | Measure | Run4 | Run7 |
   |---|---|---|
   | Per-task mean `misuse_rate`, on these 30 tasks | 2.12% | 1.66% |
   | Per-task mean `misuse_rate`, all 129 tasks | 2.15% | — |
   | Call-weighted, from `.calls` `is_misuse` | 16/926 = 1.73% | 10/875 = 1.14% |

   - The pre-registered 2.1% corresponds to the per-task-mean definition.
   - Run7's misuse is concentrated: fastapi_14372 3 read_failed, rich_3676 3 malformed_args, rich_3067 2 malformed_args, rich_2725 1 missing_args, rich_3043 1 malformed_args.
   - Source: `.tasks` `misuse_rate`, `.calls` `is_misuse`; definition `TOOL_MISUSE` in src/rethinking_deeply/trace_utilities.py.
3. **Mean solve time raised → FAIL (marginal).** Mean solve_time is 323.4 s vs 315.4 s (+8.0 s). Mean agent time is 296.5 s vs 297.2 s (−0.6 s), and the sign test gives p = 0.36. — `.tasks`
4. **Adopt only at ≥ +3 net paired flips at the same time cost → FAIL.** Net −1 (+3/−4), McNemar p = 1.0. — `.tasks`

### Inferences
- Item 3 fails only on harness test-time overhead (one exit-124 hang) and is within noise. Item 4 is decisive regardless: the run produced no evidence of a gain.
- The confound (7→8 min) works in Run7's favour, since it had more time. The temperature change still did not reach parity in resolves.

### Gaps
- Trace mechanisms behind each flip (exploration breadth, stalls, edits before the cap) are outside this note's scope.
