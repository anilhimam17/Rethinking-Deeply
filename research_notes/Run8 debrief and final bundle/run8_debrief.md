# Run8 (0.17_run8, "V1_run8") debrief vs Run4 and Run7 on the 30-task temp07 set

Sources: `Experiment("0.17_run4" | "0.17_run7" | "0.17_run8")` (`.tasks`, `.calls`, `.steps`) from [src/rethinking_deeply/trace_analysis.py](../../src/rethinking_deeply/trace_analysis.py); raw [experiment_logs/experiment_0.17_run8.parquet](../../experiment_logs/experiment_0.17_run8.parquet); traces [traces/traces_0.17_run8/](../../traces/traces_0.17_run8/); [analysis_logs/solvable_history.parquet](../../analysis_logs/solvable_history.parquet); saved outputs of [notebooks/experiment_analyzer.ipynb](../../notebooks/experiment_analyzer.ipynb) (read from JSON, not re-executed). Scratch scripts were in /tmp/r8 (outside the repo). Thought tokens are estimated with the Run5-note method ([thinking_budget_and_wrong_fixes.md](../Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md)): `thought ≈ completion − 0.26 × tool-arg chars − 25`, main agent only.

## Q0. What changed: one variable or two?

### Takeaway
**Two variables changed, and both ran.** Run8 is the Run4 prompt with temperature 0.2 → 1.0 **and** thinking_budget 1024 → 2048. The traces show thoughts well past 1024 tokens that pile up just under 2048, so the 2048 budget was really enforced. Any Run4 → Run8 difference mixes temperature with thinking budget.

### Cited Findings
- `diff -r submission_0.17_run4 submission_0.17_run8` shows only `configs/sampling.yaml` changed: `temperature: 0.2 → 1.0` and `thinking_budget: 1024 → 2048`. Prompt, eval_config (7 min, 60 calls, 80 turns, 300 s per command) and `max_output_tokens: 8192` are identical. — [submission_logs/submission_0.17_run8/configs/sampling.yaml](../../submission_logs/submission_0.17_run8/configs/sampling.yaml)
- Notebook cell 32 `config_diff(parent, exp)` lists the same two knobs: `root.temperature 0.2 → 1.0`, `root.thinking_budget 1024 → 2048`. — [experiment_analyzer.ipynb](../../notebooks/experiment_analyzer.ipynb)
- **Trace evidence that 2048 was in force.** Main-agent LLM calls on the 30 tasks:

  | Run | Budget | Calls | Max completion | p99 completion | Thought 900–1100 | Thought >1100 | Thought >2000 | Thought 1900–2200 | Max thought |
  |---|---|---|---|---|---|---|---|---|---|
  | Run4 | 1024 | 929 | 8192 | 1322 | 5.3% | 0.2% (n=2) | n=2 | n=0 | 8167 (one degenerate call) |
  | Run7 | 1024 | 895 | 8169 | 1343 | 6.9% | 0.4% (n=4) | n=1 | n=0 | 8144 (one degenerate call) |
  | Run8 | 2048 | 937 | **3085** | **2230** | 1.9% | **3.9% (n=37)** | **n=13** | **n=16** | **2096** |

  — traces, `metrics.completion_tokens`
- **Where thoughts get cut off moves from 1024 to 2048.** "Clean" means the thought ends with `. ! ? : )` or a code fence.
  - Run8 thoughts in the 950–1100 band end clean **13/13 (1.00)**. Run4: 0.19 (n=48). Run7: 0.25 (n=52).
  - Run8 thoughts in the 1900–2200 band end clean only **0.38 (n=16)**. This is the truncation signature at the new cap. — traces

### Inferences
- The user's description ("Run4 prompt with temperature 1.0") is incomplete. Run8 is a two-variable change against Run4, and against Run7 it differs on three: temperature 0.7 → 1.0, thinking 1024 → 2048, and 8 → 7 min with the 35-call prompt line.
- The 2048 cap binds on 1.7% of calls (16/937). The 1024 cap bound on about 5% of calls in Run4/Run7.

### Gaps
- No run isolates temperature 1.0 at 1024 or 2048 at temperature 0.2 on this set, so the two effects cannot be separated.

## Q1. Resolves and paired flips

### Takeaway
**21/30 (0.700) vs Run4 22/30: net −1 (+3/−4), McNemar p = 1.000.** Against Run7 it is a tie, 21 vs 21 (+3/−3, p = 1.000). 21 equals the history expectation (21.09 ± 1.82). All 11 always-solved tasks were resolved. Every flip sits in the sometimes-solved stratum and is consistent with noise.

### Cited Findings
- **Integrity.** The parquet ids equal `analysis_logs/temp07_task_ids.txt` exactly: 30 tasks, 21 resolved. The first 19 ids are sometimes-solved, the last 11 always-solved. — [experiment_0.17_run8.parquet](../../experiment_logs/experiment_0.17_run8.parquet), [temp07_task_ids.txt](../../analysis_logs/temp07_task_ids.txt)
- **Run4 → Run8:** both resolved 18, neither 5. — `.tasks`; `compare.mcnemar_exact`; notebook cell 31
  - Gained: **fastapi_14419, rich_3480, rich_4075**.
  - Lost: **rich_3676, rich_3278, rich_3506, rich_3772**.

  | Group | n | Run4 → Run8 | Gained / lost | p |
  |---|---|---|---|---|
  | Sometimes-solved | 19 | 11 → 10 | +3 / −4 | 1.0 |
  | Always-solved | 11 | 11 → 11 | 0 / 0 | — |
  | fastapi | 14 | 12 → 13 | +1 / −0 | 1.0 |
  | rich | 15 | 9 → 7 | +2 / −4 | 0.688 |
  | requests | 1 | 1 → 1 | 0 / 0 | — |

- **Run7 → Run8:** both resolved 18. — `.tasks`
  - Gained: **fastapi_14419, rich_3480, rich_4075** (the same three as against Run4).
  - Lost: **fastapi_14616, rich_4079, rich_3521**, which are exactly Run7's three gains over Run4.
  - Sometimes-solved 10 → 10. fastapi 13 → 13 (+1/−1). rich 7 → 7 (+2/−2).
- **Run8 loses the same four Run4 resolves that Run7 lost** (rich_3676, rich_3278, rich_3506, rich_3772). Both higher-temperature runs miss all four. — `.tasks`
- **History** (9 runs in solvable_history; Run7 and Run8 are not included). — [solvable_history.parquet](../../analysis_logs/solvable_history.parquet)
  - Expected resolves on this set: **21.09**, Poisson-binomial SD **1.82**. P(X ≤ 21) = 0.588, P(X = 21) = 0.217.
  - Expected discordant pairs between two independent runs: **6.65**. Run4 → Run8 had 7, Run7 → Run8 had 6.
  - History rates of the flipped tasks:
    - Gained: fastapi_14419 0.22, rich_3480 0.60, rich_4075 0.20.
    - Lost vs Run4: rich_3676 0.60, rich_3278 0.60, rich_3506 0.20, rich_3772 0.20.
    - Lost vs Run7: fastapi_14616 0.22, rich_4079 0.40, rich_3521 0.20.
- **Failure modes, Run8 vs Run4:**

  | Mode | Run4 | Run8 |
  |---|---|---|
  | no_patch | 5 | 3 |
  | right_file_wrong_fix | 2 | 3 |
  | partial_files | 1 | 2 |
  | wrong_file | 0 | 1 |

  Run8's patch rate is 0.900 and gold_hit 0.833. — notebook cells 5, 33

### Inferences
- 21/30 is the median outcome for this set. The flip count is what two independent runs of one config produce. There is no resolve signal for temperature 1.0 + thinking 2048 in either direction.
- The four rich losses repeat in both higher-temperature runs. That is weak evidence (n = 2 runs, and rich_3506 and rich_3772 have history rates of only 0.20) that Run4's resolves of these tasks were lucky draws at temperature 0.2, not that temperature hurts.

### Gaps
- One replicate per config. Six to nine flips between two runs of the same config is normal, so nothing below ±3–4 net is interpretable.

## Q2. Timing (decision-critical)

### Takeaway
**Run8 is slower.**
- Solve time: mean **337.4 s vs 315.4 s** (+22.0 s, +7.0%); sum **2.812 h vs 2.628 h** (ratio **1.070**).
- Agent time: mean **328.1 s vs 297.2 s** (+31 s, ratio **1.104**).
- Output tokens: **+10.2%**, with throughput unchanged (~33 s per 1k output tokens).
- Clock cut-offs: **11/30 vs Run4 8/30**.
- Projected 129-task wall time at 7 min: **about 12.1–12.4 h**, at or over the 12 h cap. Run4's anchor is 11.29 h.

### Cited Findings
**Per-task time on the 30 tasks** — `.tasks` `solve_time`, `agent_time_s`

| Measure | Run4 (0.2, 1024, 7 min) | Run7 (0.7, 1024, 8 min) | Run8 (1.0, 2048, 7 min) |
|---|---|---|---|
| Mean solve_time | 315.4 s | 323.4 s | **337.4 s** |
| Median solve_time | 361.5 s | 289.2 s | **397.2 s** |
| Sum of solve_time | 2.628 h | 2.695 h | **2.812 h** |
| Mean agent time | 297.2 s | 296.5 s | **328.1 s** |
| Median agent time | 348.3 s | 286.0 s | **386.9 s** |
| Sum of agent time | 2.476 h | 2.471 h | **2.735 h** |
| Harness overhead, summed | 547 s | 805 s | 278 s (no exit-124 hang) |
| Mean agent time, resolved tasks | 275 s | 250 s | 299 s |
| Mean solve_time, sometimes / always | 356.4 / 244.5 s | 386.4 / 214.5 s | 381.6 / 261.1 s |
| Mean agent time, sometimes / always | 330.3 / 239.9 s | 345.9 / 211.4 s | 370.1 / 255.7 s |
| Mean first source edit | 160 s | 185 s | 193 s |

**Paired comparisons**
- **Run8 vs Run4:**
  - Solve-time sum ratio 1.070. Mean per-task ratio 1.199. Median per-task ratio 1.074.
  - Paired difference: mean +22.0 s, SD 116 s. Slower on 20 tasks, faster on 10; sign test p = 0.099.
  - Agent-time ratio 1.104 (mean +31.0 s).
  - The slowdown hits both strata: solve ratio 1.071 sometimes-solved, 1.068 always-solved.
- **Run8 vs Run7:**
  - Solve-time sum ratio 1.043. Paired mean +14.1 s, SD 136 s, 16 slower / 14 faster, p = 0.86.
  - Agent-time ratio 1.107.
  - The always-solved solve ratio is 1.217. — `.tasks`
- **Always-solved deltas vs Run4 (solve s):**
  - Slower: fastapi_14301 **+318** (111 → 429 s, cut off by the clock with 44 calls although its only edit was at 154 s), fastapi_5077 +138, requests_6644 +118, rich_3043 +87, rich_2943 +65, fastapi_9555 +58, fastapi_14372 +33.
  - Faster: rich_3067 −329 and rich_2725 −273 (both of which Run4 had dragged to ~426 s). — `.tasks`

**Clock cut-offs, counted from traces (termination ≠ submitted)**

| Measure | Run4 | Run7 | Run8 |
|---|---|---|---|
| Session timeout (harness error) | 5 | 4 | **6** |
| ended_no_submit (cut off by the clock, no error string) | 3 | 2 | **5** |
| **Total cut-offs** | **8** | **6** | **11** |
| Agent time ≥ 378 s (90% of 7 min) | 9 | 10 (of the 8-min cap) | **16** |
| time_util ≥ 0.95 | 5 | 6 | **12** |

- Run8 session timeouts: fastapi_14616, rich_3777, rich_3063, rich_3506, rich_3521, rich_3772.
- Run8 ended_no_submit: fastapi_5624, fastapi_9753, fastapi_15589, rich_3480, fastapi_14301. **All 5 are resolves scored from the working tree.**
  - Their last source edits were at 406, 309, 296, 144 and 154 s. Their last calls were at 401–428 s.
  - So the agent kept working after a correct edit until the clock killed it. That is time spent on tasks already won, not lost resolves.
- Sources: `.tasks` `termination`, `harness_error`, `time_util`; `.calls` `edits_source`, `t_call_s`.

**Tool calls, turns, tokens**

| Measure | Run4 | Run7 | Run8 |
|---|---|---|---|
| Mean tool calls | 29.6 | 27.6 | 29.4 |
| Median tool calls | 24.5 | 25.5 | 23.0 |
| Total tool calls | 887 | 828 | 883 |
| Mean main-agent LLM calls | 31.7 | 30.0 | 31.6 |
| Max turn_util | 0.81 | 0.80 | 0.80 |
| Tasks at 60/60 tool calls | 2 | 2 | **0** (max: rich_4075 59, rich_4079 58) |
| Mean completion tokens per task | 8,720 | 8,802 | **9,611 (+10.2% vs Run4)** |
| Sum of completion tokens | 261,586 | 264,072 | **288,325** |
| Thought tokens beyond 1024 | 9,131 (3.5%) | 8,025 (3.0%) | **24,335 (8.5%), ~811 per task** |

**Speed per token, and the thinking cap**
- Per-call LLM latency fit: latency ≈ intercept + slope × output + coefficient × prompt.

  | Run | Intercept | Per 1k output | Per 1k prompt | Total latency / total output |
  |---|---|---|---|---|
  | Run4 | 4.1 s | 28.8 s | −0.33 s | 32.9 s per 1k |
  | Run7 | 4.2 s | 28.3 s | — | 32.9 s per 1k |
  | Run8 | 4.3 s | 28.5 s | — | 33.1 s per 1k |

  Generation speed is unchanged. This matches the earlier ~34 s per 1k figure. — traces, step `elapsed_s` vs `completion_tokens`
- Share of calls at the thinking cap:
  - Run8: **1.7%** (16/937, thought 1900–2200). Calls with thought ≥ 900: 5.9%.
  - Run4: 5.3% in the 900–1100 cap band. Run7: 6.9%.
  - Calls with thought >1100 in Run8: 7.4% of calls on unresolved tasks vs 2.4% on resolved tasks.
  - They concentrate in rich_3278, rich_3506 and rich_3521 (4 each), then rich_3063 and rich_3772 (3 each). — traces
- **Cost accounting.**
  - +26.7k output tokens × 28.5 s/1k ≈ +760 s, or ≈ +25 s per task. The observed agent-time increase is +31 s per task.
  - The extra thought tokens above 1024 (+15.2k vs Run4) account for roughly 430 s (~14 s per task) of that.

**129-task projection at 7 min.** Anchor: Run4, 11.29 h solve and 10.68 h agent, overhead 0.61 h; 50 of 129 tasks at solve ≥ 415 s. — `Experiment("0.17_run4").tasks`

| Method | Projected total |
|---|---|
| Solve-time sum ratio (1.070) | **12.08 h** |
| Median per-task ratio (1.074) | 12.13 h |
| Agent-time ratio (1.104) + Run4 overhead | **12.40 h** |
| Scale only Run4's 79 below-cap tasks by the below-cap ratio 1.274, capped at 430 s | 12.47 h (overstated: regression to the mean) |
| Mean per-task ratio (1.199) | 13.54 h (inflated by fast tasks; not credible under a 7-min cap) |

### Inferences
- The time cost is real and consistent across views: +7% solve, +10% agent time, +10% tokens, +3 clock cut-offs. Every credible projection lands **at or above the 12 h cap**: 12.1–12.4 h, versus Run4's 11.29 h with ~0.7 h margin.
- The sum-ratio figure (12.08 h) is flattered. Run8 happened to have no exit-124 hidden-test hang (overhead 278 s vs Run4's 547 s), while Run4's 129-task anchor includes such hangs. The agent-time figure, 12.40 h, is the cleaner estimate.
- Most of the extra time goes to clock cut-offs on tasks already solved (5 resolved ended_no_submit) and to unresolved rich tasks with long thoughts. It does not buy resolves.

### Gaps
- One 30-task run. The paired solve-time SD is 116 s, so the +22 s mean is not significant (sign test p = 0.099), though it points the same way in every aggregate.
- The 30-task mix is 63% sometimes-solved and not representative of the 129-task set.
- There is no 129-task run of this config.

## Q3. Format health at temperature 1.0

### Takeaway
Format health holds up: the per-task tool misuse rate is **1.72%**, below Run4's 2.1% gate.
- No degenerate 8k-token outputs (Run4 and Run7 each had one).
- No real language drift.
- 2 nudges.
- Weak spots:
  - malformed `edit_file` args: 7 of 30 edit_file calls; 9/30 = 30% misuse counting the 2 edit_failed.
  - chat-template marker leaks: 8 vs 4 in Run4.

Neither weak spot cost a task.

### Cited Findings
- **Tool misuse.** — `.tasks` `misuse_rate`, `.calls` `is_misuse`; notebook cells 18–20

  | Measure | Run4 | Run7 | Run8 |
  |---|---|---|---|
  | Per-task mean misuse_rate (the 2.1% gate's definition) | 2.12% | 1.66% | **1.72%** |
  | Call-weighted misuse | 16/892 (1.79%) | 10/836 (1.20%) | **15/895 (1.68%)** |

  - Run8 misuse by task: rich_4075 6 (4 malformed_args, 1 edit_failed, 1 read_failed); fastapi_9555 3 malformed_args; fastapi_5624 2 malformed_args; rich_3278 1 malformed_args; rich_2943 1 edit_failed; fastapi_14419 1 missing_args; rich_2725 1 missing_args.
- **edit_file specifically.**

  | Run | Misused / edit_file calls | Breakdown |
  |---|---|---|
  | Run4 | 5/27 (19%) | 3 malformed, 1 edit_failed, 1 edit_no_match |
  | Run7 | 6/27 (22%) | 6 malformed |
  | Run8 | **9/30 (30%)** | 7 malformed_args, 2 edit_failed |

  - Notebook cell 20 shows the failure shape: the `old_string` text became a stray argument key.
  - `n_bad_args` (malformed + missing) was 12 in Run8 vs 4 in Run4 and 7 in Run7. Of the 12 rejected calls, 58% are edit_file, spread over 6 tasks. — `.calls`, notebook cell 20
- **Chat-template leaks.**
  - Run8 has 8 messages containing a corrupted thought-channel marker:
    - 3 × `<|channel>thought`: fastapi_15589 step 17, fastapi_14616 step 6, fastapi_5077 step 16.
    - 4 × a stray non-Latin token glued to `thought`, such as `증thought` / `ئەthought`: rich_2725 step 10, fastapi_14301 step 9, requests_6644 step 25, fastapi_14372 step 15.
  - Run8 also has 1 raw tool-call text leak with no parsed call: rich_3480 step 34, `call:read_file{...<|"|>rich/text.py<|"|>...}<tool_call|>`.
  - Run4 had 4 marker leaks in 4 tasks. Run7 had 3 in 2 tasks, plus 1 raw-call leak (fastapi_14873).
  - 7 of Run8's 8 leaking messages still carried a valid tool call. All 8 affected tasks except fastapi_14616 were resolved. — traces, step `message`
- **Language drift: none.** The only non-Latin characters in Run8 messages are those 4 single stray tokens before `thought`, which are template-marker corruption, not prose in another language. (Run7's rich_3506 Japanese characters were legitimate test strings.) — traces
- **Degenerate output.**
  - Max completion was 3,085 tokens. 0 calls reached 8,000 (Run4 and Run7 had 1 each, at 8,192 and 8,169).
  - Messages with a >20-character line repeated ≥ 4 times: 18 in Run8, 11 in Run4, 11 in Run7. These are hand-traced "Wait" loops; long thoughts (≥ 900) average **6.4 "Wait"** in Run8 vs 4.7 in Run4. — traces
- **Nudges and empty turns.**
  - Continuation nudges: 2 in Run8 (rich_3480, fastapi_14301), 2 in Run4, 1 in Run7.
  - LLM calls with no tool call: 20 in Run8 (22 Run4, 26 Run7). One multi-tool call in Run8. — `.tasks` `n_nudges`, traces
- **Repeated identical tool calls** (same function and args):

  | Run | Consecutive repeats | Repeats anywhere in task |
  |---|---|---|
  | Run4 | 9 | 67 |
  | Run7 | 4 | 46 |
  | Run8 | 8 | 55 |

  Run8 top tasks: fastapi_5624 5, rich_3063 5, rich_4075 5. — traces
- **No context-window or sandbox errors.** Max prompt 17,813 tokens; 42 compactions (Run4 36). — notebook cell 5, `.tasks`

### Inferences
- Temperature 1.0 did not break the tool protocol at the task level. The visible costs are more malformed edit_file calls and longer "Wait" loops in thoughts, the latter more likely from the 2048 budget than from temperature.

### Gaps
- The leak and degeneration counts are small (≤ 18 events), so the doubling of marker leaks vs Run4 is not separable from noise.

## Q4. Mechanism per flipped task

### Takeaway
- The 3 gains are rich/fastapi tasks where Run8 edited early enough (126–289 s) and kept the fix minimal.
- The 4 losses vs Run4 split into:
  - 2 over-broad or partial edits that broke hidden tests (rich_3278, rich_3676);
  - 2 clock losses with heavy 2048-token "Wait" thinking (rich_3506, rich_3772).
- The 3 losses vs Run7 are low-rate tasks: two clock losses and one wrong-file edit.

### Cited Findings
Source: Run8 `exp.trace(task)`, raw `prediction` / `test_output_tail`, and thought estimates. "Capped" means thought > 1100.

**Gained vs Run4 (and vs Run7)**
- **fastapi_14419** (history 0.22). Run4 no_patch, session timeout. Run8 edited `fastapi/dependencies/models.py` at 235 s through the Python fallback, adding a `uses_scopes` cached_property on `Dependant`. It verified 4 times and submitted at 327 s. gold_hit partial, but the hidden tests passed (2 passed). 2/23 calls capped.
- **rich_3480** (history 0.60). Run4 right_file_wrong_fix with an exit-124 hidden-test hang. Run8 wrapped `text._spans` in `list(...)` at **both** extend sites (`append` and `append_text`) by 144 s. It then spent 260 s on `l.extend(...)` timeout experiments until the clock cut it off at 405 s: ended_no_submit, resolved from the working tree.
- **rich_4075** (history 0.20). Run4 right_file_wrong_fix with a session timeout. Run8 changed only the `objects = (NewLine(),)` default to `("",)` in `Console.print` and `Console.log`: a minimal two-line patch. It submitted at call 59/60 (402 s) after 6 misuse calls.

**Lost vs Run4**
- **rich_3676** (0.60) → partial_files. Added `notes` to `Stack` in `rich/traceback.py` but stored `__notes__` as a string. The hidden `test_notes` asserts the list (`notes="['Hello', 'World']"`). It did not touch gold's second file, `rich/default_styles.py`. Three edits with a `git checkout` reset between them; submitted at 389 s.
- **rich_3278** (0.60) → right_file_wrong_fix. Changed the regex char class and also deleted the `sgr == "("` skip branch, so `test_decode_issue_2688` fails. It is over-broad (Run5 made the same kind of mistake). 4/25 calls capped, plus 1 malformed edit_file.
- **rich_3506** (0.20) → no_patch, session timeout. It never edited. Steps 7–17 hand-trace `split_cells` with emoji and combining characters. **4/17 calls capped at ~2048**, with 50–70 s gaps between calls. Run4 edited at 320 s and resolved.
- **rich_3772** (0.20) → right_file_wrong_fix, session timeout. A seen-exceptions edit at 233 s, then a rewrite at 337 s that broke `test_rich_traceback_omit_optional_local_flag[...]`. Three repro scripts hit `timeout 15` at 49–186 s. 3/22 calls capped.

**Lost vs Run7 (Run7's gains over Run4)**
- **fastapi_14616** (0.22) → right_file_wrong_fix, session timeout. Edited `dependencies/utils.py` (274–299 s), then switched to `_compat/v2.py` (Run7's winning site) at 380 s. The test tail still shows `is_seq=True` for the Json field. The clock ran out at 423 s mid-verification.
- **rich_4079** (0.40) → wrong_file. Added `Table.__rich_repr__` in `rich/table.py`; gold edits `rich/markdown.py`. 58 calls, no capped calls; submitted at 392 s.
- **rich_3521** (0.20) → no_patch, session timeout. Never edited. 4/21 calls capped; the gaps at 217→294 s and 312→362 s are long thoughts. The same pattern as rich_3506.

### Inferences
- Two losses (rich_3506, rich_3521) and part of a third (rich_3772) look like the 2048 budget at work: long hand-tracing thoughts at ~2048 tokens on rich cell-width and traceback tasks, ending with no edit before the 7-min clock. That supports the earlier finding that more thinking budget turns into time, not resolves.
- The gains do not trace to anything temperature- or budget-specific. They are early, minimal edits on low-rate tasks, consistent with sampling luck.

### Gaps
- There is no counterfactual run at 1024 + temperature 1.0, so the cause of the clock losses (budget vs temperature) is inferred from thought lengths, not tested.

## Q5. Notebook outputs: settings, consistency, misleading cells

### Takeaway
- The notebook ran with `EXPERIMENT = "0.17_run8"` and `PARENT = "0.17_run4"`, and its headline numbers match the parquet and my recomputation exactly.
- Four cells or comments mislead:
  - the "single variable" comment;
  - the "75 shared tasks" table, which is really n = 9;
  - the empty "never solved" cell and the "env-broken: 0" count, both scoped to Run8's 30 tasks;
  - `submitted_rate` 0.633, which reads as failures although 5 non-submits are resolves.

### Cited Findings
Source: notebook cell outputs and the experiment parquet.

**Settings (cell 2):** `EXPERIMENT = "0.17_run8"`, `PARENT = "0.17_run4"`. The comment reads "the run this one changed a single variable against", but cell 32 shows two knobs changed.

**Headline (cell 5)**
- n_tasks 30, resolved 21, resolve_rate 0.7, session_timeouts 6, context_errors 0.
- median_tool_calls 23.0, median_agent_time_s 386.9, total_solve_time_h 2.81.
- patch_rate 0.9, gold_hit_rate 0.833, submitted_rate 0.633, tool_count_match 29/30.
- These all match my recomputation: 21, 2.812 h, median agent 386.9 s, 6 timeouts.

**Other matching cells**
- Cell 6 audit: enforced limits 60 / 7.0 / 80 / 300 match eval_config. The only flag is a derived vs harness tool-count mismatch on fastapi_15589 (harmless).
- Cell 31 `compare`: all 30, 0.733 → 0.700, both 18, +3/−4, p = 1.000; rich +2/−4, p = 0.688. Matches.
- Cell 34 `flip_table`: the same 7 flip ids as above.

**Misleading cells**
- **`submitted_rate` 0.633 (cell 5) and the termination crosstab (cell 9).** 5 resolved tasks are labelled `ended_no_submit`; they are clock cut-offs scored from the working tree, not failures. This is the known label issue.
- **Cell 34 Run4 terminations.** rich_3480's Run4 termination shows `submitted`, but its hidden test run was exit 124. That hang is unlabelled (known issue).
- **Cell 37.** The markdown says the table restricts runs to "the 75 tasks they all share". The output is the intersection with Run7 and Run8, so **n = 9**. On it, Run8 8/9 vs Run4 7/9 is not meaningful.
- **Cells 38 and 40.**
  - `env` is computed from Run8's 30-task frame only, so cell 38 prints "env-broken: 0". The 129-task bucket table (85 never / 21 sometimes / 23 always) therefore counts the 42 env-broken tasks as "never".
  - Cell 40 ("solvable tasks no run has ever resolved") is empty only because none of those tasks are in Run8's 30. It does not mean there are no never-solved tasks.
- **Cell 42.** The drill-down prints `read_file: nan` because the display omits read_file arguments. The lines are cosmetic, not missing data.
- **Cell 36 `summary_table`.** It mixes 30-, 75- and 129-task runs in one table. Rates are comparable only within the same task set.

### Inferences
- None of the misleading cells changes the headline. The two that could mislead a decision are the "single variable" framing and the n = 9 "shared tasks" chart, which flatters Run8 (89% vs 78%).

### Gaps
- None.

## Q6. Verdict: does Run8's config beat Run4?

### Takeaway
**No.**
- **Resolves:** 21 vs 22 (net −1, p = 1.0). It matches history (21.09) and ties Run7. No stratum or repo shows a gain beyond noise.
- **Time:** it costs **+7% solve time and +10% agent time**, 3 more clock cut-offs, and +10% output tokens. That projects to **~12.1–12.4 h on 129 tasks**, over the 12 h cap. Run4 projects to 11.29 h.
- **Format health** is fine at temperature 1.0, so format is not the reason to reject it. Time and the absence of any resolve gain are.

### Cited Findings
- Resolves and flips: Q1 (`.tasks`, `mcnemar_exact`, solvable_history).
- Timing and projection: Q2 (`.tasks`, traces; Run4 anchor 11.29 h).
- Format: Q3 (`.calls`, traces).
- Earlier evidence: the thinking 2048 vs 1024 configurations gave identical resolved sets on 42 shared tasks, and ~25 s per task more on average. — [thinking_budget_and_wrong_fixes.md](../Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md)
- Run7 (temperature 0.7) was rejected at the same 21/30 (+3/−4 vs Run4). — [Run7 temperature trace review.md](../../reports/Run7%20temperature%20trace%20review.md), [outcomes_and_timing.md](../Run7%20temperature%20trace%20review/outcomes_and_timing.md)

### Inferences
- Against the Run7 decision rule:
  - Always-solved lost: 0, **pass**.
  - Misuse 1.72% < 2.1%, **pass**.
  - Mean solve time raised (+22 s), **fail**.
  - Net flips ≥ +3: −1, **fail**.
- The safe final bundle on this evidence remains Run4 (temperature 0.2, thinking 1024, 7 min). Run8's config would risk the 12 h cap with no measured gain.
- Two higher-temperature runs (0.7 and 1.0) both landed at 21/30 and both lost the same four Run4 rich resolves. Run4's 22 is probably slightly lucky, and temperature does not explain that either way.

### Gaps
- The effects of temperature 1.0 and thinking 2048 are confounded. A 1024-budget temperature-1.0 run would be needed to say whether temperature alone is time-neutral. There is no time left for that before the final decision.
- The leaderboard task count and per-task overhead are unknown, so the 12 h projections assume the 129 local tasks stand in for the leaderboard set.
