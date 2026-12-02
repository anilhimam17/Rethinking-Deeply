# LB notebook timeout: diagnosis and wall-time margins for candidate final bundles

Method and conventions (apply to every section):
- "Local wall time" = sum of `solve_time` over tasks in `experiment_logs/experiment_<run>.parquet`. That is the unit the repo's earlier notes compare with the 12 h cap. `solve_time` = agent session + patch extraction + Phase 2 hidden-test run. vLLM start and model load are **not** in it.
- Shorter-cap projection (mechanical truncation): a task whose agent time is above cap C + 5 s is set to C + 5 s + its timeout overhead. That is its own overhead if it already timed out, otherwise the run's median timeout overhead of 9–22 s. All other tasks are unchanged. This assumes behaviour before C does not change. It is slightly conservative, because a timed-out task's last trace step comes before the real cut-off.
- Scaling 75- and 30-task runs to 129: projected_129(C) = Run4_129(C) × [run(C) / Run4(C) on the same tasks]. This is the ratio method. A naive ×129/75 is also shown. The 75-task set is a strict subset of the 129, and Run4 is 3.7% faster on it (310 s vs 322 s mean), so naive scaling understates by about 1.5%.
- Computation scripts: `/tmp/lbt/a.py`, `b.py`, `c.py`, `d.py` (they read only the parquets and traces through `Experiment`). All numbers below come from those scripts unless another source is linked.

## 1. What the 12 h covers, the hidden task count, and other overheads

### Takeaway
The repo's harness reference does not describe the 12 h cap, the hidden task count, or vLLM start and model load times. The cap and its "whole submission errors" rule come from the project's own notes. Local `solve_time` already includes container setup after the agent stops and the Phase 2 hidden-test run, up to about 300 s per test timeout. It does not include server start or model load. The LB task count is unknown, so every LB statement below is relative to "local-129 equivalents".

### Cited Findings
- All tasks must finish within the 12 h cap or the whole submission errors. — [progress/competition_tuning_discussion.md](../../progress/competition_tuning_discussion.md); [AGENTS.md](../../AGENTS.md)
- Pipeline: Stage 1 `scripts/inference.py` starts the vLLM server (TP=4 on 4×L4, `gpu_memory_utilization` 0.80, `max_model_len` 32768, LoRA enabled) and runs each task. For each task: Container A bootstrap (wheels, snapshot extract, `pip install -e`, cached test deps, baseline commit), then the agent loop, then patch extraction. Stage 2 `scripts/metric.py` `score()` runs `verify_task` in a fresh Container B: bootstrap again, 4-pass patch apply, test-file reset, test_patch, pytest with JUnit. — [progress/competition_harness.md §3.1, §4, §8](../../progress/competition_harness.md)
- Container setup is excluded from the agent's time budget: the agent clock starts only after bootstrap. It still costs wall time. — [competition_harness.md §7.1 TIP](../../progress/competition_harness.md)
- The harness doc gives no duration for vLLM start or model load, gives no hidden task count, and does not say whether Stage 2 runs inside the 12 h notebook clock. — [competition_harness.md](../../progress/competition_harness.md) (absent)
- The LB task count is unknown. — [research_notes/Gemma 4 agent report milestones/v1_single_agent.md](../Gemma%204%20agent%20report%20milestones/v1_single_agent.md); [progress/v3_endgame_plan.md](../../progress/v3_endgame_plan.md)
- Only `timeout_seconds`, `max_tool_calls`, `max_time_minutes` and `max_turns` are read from `eval_config.yaml`. The `verification_timeout_seconds: 300` key in every bundle is therefore likely inert. — [competition_harness.md §2 / §7.1](../../progress/competition_harness.md); [v2_and_methodology.md](../Gemma%204%20agent%20report%20milestones/v2_and_methodology.md)
- Per-command timeout = min(300 s, remaining session time), so a tool call cannot outlive the session. The Phase 2 pytest runs with `-o timeout=0`, yet hidden-test runs end with exit 124 at about 300 s locally. — [competition_harness.md](../../progress/competition_harness.md); scripts
- Local overhead (`solve_time` − agent time) in Run4: 0.61 h over 129 tasks. The median is 3.6 s for a submitted session and 17.3 s for a timed-out one. 2 tasks had exit-124 hidden-test timeouts costing 0.17 h together. Similar figures: Run3 0.67 h with 2 exit-124 tasks (0.18 h); vanilla_run3 0.64 h with 3 tasks (0.25 h). — scripts `/tmp/lbt/a.py`, `/tmp/lbt/d.py`
- Kaggle code competitions re-run the submitted notebook on held-back test data, and runtime limits are set per competition. — [fast.ai forum, "Kaggle Code Competitions"](https://forums.fast.ai/t/kaggle-code-competitions/103660) (secondary). Kaggle's own docs page ([kaggle.com/docs/competitions](https://www.kaggle.com/docs/competitions)) did not render for fetching, so the error semantics could not be confirmed from a primary source.

### Inferences
- LB wall time ≈ S (vLLM start + model load + notebook setup) + N_LB × (mean per-task time) + possibly Stage 2. S is a fixed cost that eats margin. A guess of 10–20 min for loading a W4A16 31B model on 4×L4 is not measured anywhere in the repo.
- If Stage 2 verification runs outside the notebook clock on the LB, the LB is about 5% faster than the local sum (0.61 of 11.29 h is overhead, mostly Container B). If it runs inside, the two match. Either way, exit-124 hidden-test runs can add about 300 s per affected task, and this does not depend on the bundle's cap.

### Gaps
- Hidden task count (and the public/private split): not in the repo, and no public source was found.
- vLLM start and model load time: not logged in the repo's traces or parquets.
- Whether Kaggle's 12 h covers Stage 2 scoring: not stated.
- The exact error string for V1_run6 ("error") vs V1_run9 ("notebook timeout"): V1_run6's error type is not recorded in the repo.

## 2. What Run4@7 finishing once and timing out once implies about LB variation and slowdown

### Takeaway
The LB evidence contradicts itself unless LB wall time varies by roughly 8% or more between submissions. Bundles projecting to 11.5–12.2 local-h finished, while Run4@7 (11.29 local-h) once timed out. The V1_run9 timeout needs an LB/local factor f ≥ 1.063. The 0.15_run1 finish needs f ≤ 0.98 (≤ 1.00 naive). Treat the LB as a 0.95–1.10+ multiplier on local time, with an unknown upper tail.

### Cited Findings
- LB history and outcomes as given in the assignment, cross-checked against [progress/experiment_runs.md](../../progress/experiment_runs.md). An identical `0.17_run1` zip scored 0.17 and then 0.12, so LB score noise is ≥ 0.05.
- Local-129 wall time (actual, or projected at the bundle's LB cap):

| LB submission | Cap | Local-129 wall time (ratio / naive) | LB outcome | Implied f (S = 0) |
|---|---|---|---|---|
| 0.15_run1 | 7 | 12.20 / 12.01 h (75 tasks) | finished (0.15) | ≤ 0.984 (≤ 0.999) |
| vanilla_run2 | 7 | 12.05 / 11.87 h (75 tasks) | finished (0.12) | ≤ 0.996 (≤ 1.011) |
| 0.17_run3 | 7 | 11.74 h (actual, 129) | finished (0.13) | ≤ 1.022 |
| 0.17_run1 | 7 (local traces ran at 8 and were truncated at 7) | 11.68 / 11.50 h | finished twice (0.17, 0.12) | ≤ 1.027 (≤ 1.043) |
| 0.17_run4 | 7 | 11.29 h (actual, 129) | finished once (0.13); V1_run9 notebook timeout | ≤ 1.063 once; **≥ 1.063** once |
| V1_run6 (Run4 @ 8) | 8 | ~12.0–12.2 h projected | error | ≥ ~0.98–1.0 if this was a timeout |

  — scripts `/tmp/lbt/b.py`. The V1_run6 projection comes from [research_notes/Run7 temperature trace review/outcomes_and_timing.md](../Run7%20temperature%20trace%20review/outcomes_and_timing.md) and [progress/experiment_runs.md](../../progress/experiment_runs.md).
- Agent stochasticity alone: paired per-task `solve_time` differences between similar 7-min configs give a per-run per-task SD of about 62–82 s. That makes the SD of a 129-task sum **about 0.19–0.26 h (1.7–2.3%)**. Pairs measured: Run3 vs Run4 0.20 h; Run2 vs Run4 0.23 h; vanilla1 vs vanilla2 0.19 h; Run7/Run8 vs Run4 0.25–0.26 h. — `/tmp/lbt/c.py`
- Earlier repo notes already flagged 129-task runs using 94–98% of the cap (Run4 11.29 h, Run3 11.74 h), with timed-out sessions taking about half of evaluation time. — [v1_single_agent.md](../Gemma%204%20agent%20report%20milestones/v1_single_agent.md); [experiment_debrief/trace_0.17_run3.md](../../experiment_debrief/trace_0.17_run3.md)

### Inferences
- On the LB, f ranged from ≤ 0.98 (0.15_run1) to ≥ 1.063 (V1_run9): a spread of at least about 8%, or 6.4% with naive scaling. With S > 0 both bounds fall: for S = 0.25 h, f ≤ 0.963 and f ≥ 1.041. The spread stays about 8%.
- An 8% spread is about 0.9 h on 11.3 h, roughly 4 SD of the agent-only noise (0.2 h). So most of the variation is not the agent's sampling. More likely sources are LB infrastructure: node or GPU speed, Docker and container I/O, vLLM throughput, and contention near the deadline. V1_run9 was submitted on the final day. These causes are inferred, not observed.
- Run4@7 has about 0.71 h (6%) of nominal margin. That has proven insufficient: the same zip produced one finish and one timeout. Any final bundle should project at or below about 11.29/1.10 ≈ 10.9 local-h to survive a run 10% slower than local, and lower still for safety.
- Run4@8 erroring fits this picture: with no headroom, it fails at any f ≥ about 1.0.

### Gaps
- Only 6–7 LB outcomes with binary finish/fail, so f's distribution cannot be estimated. The tail beyond 1.063 is unbounded by the data.
- Whether V1_run9's LB task set or task order differed from earlier submissions: unknown.

## 3. Projected local 129-task wall time and margin for each candidate

### Takeaway
Only Run4-prompt runs (0.17_run2/3/4, vanilla_run3) cover all 129 tasks. Run4 is the preferred base. At 6 min, the Run4 prompt projects 10.71 h (12/T = 1.12× tolerated slowdown). At 5 min it projects 9.60 h (1.25×). 0.17_run1 as-is (11.68 h, 1.03×) and 0.15_run1 as-is (12.20 h, 0.98×) have less margin than the Run4@7 bundle that just timed out.

### Cited Findings
Run4 itself (129 tasks, truncation): 7 min 11.29 h (actual); 6 min 10.71 h (62 tasks run to ≥ 359 s, mean 299 s/task); 5 min 9.60 h (74 tasks ≥ 299 s, mean 268 s/task). Cross-checks with other 129-task runs at 6 / 5 min: Run3 11.06 / 9.91 h; Run2 10.15 / 9.21 h; vanilla_run3 (126 tasks) 11.31 / 10.19 h. — `/tmp/lbt/b.py`

| Candidate | Basis | Local-129 projection (ratio / naive) | Margin to 12 h (S = 0) | Max tolerated f = 12/T | Survives f = 1.063 (V1_run9)? | Survives f = 1.10? |
|---|---|---|---|---|---|---|
| (a) 0.17_run1 as-is (7 min, 50 calls, thinking 2048) | 75 tasks; traces ran at 8 min, truncated to 7 | 11.68 / 11.50 h | 0.32 h | 1.027 (1.043) | No | No |
| (b) Run4 prompt, 6 min, temp 0.2 | 129 (Run4) | **10.71 h** | 1.29 h | **1.120** | Yes (11.38 h) | Yes (11.78 h) |
| (c) Run4 prompt, 5 min | 129 (Run4) | **9.60 h** | 2.40 h | **1.250** | Yes | Yes (10.56 h) |
| (d) 0.17_run1 at 6 min | 75 tasks, truncated from 8 | 10.89 / 10.74 h | 1.11 h | 1.102 (1.117) | Yes (11.58 h) | Marginal (11.98 h) |
| (e) Run8 config at 6 min (temp 1.0, thinking 2048) | 30 tasks, ratio 1.036 vs Run4 | 11.10 h (±~0.8 h, 30-task SE) | 0.90 h | 1.081 | Yes, barely (11.80 h) | No |
| (f) 0.15_run1 as-is (7 min, thinking 4096) | 75 tasks | 12.20 / 12.01 h | −0.20 h | 0.984 (0.999) | No | No |
| (ref) Run4 @ 7 (V1_run9 bundle) | 129 actual | 11.29 h | 0.71 h | 1.063 | Timed out | No |

- Ratios against Run4 on the same tasks, by cap (7 / 6 / 5 min): 0.17_run1 1.034 / 1.017 / 1.020; 0.15_run1 1.080 / 1.076 / 1.067; Run8 1.071 / 1.036 / 1.015 (30 tasks); Run7 (temp 0.7) 0.969 / 0.935 / 0.928; vanilla_run2 1.068 / 1.048 / 1.038. — `/tmp/lbt/b.py`
- Run8's 30-task ratio carries about a 7% standard error: per-task paired-difference SD 116 s / √30 ≈ 21 s, against a mean of about 300 s. Run7 (temp 0.7) at 0.969 and Run8 (temp 1.0, thinking 2048) at 1.071 bracket Run4 on the same 30 tasks. — `/tmp/lbt/c.py`
- The 0.17_run1 LB zip says 7 min in `eval_config.yaml`, but its prompt still says the clock "stops at 8 minutes". Its LB behaviour is therefore exactly the 8-min local behaviour cut at 7, so projection (a) is mechanically exact apart from noise. The Run4 prompt hard-codes "7-minute wall clock … about 35 calls". — [submission_logs/submission_0.17_run1/prompts/system.md](../../submission_logs/submission_0.17_run1/prompts/system.md); [submission_logs/submission_0.17_run4/prompts/system.md](../../submission_logs/submission_0.17_run4/prompts/system.md)

### Inferences
- Truncation is an upper bound on time if the prompt's budget line is updated. An agent told "6-minute" should submit earlier, not later. Behaviour changes therefore do not threaten the time projections for (b)–(e).
- Subtract S from each margin. With S = 0.25 h, (b) tolerates f ≤ 1.097 and (c) f ≤ 1.224.
- (a) and (f) are now riskier than the bundle that just timed out. Their past LB finishes came from favourable runs (f ≲ 1.0).

### Gaps
- No 129-task local run exists for 0.17_run1, 0.15_run1 or Run8, so (a), (d), (e) and (f) rest on 75- or 30-task scaling.
- No local run at 6 or 5 min exists. All shorter-cap numbers are truncations.

## 4. Resolve cost of a shorter cap

### Takeaway
Cutting from 7 to 6 min costs Run4 at most 2 of 35 resolves (−1.6 pp on 129) and costs 0.17_run1 none of 22. Cutting to 5 min costs Run4 up to 9 of 35 (−7.0 pp) and 0.17_run1 2 of 22 (−2.7 pp). The 6-minute loss is far below LB noise (≥ 0.05). The 5-minute loss is material.

### Cited Findings
Counted over resolved tasks only. "Submitted after X" means the `submit_patch` call time, or session end if never submitted. "Last edit after X" means the last source edit came after X, so the patch at time X differs from the final patch. That is the real loss condition, since an unsubmitted working tree is still scored.

| Run (resolved) | submit > 300 s | submit > 360 s | last edit > 300 s | last edit > 360 s | last edit > 420 s |
|---|---|---|---|---|---|
| 0.17_run4 (35/129) | 12 | 8 | **9** | **2** (rich_3676, rich_2725) | 0 |
| 0.17_run1 (22/75, 8-min traces) | 6 | 4 | **2** (fastapi_5077, fastapi_5624) | **0** | 0 |
| 0.17_run3 (36/129) | 11 | 8 | 9 | 3 | 0 |
| 0.17_run2 (34/129) | 9 | 6 | 6 | 4 | 0 |
| 0.15_run1 (20/75) | 5 | 4 | 3 | 2 | 0 |
| 0.17_run8 (21/30) | 12 | 9 | 4 | 1 (fastapi_5624) | 0 |
| vanilla_run2 (18/75) | 3 | 1 | 1 | 0 | 0 |

— `/tmp/lbt/c.py`
- Estimated loss, as an upper bound from "last edit after cap": at 6 min, 2–4 of 34–36 across the 129-task Run2/3/4 runs (1.6–3.1 pp). At 5 min, 6–9 (4.7–7.0 pp). Run4: 35 → 33 (0.271 → 0.256) at 6 min; 35 → 26 (0.202) at 5 min. On the 75-task subset, Run4@6 keeps 22/75 because both lost tasks lie outside it, and 0.17_run1@6 also keeps 22/75. Run8@6 keeps 20/30, and Run4@6 on the same 30 also keeps 20/30. — `/tmp/lbt/c.py`, `/tmp/lbt/d.py`
- In 0.17_run1, `fastapi_14851` resolved with no source edit. It resolves even with an empty patch, so it is not a real loss in any candidate. — `/tmp/lbt/d.py`; [progress/experiment_runs.md](../../progress/experiment_runs.md)
- The eighth minute converted about 1 task in 30 locally. — [progress/experiment_runs.md](../../progress/experiment_runs.md)

### Inferences
- The losses are an upper bound: an earlier partial patch can still pass. They are also behaviour-blind: an agent told the real budget may finish sooner.
- The 0.17_run1 prompt ("stop at Call 24 or 5 minutes") finishes resolves earlier than the Run4 prompt. That is why it loses nothing at 6 min.

### Gaps
- LB loss cannot be measured. Local resolve counts are on the 87 solvable tasks plus the env-broken tasks: 42 in the 129-set, 33 in the 75-set.

## 5. Ranking: chance of finishing vs expected resolve rate

### Takeaway
**Safest bundle that keeps most of the resolve rate: the Run4 prompt at 6 min (temp 0.2, thinking 1024, 60 calls / 80 turns), with the prompt budget line changed to "6-minute … about 30 calls".** It projects 10.71 local-h, tolerates a 12% LB slowdown (about 10% with startup), and loses at most 2 of 35 local resolves. The Run4 prompt at 5 min is the maximum-safety hedge (25% slowdown tolerated) at up to −7 pp. 0.17_run1@6 is a close alternative to (b): equal local rate on the 75, 10–12% tolerance, but only 75-task timing evidence.

### Cited Findings
Ranked by tolerated LB slowdown f = 12/T (higher is safer), alongside the local resolve rate after truncation:
1. (c) Run4 @ 5: f ≤ 1.25; 26/129 (0.202), ~0.30 solvable
2. (b) Run4 @ 6: f ≤ 1.12; 33/129 (0.256), ~0.38 solvable
3. (d) 0.17_run1 @ 6: f ≤ 1.10–1.12; 22/75 (0.293), same as Run4@6 on those 75
4. (e) Run8 @ 6: f ≤ 1.08 ± ~0.08; 20/30, same as Run4@6 on those 30
5. (ref) Run4 @ 7: f ≤ 1.063 (has timed out); 35/129 (0.271)
6. (a) 0.17_run1 @ 7: f ≤ 1.03–1.04; 22/75
7. (f) 0.15_run1 @ 7: f ≤ 0.98–1.00; 20/75 (0.267), and on the same 75 below Run4's 22

— sections 3–4 above; `/tmp/lbt/b.py`, `/tmp/lbt/c.py`

### Inferences
- Expected score ≈ P(finish) × rate. A timeout scores nothing for the submission. A 1.6 pp loss is invisible against ≥ 0.05 LB noise, while Run4@7's observed finish rate is 1 of 2. On that basis (b) dominates (ref), (a) and (f). (c) is worth taking only if the second final slot is meant purely as insurance.
- Suggested final pair: (b) Run4 @ 6 as the primary and (c) Run4 @ 5 as the hedge. Alternatively, use (d) 0.17_run1 @ 6 as the second pick for prompt diversity at similar risk. If the 0.17_run1 prompt is reused at 6 min, update its stale "8 minutes" line to keep the time claim honest. Truncation already bounds its time.
- Do not pick (e). Its 30-task timing evidence is the weakest, temperature 1.0 and thinking 2048 add about 7% time at 7 min, and its rate is no better.

### Gaps
- None of (b)–(e) has run on the LB in its exact form. A same-day LB finish check is the only direct test, if a slot remains.
- P(finish) cannot be computed numerically from 6–7 binary LB outcomes. The ranking is by margin, not by a fitted probability.
