# Thirteen milestones trace a plateau nothing broke

**The report should tell one story: a 4-bit Gemma 4 31B agent under a 7-minute, 12-hour-total budget hit a capability plateau early, and none of the three levers tried (prompting, sub-agents, LoRA fine-tuning) moved it beyond measured noise.** Thirteen milestones carry that story. Two set up the problem: the harness constraints and the measurement method. Six V1 single-agent runs, from the LB 0.15 baseline to the "Run C" prompt that became the final base, resolve **20–22 of the same 42 solvable tasks** and **34–36 of 87** on the full dev set. Two V2 sub-agent runs either matched V1 exactly or lost tasks and overran the 12-hour cap. One noise measurement showed that an identical zip scored **0.17 and then 0.12** on the leaderboard. Two V3 milestones covered a rejection-sampling LoRA that halved held-out loss but resolved **33/87 against 35/87** and ran **13% slower**. The last milestone is an endgame of time-cap and temperature probes that ended with the final pick: the Run4 prompt at T 0.2, no adapter, no sub-agents. The paper's real contribution is mechanism, not score. Localisation was solved (88–93% of solvable tasks read the gold file). The losses come from incomplete fixes in the right file and from clock-outs, and the model ignores process instructions about clocks, call counts and argument formats. Before writing, resolve five open items: the V1_run6 LB result is still pending; the notebook and the logs disagree on the LoRA base checkpoint and epoch count; several analyzer termination labels are wrong; the noise band is stated as ±2 in one place and ±4 in another; and no training loss curve exists in the repo. For layout, use plain `article` in two-column mode with a small custom `agentreport.sty` that copies the Gemma 4 report's measured typography. Do not use the `googledeepmind` class's logo and copyright options. Nothing below has been compiled, because no TeX distribution is installed locally.

## The thirteen milestones, in order

The table gives the ordered list. Runs overlapped in time (the V2 analyzer runs used the 0.17_run1 prompt and ran alongside the V1 scale-up), so the order follows the lineage of the bundles rather than strict calendar order. Dates come from trace timestamps and git history ([V1 notes §1][v1n]; [V2 notes Q6][v2n]; [V3 notes][v3n]).

| # | Milestone | Dates (2026) | Runs | Headline | Paper section |
|---|---|---|---|---|---|
| 1 | Problem setting and harness constraints | before 3 Nov | n/a | 1 model, 32k context, 7 min / 60 calls per task, 12 h total | §2 |
| 2 | Measurement method and the local dev set | built 3–23 Nov | analyzer, all runs | 129 tasks, 42 env-broken, 87 solvable; paired flips + McNemar | §3 |
| 3 | Baseline single agent | 3 Nov | 0.15_run1 | 20/75, 20/42 solvable, LB 0.15 | §4.1 |
| 4 | Best-LB prompt | 5–6 Nov | 0.17_run1 | 22/75, 22/42, LB **0.17** (best of project) | §4.1 |
| 5 | V2 early analyzer sub-agent | logged 5 Nov, debriefed 20 Nov | vanilla_run1, vanilla_run2 | 22/75 (identical set) and 18/75 (−4), LB 0.12 | §5.1 |
| 6 | Scale-up to 129 tasks, thinking 1024 | 13–14 Nov | 0.17_run2 | 34/129, 34/87 | §4.2 |
| 7 | Prompt additions ("Run3") | 16 Nov | 0.17_run3 | 36/129, 36/87, LB 0.13 | §4.2 |
| 8 | Evidence-driven pruning ("Run C") | 20–21 Nov | 0.17_run4 | 35/129, 35/87, LB 0.13; final base | §4.3 |
| 9 | V2 late verifier sub-agent | 23 Nov | vanilla_run3 | 34/126, −1 vs parent, overran 12 h | §5.2 |
| 10 | Leaderboard noise floor | ~23 Nov | V1_run5 | identical 0.17 zip scored 0.12 | §3.3 / §4.4 |
| 11 | V3 plan, SFT data, training and adapter plumbing | 23–28 Nov | Lora_0, Lora_1 | 65 traces from 37 tasks; loss 0.1226 → 0.0589 | §6.1–6.3 |
| 12 | V3 LoRA evaluation | ~29 Nov | v3_run1_lora16 | 33/87 vs 35/87, +13% time | §6.4 |
| 13 | Endgame probes and final picks | 29 Nov – 2 Dec | 0.17_run5, 0.17_run7, V1_run6 | 14 vs 14 /30; 21 vs 22 /30; V1_run6 pending | §7 |

### Milestone 1 sets the harness as the true opponent

Each task is a Python repository frozen at a base commit plus a GitHub issue. The agent's `git diff` is applied in a fresh verification container together with the hidden `test_patch`. A task is **resolved only if pytest exits 0, the JUnit XML shows passed > 0 with zero failures and zero errors, and every FAIL_TO_PASS and PASS_TO_PASS test passes without being skipped**. Score is resolved over total ([harness §8.2][harness]; [AGENTS.md][agents]). The harness extracts the patch with `git add -N . && git diff`, so untracked files in `/workspace` enter the patch, and an unsubmitted working tree is still scored. Edits to protected files (`tests/`, `test_*.py`, `conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini` and others) are reset before scoring ([harness §8.1, §8.2.3][harness]). A submission is a purely declarative YAML bundle resolved against closed registries. No competitor Python runs. Every agent must declare the single base model `gemma-4-31b-it-qat-w4a16-ct`. It is served by vLLM on 4 × L4 with tensor parallelism 4, `max_model_len` 32,768 and up to 8 LoRA adapters of rank ≤ 128. **Prompt tokens plus `max_output_tokens` must fit in 32,768 on every call**, or the task dies with `ContextWindowExceededError` ([harness §2–3][harness]).

Budgets come only from four `eval_config.yaml` keys. The project ran **7 minutes, 60 tool calls, 80 turns and 300 s per command**, and the whole evaluation must finish within **12 hours** or the submission errors ([AGENTS.md][agents]). The sandbox is offline, with 4 GiB RAM and 2 vCPUs. `read_file` returns 150 lines or 10,000 characters, and command output is truncated at 5,000 characters. Context compaction is fixed by the harness (`compaction_interval 5`, `overlap_size 2`, `token_threshold 14336`) and cannot be controlled from the bundle. The harness injects up to three continuation nudges, and `submit_patch` and `get_status` are free ([harness §5–7][harness]). One inference frames the whole paper. At the ~10 s per call stated in the prompts, 60 calls take about 600 s, more than the 420 s clock. **The wall clock, not the call budget, is the binding per-task constraint, and the 12-hour cap is the binding global one** (129 tasks × ~5.3–5.5 min ≈ 11.3–11.9 h) ([V2 notes Q2][v2n]).

Caveats for this section: the description comes from the project's own harness reference, not from the Kaggle page or the upstream code. The leaderboard task count and its compaction settings are unknown, and the prompt gotcha (no curly braces, because ADK substitutes `{name}` from session state) belongs in an implementation-notes paragraph. Suggested visuals: a **two-container lifecycle diagram** (Container A extracts the snapshot, sets up the hermetic test environment and runs the agent; Container B rebuilds, applies the patch with a 4-pass applier, resets protected files, applies `test_patch` and runs pytest), and a **constraints table** (model, context, per-task budgets, global cap, sandbox, tool limits, compaction).

### Milestone 2 defines what counts as signal

The local dev set has **129 tasks (67 fastapi, 48 rich, 13 requests, 1 httpx)**. The early runs used a 75-task subset (56/13/5/1). **42 tasks cannot pass locally whatever the patch**: 34 fastapi tasks whose hidden tests import `inline_snapshot` or `dirty_equals` (not installed), and 8 requests tasks that end in about 190 test errors. That leaves **87 solvable tasks on the 129-task set and 42 on the 75-task subset** ([V2 notes Q3][v2n]). In code, a task is env-broken when some run shows a missing third-party module or at least 100 errors **and no run ever resolved it**. The flag is pooled over every parquet, so it could shrink as runs are added ([trace_analysis.py][ta]). The analyzer turns each run (harness parquet, ATIF traces and the archived bundle) into task, call and step frames. It assigns a termination state (`submitted`, `session_timeout`, `ended_no_submit`, `tool_budget`, `context_window`, `sandbox_error`) and a failure mode, checked in order: `resolved`, `env_broken`, `no_patch`, `wrong_file`, `partial_files`, `right_file_import_error`, `right_file_wrong_fix`, judged against the gold patch's non-test files. It also detects compaction as a prompt dropping below 80% of the previous call ([V2 notes Q4][v2n]). The test suite currently shows **31 passed and 1 failed**: the vanilla_run3 tool-count reconciliation fails on three tasks ([V2 notes Q4][v2n]).

The protocol is one variable per run against a named parent, compared with paired flips and an exact two-sided McNemar test on the discordant pairs. The weakness is statistical power. With 8–9 flips per run pair on 87 tasks, only a net effect of about 6–7 tasks could reach significance, so **almost every comparison in the project is "not significant" by construction** ([V2 notes Q4][v2n]). The measured local noise: across run2/3/4, 13 of 87 solvable tasks (15%) are solved in some runs and not others, and one run's total has a standard deviation of about **2.1 tasks (0.024 on the solvable rate)** ([Run4 debrief §7][d4]). Compute shaped the design. A 129-task run takes about 11–12 wall-hours, or about 24 Kaggle quota-hours at the 2× L4 drain, against a quota of 18 + 45 quota-hours. That forced the 75-task subset early and 30-task stratified probes late ([V2 notes Q5][v2n]; [plan §1.1][plan]).

Caveats: the noise band is written as ±2 in AGENTS.md and as ±4 in later debriefs (see the gaps section); no true local replicate exists; and whether the leaderboard environment has the missing packages is unknown, so local and LB rates cannot be put on one scale ([backlog][backlog]). Suggested visuals: an **env-broken breakdown** (34 missing-module + 8 mass-error), a **task matrix** of never / sometimes / always solved across runs, a **failure-mode definition table**, and an **analyzer pipeline schematic**.

### Milestones 3 and 4 produced the best leaderboard score early

The **0.15_run1 baseline** (3 Nov, 75 tasks, 6.98 h) used an "autonomous software engineer… smallest correct change" prompt with rules for 50 calls, first edit by call 15 and submit by call 30, plus a Python-heredoc fallback for failed `edit_file` calls. It ran with thinking 4096 and max output 8192 and resolved **20/75 (0.267), 20/42 solvable (0.476)**, scoring **LB 0.15**. On the solvable tasks it had 14 session timeouts and 10 no-patch failures. Tasks that edited before the first compaction resolved at 0.81, against 0.14 for tasks whose first compaction came first ([V1 notes §3–4][v1n]). No dedicated debrief exists for this run.

**0.17_run1** (5–6 Nov) introduced the "elite, deterministic software engineer" prompt with a call timeline (LOCATE 1–9, EDIT 10–15, VERIFY 16–23, SUBMIT 24+), a rule to submit immediately on "already fixed" bugs, and thinking 2048. It resolved **22/75 (0.293), 22/42 (0.524)** and scored **LB 0.17, the best of the project**. The paired comparison with 0.15 is **+3/−1 (p = 0.625)**, and one of the three gains, fastapi_14851, is the only empty-patch resolve in any log, so the earned gain is +2/−1 ([V1 notes §3][v1n]). Three mechanisms from this run anchor later sections. First, the solve funnel: **95% surfaced the gold file, 88% read it, 83% edited source, 69% patched the gold file, and 52% resolved**, so localisation was not the bottleneck. Second, compaction ordering: edit before the first compaction resolved **17/20 (85%)** against **5/22 (23%)**, and tasks with 0–1 compactions resolved 19/23 against 3/19 for tasks with two or more. Third, tool misuse at **3.9% of 2,249 calls**. All 39 failed reads were argument corruption (the line range merged into the path string). 30 `edit_file` calls were rejected because a multi-line `old_string` broke the JSON, and all 7 blocked writes were `write_file('/tmp/…')`, which the prompt's own "/tmp" rule invited ([0.17_run1 debrief §2, §4, §6][d1]). Three tasks submitted empty diffs under the "already fixed" rule. That rule is always wrong on SWE-bench, because FAIL_TO_PASS tests fail on the base commit by definition.

The essential caveat: **the local traces enforced 8 minutes (16 of 16 timeouts read "8.0 min"), but the uploaded LB zip, which is byte-identical to the archive, says 7 minutes**. `eval_config.yaml` was edited from 8 to 7 on 7 Nov, after the local run. So "the 0.17 config" has never been measured locally, and the gain cannot be credited to thinking 2048 ([0.17_run4 debrief §9][d4]; [backlog][backlog]). Mark 0.17_run1 with an asterisk in every table. Suggested visuals: the **solve funnel** (Fig. D) and the **compaction-ordering bars** across runs (Fig. E: 0.15 0.81/0.14; run1 0.85/0.23; run2 0.77/0.20; run3 0.76/0.29 on the shared 42).

### Milestone 5 showed that an early analyzer pays twice for localisation

V2 wired one sub-agent as an `agent_tool` with `skip_summarization: true`. The sub-agent has its own context but draws on the single shared per-task budget, and **no bundle field can cap a sub-agent** ([V2 notes Q6][v2n]). In runs 1–2 a read-only `code_analyzer_agent` was called first and returned an XML `<ANALYSIS_REPORT>` with up to three ranked findings. Run 1's main prompt stated the wrong budget (50 calls and 6 minutes, against the enforced 60 calls and 7 minutes) and the wrong tool name. Run 2 changed three variables at once: a prompt rewrite with a Pydantic/FastAPI primer, a stricter analyzer prompt, and `max_output_tokens` 12,288. Results on the 75-task subset: **vanilla_run1 resolved 22/75, exactly 0.17_run1's set (0 gained, 0 lost)**. **vanilla_run2 resolved 18/75 (0 gained, 4 lost, p = 0.125)** and scored LB 0.12 ([V2 notes Q7][v2n]).

The mechanisms are the most transferable finding of V2. Delegations took a median **109 s (run1) and 120 s (run2)**. Prompt caps did not bind: 36 of 71 delegations exceeded "max 10 tool calls", and run2's stricter "stop at 7 of 10" made it worse (median 14 calls, 67% over the cap). Sub-agent calls were **42–45% of all counted tool calls** ([run1 debrief §3][dv1]; [run2 debrief §3][dv2]). Context isolation moved the pressure rather than removing it. Main-agent compactions fell to about 0.3–0.5 per task, but the sub-agent's context is never compacted, and it **overflowed 4 times in run1 and 11 times in run2**, all near the 32,768 − 12,288 = 20,480-token line. **0 of 9 solvable tasks hit by a failed delegation resolved** ([run2 debrief §3][dv2]). Localisation was paid for twice: after the report the main agent still spent 390 of 617 calls in run1 on exploration ([run1 debrief §3, §6][dv1]). The run2 debrief concludes that **no prompt-only cap bounds a sub-agent, and the bundle has no config field that can** ([run2 debrief][dv2]). Caveat: both runs broke the one-variable rule, and no V2 replicate exists. Suggested visuals: an **architecture diagram** (root agent, `agent_tool` edge, separate context boxes, one shared 60-call / 420 s budget bar, compaction on the root only), an **ECDF of sub-agent calls per delegation** with the prompt cap drawn in, and a **sub-agent overflow scatter** with the 24,576 and 20,480 lines.

### Milestones 6 and 7 scaled up and learned which prompt rules the model obeys

**0.17_run2** (13–14 Nov) moved to all 129 tasks and changed several settings at once: thinking 2048 → 1024, max output 8192 → 16,384, calls 50 → 60 and turns 75 → 80. The prompt still said "50 calls… 8 minutes". It resolved **34/129 (0.264), 34/87 (0.391)** in 10.75 h and was not submitted. Its **three `ContextWindowExceededError` tasks were caused by the 16,384 output setting**, which is the evidence behind the project's ≤ 8192 rule ([V1 notes §2–4][v1n]; [backlog][backlog]). The solvable rate drops from ~0.52 to ~0.40 because the 129-task set adds 35 harder rich tasks, not because performance fell. **Rates must only be compared within a task set** ([0.17_run3 debrief §1][d3]). This run has no debrief.

**0.17_run3** (16 Nov, LB 0.13) was nearly a prompt-only change from run2: max output back to 8192, and the prompt rewritten from 6,030 to 8,480 characters. The rewrite added a true budget line, "edit by Call 14", a flipped rule ("THE BUG ALWAYS EXISTS… never submit an empty diff"), a STATE line meant to survive compaction, a completeness pass, a hard stop at call 35, and advice to split large edits. It resolved **36/129 (0.279), 36/87 (0.414)**, +5/−3 against run2 (p = 0.727). The funnel moved from "find the code" to "fix it completely": **93% read the gold file and 80% patched it, but only 41% resolved**. The largest failure bucket was **right_file_wrong_fix with 25 tasks (29% of solvable)**. Those patches had a median 8 changed lines against 15 in the gold patch ([0.17_run3 debrief §2][d3]). Time was the binding resource: tool utilisation was ~50% while time utilisation was 81%. The 50 timed-out sessions consumed **6.1 of 11.74 h (52%)**, and the run used **98% of the 12-hour cap**. Thinking 1024 cut slow-turn time per unresolved task from 147 s to 33 s, but timeouts did not fall, because the session lost a minute at the same time ([0.17_run3 debrief §3, §5][d3]). The rule scorecard is a ready-made table: "bug always exists" **kept** (3 → 0 empty submissions); edit by Call 14 **no effect**; STATE line **no measurable effect**; completeness pass **no effect**; hard stop and `get_status` **ignored**; split edits **harmful** (`edit_file` rejection share 13.3% → 28.5%) ([0.17_run3 debrief §6, §8][d3]). Suggested visuals: **Table I, the prompt-rule scorecard**, and **Fig. F(ii)**, the share of evaluation hours spent in timed-out sessions.

### Milestone 8 made Run C the base despite missing every target

**0.17_run4 ("Run C", 20–21 Nov, LB 0.13)** was a prompt-only change, from 8,480 to 8,108 characters. It removed the STATE line and the completeness pass, added named-argument examples, limited `old_string` to 1–3 lines with the Python fallback first, routed scratch files through `run_command`, and tied `get_status` to calls 15 and 25. It resolved **35/129 (0.271), 35/87 (0.402)** in 11.29 h (94% of the cap), +4/−5 against run3 ([0.17_run4 debrief §1, §7][d4]). The headline mechanism is that **failures moved between buckets without turning into resolves**: right_file_wrong_fix fell from 25 to 19, while no_patch rose from 9 to 13 and partial_files from 9 to 13. Wrong-fix patches had a median of 4 changed lines against 15 in gold, and 95% of them ran a check after editing. The debrief calls these fixes "confident, verified and incomplete" ([0.17_run4 debrief §2][d4]). `edit_file` calls per solvable task halved (3.07 → 1.47), and the rejection share fell to 15.6%. Read failures *rose* from 22 to 28 despite the named-argument rule, because this is how the model serialises the call, and instructions do not reach it. `get_status` was called once in 32 of 87 tasks, and only 1 of 27 clock-outs ever called it. Clock-outs are explorers: 72% of their calls explore, and 12 of 27 never edited ([0.17_run4 debrief §5–6, §8][d4]). All nine pre-registered targets were missed, yet Run4 became the base for vanilla_run3, the LoRA run and the final picks. On the shared 75-task subset it resolves **the identical 22 tasks as 0.17_run1 (0 gained, 0 lost)**, which is the cleanest statement of the plateau ([0.17_run4 debrief §7–8][d4]; [runs][runs]). Suggested visuals: **Fig. B, the plateau chart** (shared-42 resolves of 20/22/21/22/22 with a ±2.1-task band and an LB overlay of 0.15/0.17/–/0.13/0.13 plus 0.12 for the replicate); **Fig. G, failure-mode stacked bars**; and **Fig. H, tool misuse**, annotated with the prompt line behind each change.

### Milestone 9 showed that a late verifier only reaches tasks already succeeding

**vanilla_run3** (23 Nov) was parented on Run4. It dropped the analyzer and added a `code_verifier_agent` with only `run_command`, temperature 0.1, max output 4096 and a "≤ 6 calls" prompt, called once after the patch and a repro script. The main prompt grew to 12,461 characters with a REQUIREMENTS list and intent comments ([V2 notes Q6][v2n]). It resolved **34/126 (0.405 on 84 solvable), −1 against Run4 (+3/−4, p = 1.0)**, and **did not finish: 126 of 129 tasks at 11.90 h, about 12.2 h projected**, so on the LB it would most likely have errored ([vanilla_run3 debrief §0][dv3]). The verifier stayed bounded (median 56 s, called at a median 178 s) but reached the wrong tasks. Tasks that called it resolved 26/43, **exactly Run4's 26 on the same tasks**, and 21 of 25 solvable clock-outs never reached it. Its verdicts barely tracked the hidden tests: **PASS led to 66% resolved, FAIL to 50%, against a 60% base rate**, and the agent's own repro passed in **59 of 59 reports**. Seven of the eight FAILs came from existing tests that the hidden `test_patch` rewrites anyway ([vanilla_run3 debrief §3][dv3]). Fixed costs hit every task: 63 continuation nudges (against 6 for Run4), +29 s even on tasks that never called it, and **+0.91 h per run**. Intent comments showed no benefit and one measured harm (`rich_3944`) ([vanilla_run3 debrief §4, §7][dv3]). The debrief summarises it: **"a late sub-agent cannot help the tasks that fail, and it costs every task."** One result transferred: tying `get_status` to actions raised its use from 32/87 to 62/84 tasks. Caveat: the verifier and the intent comments were changed together, and the bundle folder name does not match the run the earlier debriefs planned. Suggested visuals: a **verdict × resolved table** with the base rate, a **session timeline strip** (analyzer at 0–109 s against verifier at ~178–234 s), and **evaluation hours against the 12-hour line**.

### Milestone 10 re-read the whole leaderboard series as noise

**V1_run5 resubmitted the identical 0.17_run1 zip and scored 0.12** against its earlier 0.17, which puts the LB noise floor on an identical bundle at **≥ 0.05** ([runs][runs]). The Run4 debrief had already estimated an LB standard deviation of about 0.022 for 100 tasks. It also named a winner's curse: the expected maximum of five draws with mean 0.14 and SD 0.02 is about 0.163, which is close to the observed 0.17 ([0.17_run4 debrief §9][d4]). The full series (0.15, 0.17, 0.13, 0.13, 0.12, plus vanilla_run2's 0.12) is therefore consistent with noise around ≈ 0.14, and the endgame plan states that only gaps above ~0.08 between submissions carry information ([runs][runs]). Caveats: the LB task count is unknown, and the exact submission dates of run3, run4 and V1_run5 are not recorded. This milestone belongs in the methodology section as well as the V1 narrative, and it is the overlay on Fig. B.

### Milestone 11 built a careful adapter pipeline on thin data

The V3 plan (23 Nov) proposed two adapters: one-round rejection-sampling SFT (ReST-EM / RFT style), then DPO + NLL on paired success/failure traces. They were to be validated on a new 55-task out-of-distribution set and on free LB submissions, with a training freeze on 30 Nov and final picks by 2 Dec. The deadline was **assumed to be 3 Dec** and is not confirmed in any file ([plan][plan]). The plan's own ceiling argument sets the frame for the results: **44 of 87 solvable tasks (≈ 0.51) were solved at least once across 8 runs**, and methods that reinforce existing successes raise pass@1 toward pass@k without raising pass@k itself (Yue et al., arXiv:2504.13837, as cited in the plan) ([plan §0, §4][plan]). Only the SFT step ran. The DPO adapter, the OOD set and the training/serving parity test left no artefacts ([V3 notes Q1, Q7][v3n]).

**Data.** `build_sft_data.py` rebuilds token-exact Gemma 4 chat-template sequences from resolved V1 traces of five runs. Only the **pre-compaction window** can be rebuilt, because the compaction summary is not logged. Loss falls only on the model's thought, tool call and stop token ([build_sft_data.py][sft]). The curation funnel runs from **537 traces → 345 solvable → 147 resolved → 130 patch-quality → 126 format → 116 verified → 112 window ≥ 3 calls → 65 traces from 37 tasks** after capping at the two fastest per task. That gives 61 training sequences (733,737 tokens, 30.4% of them loss tokens, median length 13,198) and 4 held-out ([V3 notes Q2][v3n]). The windows are skewed toward exploration: **46% contain no edit and 68% stop before submission**. There are also two train/serve mismatches. The samples were rendered with the **0.17_run1 system prompt and placeholder tool declarations (~409 tokens short)**, while the evaluated bundle served the **Run4 prompt** with the real declarations ([V3 notes Q2][v3n]).

**Training and plumbing.** Unsloth QLoRA on a Colab 80 GB GPU: rank 16, alpha 32, 7 language-model projections (410 modules, **122.4 M parameters**), LR 1e-4 cosine, AdamW-8bit, batch 1 × gradient accumulation 4 (~16 steps per epoch), dropout 0. **Epoch 2 was shipped (held-out loss 0.0995)** ([notebook][nb]; [runs][runs]). A zero-effect Lora_0 (B = 0) with the identical format and a `check_adapter.py` gate tested the serving path ([build_zero_adapter.py][zero]). vLLM's `prompt_logprobs` crashed the Kaggle server, so the adapter was verified by 1-token teacher forcing at about 100 held-out positions: **base 0.1226 against adapter 0.0589, both with 98% greedy match** ([lora16 debrief][dl]). Caveats: 0.0995 (trainer eval loss over full sequences) and 0.0589 (server-side, 1-token) measure different things and must not be mixed; the training base was a 4-bit relative of the served `w4a16` weights, so numerical parity was never measured; and Lora_0 has no recorded LB or local result. Suggested visuals: a **curation funnel bar chart**, a **data-composition table** (by run 6/4/22/17/16; by repo rich 36 / fastapi 29; window stop reasons), a **plan-vs-actual hyperparameter table**, and a **small adapter-check table**.

### Milestone 12 moved the loss but not the behaviour

**v3_run1_lora16** is the Run4 bundle plus `adapter: main_lora`, evaluated on the 87 solvable tasks only. It resolved **33/87 (0.379) against Run4's 35/87 (0.402): +4/−6, p = 0.754** ([V3 notes Q5][v3n]). The timing change, unlike the resolve change, is systematic. Model time per 1k output tokens rose from **34.2 to 37.3 s (+9%)**, agent time per task from **291 to 329 s (+13%)**, and session timeouts from **23 to 34**. The median first-edit call moved from **12.5 to 16.0**, and tasks that never edited rose from 13 to 17. In this run, a first edit by call 10 resolves 68% of tasks, against 27–30% after call 15 ([lora16 debrief][dl]). The most telling cut: **on its 37 training tasks the adapter fell from 31 to 27 (+2/−6); on the 50 untrained tasks it went from 4 to 6 (+2/−0)**. Contamination should have favoured it ([V3 notes Q5][v3n]). The debrief's verdict is that the SFT moved the loss (held-out 0.12 → 0.06) without moving behaviour in a useful direction, and the serving cost converted directly into timeouts. At +13% the bundle projects to **≈ 12.76 h for 129 tasks**, so it was never submitted ([lora16 debrief][dl]; [runs][runs]). The 98% greedy match explains the null result: the adapter sharpened the model's confidence in tokens it would already have chosen. Limitations to state: a single run; no OOD set (37 of 87 evaluation tasks were training tasks); no LB number; untested epoch choice; and the serving overhead is a tax any adapter pays under this harness. Suggested visuals: a **2×2 paired-flip matrix split by trained and untrained tasks**, **mechanism bars** (timeouts, first-edit call, s per 1k tokens, agent time), and a **wall-time bar** (Run4 11.29 h against V3's projected 12.76 h, with the 12 h line).

### Milestone 13 chose the final bundle by "finished", not by score

Three probes closed the project. **0.17_run5** combined a stall rule with a 10-minute cap on 30 stratified tasks (16 sometimes-solved, 9 never, 5 always). It tied Run4 at **14/30 (+3/−3)**, and **the stall rule never fired: 0 pre-edit `get_status` calls against 146 the rule called for**. The first edit came a median 106 s later, and solve time rose 25.8% ([Run5 outcomes][r5o]; [stall-rule mechanism][r5s]). Its thinking-budget analysis supplies a clean side result. The 1024 cap binds on about 5–8% of calls; **the same 4 of 13 rich tasks resolve at 4096, 2048 and 1024**; and latency is ≈ 4 s + 29 s per 1,000 completion tokens (about 34 tokens/s on L4) ([thinking note][r5t]). **0.17_run7** raised the temperature to 0.7 and scored **21/30 against 22/30 (+3/−4)**, while history predicted 21.1. Six of the seven flips were "first-hypothesis lotteries" on thin, link-only rich issues, and only rich_4079 provably needed the eighth minute ([Run7 report][r7]). Its comparison mixes three variables, because the intended parent, V1_run6, was never run locally. **V1_run6** (the Run4 prompt at 8 minutes) was submitted on 29 Nov, and **its result is pending in the repo**. The 8-minute cap projects to ≈ 12.0–12.2 h for 129 tasks, 9 minutes to 12.47 h and 10 minutes to 12.86 h ([Run7 report][r7]). Final picks: **the Run4 prompt, T 0.2, thinking 1024, max output 8192, 60/80/300 s, no adapter, no sub-agents, at 8 minutes if V1_run6 finished on the LB, otherwise 7 minutes, plus the same bundle one minute shorter as a hedge** ([runs][runs]). For context, public bundles reached LB 0.18 (8 min / 28 calls / 240 s) and 0.24 (budget-fit settings, graph tools unregistered, contract-first prompt) ([tuning discussion][tune]). Suggested visuals: **Fig. F(i)**, summed evaluation hours per configuration against the 12 h line with the 8/9/10-minute projections, and a **probe summary table** (gates passed and failed).

### The cross-cutting analysis needs three tables built from all runs

The failure taxonomy table across V1 is the backbone of the analysis section. It should list counts per run for resolved, env_broken, no_patch, partial_files, right_file_wrong_fix, right_file_import_error and wrong_file (for example Run3: 36 / 42 / 9 / 9 / 25 / 1 / 7; Run4: 35 / 42 / 13 / 13 / 19 / 1 / 6) ([V1 notes §5][v1n]). The paper taxonomy proposed in the notes has six classes: environment (excluded), clock-out without an edit, wrong localisation, incomplete multi-file fix, right file with wrong logic (the largest class; patches about half the gold size and rarely regression-tested), and tool-interface misuse (a budget drain rather than a direct failure class). Two further cross-cutting results deserve their own paragraphs. The rich repository is the weak one: thin issues resolve at 14–21%, substantive ones at 55–65%. And the instructions that worked change *what is forbidden* or *how edits are made* (no empty diff; fallback-first edits). Instructions about clocks, call counts and argument serialisation did not work ([V1 notes §4–6][v1n]; [thinking note][r5t]).

## Proposed outline maps milestones onto ten sections

A by-version structure fits this project better than Gemma 4's by-component layout, because every lever was evaluated against the same base and the mechanisms are run-specific. The Gemma 4 report runs from Introduction through Architecture, Instruction Tuning, Evaluation and Responsibility to Conclusion, with a one-column appendix ([Gemma 4 report][arxiv]). The equivalent here replaces "Responsibility" with "Limitations" and adds a methodology section, since measurement is itself a contribution.

| § | Section | Milestones | Core content | Key floats |
|---|---|---|---|---|
| 1 | Introduction | all | Problem, single-model budgeted setting, bold-led contribution bullets (V1, V2, V3, method), headline result | Table 1: final results summary (`table*`) |
| 2 | Task and harness | 1 | Scoring, bundle format, model and serving, budgets, sandbox, compaction | Fig. 1 lifecycle; Table 2 constraints |
| 3 | Evaluation methodology | 2, 10 | Dev set, env-broken, `rate_solvable`, analyzer, paired flips and McNemar, local and LB noise, compute | Fig. 2 task matrix; Table 3 failure-mode definitions |
| 4 | V1: single-agent prompting | 3, 4, 6, 7, 8 | Lineage, plateau, funnel, compaction, prompt-rule scorecard, tool misuse | Fig. 3 lineage tree; Fig. 4 plateau + LB overlay; Table 4 flips; Table 5 scorecard |
| 5 | V2: sub-agents | 5, 9 | Architecture, early analyzer, late verifier, budget sharing, overflow | Fig. 5 architecture + timeline; Table 6 verdicts |
| 6 | V3: rejection-sampling LoRA | 11, 12 | Data, recipe, adapter check, results, serving tax | Fig. 6 curation funnel; Table 7 mechanisms; Table 8 flips trained/untrained |
| 7 | Endgame and final submission | 13 | Time-cap and temperature probes, 12 h projections, pick rule | Fig. 7 hours vs cap |
| 8 | Analysis across versions | all | Failure taxonomy, time budget, which instructions the model obeys | Fig. 8 failure stacked bars; Fig. 9 tool misuse |
| 9 | Limitations | 2, 11, 12 | Noise and power, no replicate, contaminated V3 eval, train/serve mismatch, unknown LB environment | none |
| 10 | Conclusion | n/a | Novel takeaways only | none |
| App. | Appendix (one column) | 1, 4–9, 11 | Full prompts, bundle YAML, per-task tables, curation tiers, harness details | listings, long tables |

## Build the layout from one style file and many small inputs

### Two routes, and why the custom style file wins

The Gemma 4 report is built with a house class, `googledeepmind.cls`, on `extarticle`. It is released under **CC BY-SA 4.0**, ships inside the arXiv source tarballs, and is compiled with pdflatex on TeX Live 2025 ([arXiv source][src]; [LaTeX notes Q1, Q3][lxn]). Route A vendors that class. Route B, **recommended**, uses `\documentclass[11pt,a4paper,twocolumn]{article}` with a short custom `agentreport.sty` that reproduces the measured values. A beginner can read Route B line by line, and it avoids the class's quirks: the abstract must be written in the preamble with no nested environments, `todonotes` fails in the abstract, and `hyperref` is loaded internally ([LaTeX notes Q3][lxn]). **Branding caveat: the class options `logo` and `copyright` print the Google DeepMind logo and a "© Google DeepMind. All rights reserved" footer line. A hackathon participant's report must never pass them, because that would misrepresent affiliation.** Copy the typography, not the branding. If you vendor the class anyway, keep its attribution and its share-alike licence ([LaTeX notes Q1, Q3][lxn]).

### Five layout decisions reproduce most of the look

| Element | Value (measured and confirmed in the class) | Why it matters for a beginner |
|---|---|---|
| Body font | XCharter 11 pt + `newtxmath[xcharter]`, `zlmtt` scaled 1.1 for code | Charter stays readable in an 80 mm column; math matches the text |
| Page grid | A4, 22 mm sides, 30 mm top/bottom, 15 pt column gap → `\columnwidth` ≈ 3.16 in, `\textwidth` ≈ 6.53 in | Export figures at exactly these widths so fonts are not rescaled |
| Headings | Section 13 pt bold "1. Title"; subsection bold "2.1. Title"; run-in bold lead-ins below that | Stop at subsection; use `\paragraph{Lead.}` instead of deeper levels |
| Captions | Below tables and figures, "Table 1 \| text", plain label, left-aligned | One `\captionsetup` line does it |
| Header/footer | 8 pt centred running title, 1 pt gray rules, page number bottom right; ISO date on page 1 | `fancyhdr`, with the rules recoloured gray |
| Tables | booktabs only, no vertical rules, bold first-column names | `\toprule`/`\midrule`/`\bottomrule` |
| Links and citations | `hyperref` colorlinks all blue; natbib author-year, round, `abbrvnat` | `\citet` gives "Author (2024)", `\citep` gives "(Author, 2024)" |
| Paragraphs | `\parskip` 0.5 `\baselineskip` and the indent kept | Add `plus 2pt` stretch to avoid Underfull `\vbox` under `\flushbottom` |

Sources for these values: [LaTeX notes Q1][lxn]; [arXiv source][src].

### Project folder layout

Keep every layout decision in the `.sty`, the document structure in `main.tex`, prose in `sections/`, generated numbers in `tables/`, and vector figures in `figures/`. Build continuously into `build/` with `latexmk -pvc`, and add `report/build/` to `.gitignore` ([LaTeX notes Q4][lxn]).

```
report/
├── main.tex            # structure only: class, \usepackage, metadata, \input order
├── agentreport.sty     # ALL layout decisions (fonts, margins, headings, captions, header/footer)
├── references.bib      # BibTeX database
├── latexmkrc           # build settings (pdflatex, out_dir=build, bibtex)
├── Makefile            # make / make watch / make clean
├── sections/           # one .tex per section, pulled in with \input (never \include)
├── tables/             # *.tex generated from the parquet logs (never hand-edit numbers)
├── figures/            # *.pdf exported from notebooks (vector)
└── build/              # all aux/log/pdf output (gitignored)
```

### Skeleton files (NOT YET COMPILED)

> **Warning: none of the files below has been compiled.** No TeX distribution (`pdflatex`, `latexmk`, `tectonic`) is installed on this machine. Install MacTeX (`brew install --cask mactex-no-gui`), BasicTeX plus `tlmgr install` for missing packages, or `tectonic`, or upload `report/` to Overleaf, before trusting any line. If the build fails, check the `\headrule`/`\footrule` recolouring and any `\balance` line first ([LaTeX notes Q4][lxn]).

**`agentreport.sty`** (a clean-room re-implementation of the measured style, with no logo or branding; taken verbatim from the notes)

```latex
% agentreport.sty -- two-column technical-report layout.
% Values mirror the measured layout of the Gemma 4 technical report
% (googledeepmind.cls, CC BY-SA 4.0) without its logo/copyright branding.
\NeedsTeXFormat{LaTeX2e}
\ProvidesPackage{agentreport}[2026/12/02 v0.1 two-column tech report]

%% ---------------------------------------------------------------- 1. FONTS
% T1 encoding = proper hyphenation of accented words and copy-pastable PDF text.
\RequirePackage[T1]{fontenc}
% amsmath must come BEFORE newtxmath (newtxmath patches some of its symbols).
\RequirePackage{amsmath,amssymb,amsthm}
% Body text: XCharter (Bitstream Charter clone). Sturdy, readable in narrow columns.
\RequirePackage{XCharter}
% Math in matching Charter-style glyphs (otherwise math would be Computer Modern).
\RequirePackage[xcharter,bigdelims,vvarbb]{newtxmath}
% Code/monospace: Latin Modern Mono scaled 1.1 to match Charter's x-height.
\RequirePackage[scaled=1.1]{zlmtt}
% microtype: tiny font expansion + protrusion -> far fewer overfull lines in
% narrow columns. Biggest single quality win for two-column layouts.
\RequirePackage[tracking=smallcaps]{microtype}

%% ------------------------------------------------------- 2. PAGE GEOMETRY
% A4, 22 mm side margins, 30 mm top/bottom. headheight/headsep make room for
% the running header (and an optional logo on page 1).
\RequirePackage[a4paper,left=2.2cm,right=2.2cm,top=3cm,bottom=3cm,
                headheight=40pt,headsep=20pt]{geometry}
% Gap between the two columns.
\setlength{\columnsep}{15pt}
% Half a blank line between paragraphs (indent is kept too, as in the reference).
% The small "plus 2pt" stretch avoids Underfull \vbox warnings, because
% two-column article uses \flushbottom (columns are stretched to equal height).
\setlength{\parskip}{0.5\baselineskip plus 2pt}

%% ------------------------------------------------------------- 3. COLOURS
\RequirePackage[dvipsnames]{xcolor}
\RequirePackage{graphicx}

%% --------------------------------------------------- 4. FONT SHORTCUTS
\newcommand{\AR@titlefont}{\normalfont\bfseries\fontsize{21}{23}\selectfont}
\newcommand{\AR@authorfont}{\normalfont\bfseries\fontsize{9}{13}\selectfont}
\newcommand{\AR@absfont}{\normalfont\bfseries\linespread{1.2}\fontsize{10}{12}\selectfont}
\newcommand{\AR@smallfont}{\normalfont\fontsize{8}{10}\selectfont}
\newcommand{\AR@headingfont}{\normalfont\bfseries\fontsize{13}{14}\selectfont}

%% --------------------------------------------- 5. TITLE-BLOCK METADATA
% Plain \def (not \newcommand) so the \ifx...\@empty tests below work.
\def\AR@abstract{}
\def\AR@runningtitle{}
\def\AR@firstfoot{}
\def\AR@logo{}
\def\AR@date{\the\year-\two@digits{\month}-\two@digits{\day}}% ISO date
\newcommand{\abstracttext}[1]{\def\AR@abstract{#1}}
\newcommand*{\runningtitle}[1]{\def\AR@runningtitle{#1}}
\newcommand{\firstpagefooter}[1]{\def\AR@firstfoot{#1}}
\newcommand*{\reportlogo}[1]{\def\AR@logo{#1}}% optional: path to YOUR OWN logo
\newcommand*{\reportdate}[1]{\def\AR@date{#1}}

%% ------------------------------------------------- 6. HEADER AND FOOTER
\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}                                          % clear all fields
\fancyhead[C]{\AR@smallfont\AR@runningtitle}        % centred title, 8 pt
\fancyfoot[R]{\AR@smallfont\thepage}                % page number bottom right
\renewcommand{\headrulewidth}{1pt}                  % 1 pt rules...
\renewcommand{\footrulewidth}{1pt}
\let\AR@headrule\headrule
\let\AR@footrule\footrule
\renewcommand{\headrule}{\color{gray}\AR@headrule}  % ...in 50% gray
\renewcommand{\footrule}{\textcolor{gray}{\AR@footrule}}
% Page 1: logo left (only if you set one), date right, note in the footer.
\fancypagestyle{firstpage}{%
  \fancyhf{}%
  \fancyhead[L]{\ifx\AR@logo\@empty\else\includegraphics[width=90pt]{\AR@logo}\fi}%
  \fancyhead[R]{\AR@smallfont\itshape\AR@date}%
  \fancyfoot[L]{\AR@smallfont\AR@firstfoot}%
}

%% ---------------------------------------------- 7. TITLE + ABSTRACT BLOCK
% \twocolumn[ ... ] typesets its argument ONCE across the full page width,
% then continues in two columns. The extra { } protect any ] inside.
\renewcommand{\maketitle}{%
  \twocolumn[{%
    \begin{flushleft}
      {\AR@titlefont\@title\par}\vskip11pt
      {\AR@authorfont\@author\par}\vskip20pt
    \end{flushleft}
    \ifx\AR@abstract\@empty\else
      {\AR@absfont\noindent\AR@abstract\par}\vskip20pt
    \fi
  }]%
  \thispagestyle{firstpage}%
}

%% ------------------------------------------------------- 8. HEADINGS
% "1. Introduction" (13 pt bold), "2.1. Sub" (bold), "2.1.1. Subsub" (bold italic).
\RequirePackage{titlesec}
\titleformat{\section}{\AR@headingfont}{\thesection.}{0.5em}{}
\titleformat{\subsection}{\normalfont\bfseries}{\thesubsection.}{0.5em}{}
\titleformat{\subsubsection}{\normalfont\bfseries\itshape}{\thesubsubsection.}{0.5em}{}
\titlespacing*{\section}{0pt}{3ex plus 4pt minus 3pt}{5pt}
\titlespacing*{\subsection}{0pt}{2.5ex plus 3pt minus 2pt}{2pt}
\titlespacing*{\subsubsection}{0pt}{2ex plus 2.5pt minus 1.5pt}{2pt}
% Below that, use run-in heads:  \paragraph{Training data.} text...

%% ------------------------------------------------------- 9. CAPTIONS
% "Table 1 | caption text", plain label, left-aligned even if short.
\RequirePackage{caption}
\DeclareCaptionLabelSeparator{pipe}{ $\vert$ }
\captionsetup{labelfont={},labelsep=pipe,singlelinecheck=off}

%% ----------------------------------------------- 10. TABLES, LISTS, URLS
\RequirePackage{booktabs}   % \toprule \midrule \cmidrule \bottomrule; never | rules
\RequirePackage{multirow}
\RequirePackage{makecell}   % \makecell{two\\lines} inside a cell
\RequirePackage{tabularx}   % X columns that wrap text to a fixed table width
\RequirePackage{array}
\RequirePackage{enumitem}
\setlist[itemize]{noitemsep}
\setlist[enumerate]{noitemsep}
\RequirePackage{xurl}       % URLs may break anywhere (essential in narrow columns)
\RequirePackage{multicol}   % for a 3-column list (e.g. contributions)

%% --------------------------------------------------- 11. BIBLIOGRAPHY
% Author-year, round brackets: \citet -> Author (2024); \citep -> (Author, 2024).
\RequirePackage[authoryear,round,sort&compress]{natbib}

\endinput
```

**`main.tex`** (verbatim from the notes, NOT COMPILED)

```latex
% main.tex -- structure only. Layout lives in agentreport.sty; text in sections/.
\documentclass[11pt,a4paper,twocolumn]{article}
\usepackage{agentreport}

% ---- content packages (add here, BEFORE hyperref) ----
\usepackage{algorithm}        % floating "Algorithm 1" box (also defines algorithm*)
\usepackage{algpseudocode}    % \State \If \For ... inside algorithmic
\usepackage{float}            % [H] placement -- only use it in one-column parts
\usepackage{balance}          % optional: \balance to even out the last 2-col page

% ---- your macros ----
\newcommand{\todo}[1]{\textcolor{red}{[TODO: #1]}}
\newcommand{\model}{Gemma~4 31B}

% ---- hyperref LAST, then cleveref ----
\usepackage[colorlinks=true,allcolors=blue]{hyperref}  % blue, unboxed links
\usepackage[capitalise,noabbrev]{cleveref}            % \Cref{tab:x} -> "Table 3"

% ---- title block ----
\title{Title of the Agent Report}
\runningtitle{Short Running Title}                     % shown in page headers
\author{Author Name\textsuperscript{1}}
\reportdate{2026-12-02}                                % omit for today's date
\firstpagefooter{\textsuperscript{1}Contact / code link: \url{https://example.org}}
\abstracttext{\input{sections/00_abstract}}            % plain paragraph, bold, full width

\begin{document}
\maketitle

\input{sections/01_introduction}
\input{sections/02_harness}
\input{sections/03_agent_design}
\input{sections/04_setup}
\input{sections/05_results}
\input{sections/06_analysis}
\input{sections/07_limitations_conclusion}
\input{sections/98_acknowledgements}   % \section*{Acknowledgements}

\bibliographystyle{abbrvnat}
\bibliography{references}

\onecolumn          % forces a page break; everything below is one column
\appendix           % sections now number A, B, C ...
\input{sections/A_appendix}
\end{document}
```

To match the ten-section outline above, replace the `\input` block between `\maketitle` and `\bibliographystyle` with the list below. This is a suggested adaptation, also untested.

```latex
\input{sections/01_introduction}
\input{sections/02_harness}          % Milestone 1
\input{sections/03_methodology}      % Milestones 2, 10
\input{sections/04_v1_single_agent}  % Milestones 3, 4, 6, 7, 8
\input{sections/05_v2_subagents}     % Milestones 5, 9
\input{sections/06_v3_lora}          % Milestones 11, 12
\input{sections/07_endgame}          % Milestone 13
\input{sections/08_analysis}         % cross-cutting taxonomy, time, instructions
\input{sections/09_limitations}
\input{sections/10_conclusion}
\input{sections/98_acknowledgements}
```

**Build helpers**

```perl
# latexmkrc
$pdf_mode = 1;              # build PDF with pdflatex (same engine as the reference)
$out_dir  = 'build';        # put .aux/.log/.pdf in build/
$bibtex_use = 2;            # run bibtex when needed; clean .bbl with -C
@default_files = ('main.tex');
$pdf_previewer = 'open -a Skim';
```

```make
.PHONY: pdf watch clean
pdf:   ; latexmk main.tex
watch: ; latexmk -pvc main.tex
clean: ; latexmk -C
```

`sections/00_abstract.tex` must contain one plain paragraph and nothing else. It is printed bold at 10 pt across the full width inside `\twocolumn[...]`, which cannot break across pages, so keep it to about 150–200 words ([LaTeX notes Q4–Q5][lxn]).

### Float patterns cover four cases

Every float in this report fits one of four patterns, shown in this example `sections/05_results.tex` from the notes.

```latex
\section{Results}\label{sec:results}

% Full-width table: table* ALWAYS goes to the top of a later page ([t]) or a float page.
\begin{table*}[t]
  \centering
  \setlength{\tabcolsep}{6pt}
  \input{tables/main_results}   % generated: \begin{tabular}...\toprule...\bottomrule\end{tabular}
  \caption{Resolution rate by agent version on the 129-task dev set.}
  \label{tab:main_results}      % \label AFTER \caption
\end{table*}

As \Cref{tab:main_results} shows, ... \citep{jimenez2024swebench}.

% Column-width table: small, [t] (top of a column) is the most predictable.
\begin{table}[t]
  \centering\small
  \begin{tabular}{@{}lrr@{}}
    \toprule
    Run & Resolved & Rate \\
    \midrule
    \textbf{V1} & 00 & 0.00 \\
    \textbf{V2} & 00 & 0.00 \\
    \bottomrule
  \end{tabular}
  \caption{Paired comparison (placeholder numbers).}
  \label{tab:paired}
\end{table}

% Column-width figure; export at 3.16in wide so fonts are not rescaled.
\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/tool_calls_hist.pdf}
  \caption{Tool calls per task.}
  \label{fig:toolcalls}
\end{figure}

\paragraph{Timeouts.} Run-in bold heading, like the reference's lead-ins.
```

The fourth pattern is code. Prompts, YAML and trace excerpts go into the one-column appendix with `listings` or a `\small` verbatim block. At most a 3–6 line excerpt belongs in a column. Generate tables from the parquet logs with pandas `Styler.to_latex(hrules=True)`, which emits booktabs rules, and export matplotlib figures at `figsize=(3.16, 2.0)` with `font.size` 8 (6.53 in for `figure*`) so that figure text matches the body ([LaTeX notes Q4][lxn]). In a column, use `\Cref` for cross-references and `\citet`/`\citep` for citations.

### Two-column pitfalls and their fixes

| Pitfall | What happens | Fix |
|---|---|---|
| `figure*`/`table*` not "here" | Starred floats go only to the top of a later page or a float page; `[h!]` is ignored | Place the environment about a column before its first mention, with `[t]` ([TeX FAQ][faq2]) |
| Floats pile up or drift | `[h]` alone triggers "changed to `ht`"; big floats queue | Use `[t]` or `[tb]`, keep floats under ~70% of a column, `\clearpage` at a section break to flush |
| Wide tables | Overflow an 80 mm column | Redesign or transpose first, then `\small` + `\tabcolsep` 4pt, then `table*`, then `tabularx`; `\resizebox` only as a last resort (it gives odd font sizes, as in the reference) |
| Long paths and identifiers | `\texttt` never hyphenates and runs into the margin | `xurl` with `\url`/`\path` for task IDs, file paths and YAML keys |
| Multi-line code | `verbatim` does not wrap | One-column appendix; short excerpts only in a column |
| Algorithms | `algorithm` is column-width | Short lines, or `algorithm*` (behaves like `figure*`); `[H]` only in one-column parts |
| Wide equations | Overflow the column | Break with `multline` or `aligned`, never shrink the font |
| Unbalanced last page | `\onecolumn` forces a page break and leaves one column empty (the reference has this on p. 12) | Accept it, or put `\balance` on the last two-column page and test it ([TeX FAQ][faqb]) |
| Long abstract | `\twocolumn[...]` cannot break across pages | 150–200 words |
| `\include` | Forces `\clearpage`, breaking the two-column flow | Always `\input` |
| Wrong cross-references | `\label` before `\caption` points to the section | `\label` after `\caption`; `hyperref` near last, `cleveref` after it |
| Overfull `\hbox` | Common in narrow columns | `microtype`, rephrasing, `\-` hyphenation hints |

Temporary debugging switches make layout visible while you learn: `showframe` in the geometry options draws the text block, `\setlength{\overfullrule}{5pt}` marks every line that runs into the margin, and typing `\the\columnwidth` in the body prints the real width ([LaTeX notes Q4–Q5][lxn]).

## Resolve these inconsistencies before writing a sentence

Several facts conflict across sources or are missing. Each one either changes a number in the paper or needs a stated caveat.

| Issue | What the sources say | Why it matters | Resolution |
|---|---|---|---|
| **V1_run6 LB result** | "Submitted; result pending" since 29 Nov; V1_run7–9 planned with no results; final Kaggle selections not in the repo ([runs][runs]) | Decides final pick 1 (8 vs 7 min) and whether 8 min fits under 12 h on the LB | Record the score or the error, plus the zip sha256, in `experiment_runs.md` |
| **LoRA base checkpoint** | Notebook: `unsloth/gemma-4-31B-it` (NF4 QLoRA); debrief: `unsloth/gemma-4-31B-it-qat-q4_0-unquantized`; experiment_runs and memory: "QAT base" ([V3 notes Q3][v3n]) | The training base defines the train/serve gap | Check the Colab run or the Drive checkpoint; cite the logs and flag the notebook as not the final config |
| **LoRA epochs** | Notebook `EPOCHS = 5`; debrief "epoch 2 of 3"; held-out 0.0995 at epoch 2 ([V3 notes Q3][v3n]) | The hyperparameter table must be exact | Confirm from `trainer_state.json` |
| **LoRA dropout** | Trained with 0; shipped `adapter_config.json` says 0.05, copied from Lora_0 ([V3 notes Q3][v3n]) | Minor, but the table will be read literally | Report 0 and footnote the config artefact |
| **Missing loss curves** | No notebook outputs; train and epoch-1/3 held-out losses not recorded; no GPU type, wall time or Colab units ([V3 notes Q3, Q6][v3n]) | No training figure is possible from repo data | Pull `trainer_state.json` from Drive, or state explicitly that no curve is available |
| **Two "held-out loss" numbers** | 0.0995 (trainer eval, full sequences) vs 0.1226 → 0.0589 (server, 1-token, ~100 positions) ([V3 notes Q4][v3n]) | Mixing them overstates or garbles the effect | Report them in separate rows with their definitions |
| **Analyzer termination labels** | `sandbox_error` rows in 0.17_run1 and 0.17_run5 are really "turns budget exceeded"; `submitted` hides 60-call `budget_exhausted`; `ended_no_submit` is usually a clock cut-off that still resolved ([V1 notes §5][v1n]) | Termination tables would be wrong as printed | Fix `_termination` mapping, or relabel by hand and footnote |
| **Sub-agent overflow column** | `n_subagent_overflow` = 0 in all V2 runs, but the debriefs count 4 (run1) and 11 (run2), which land in `error_other` ([V2 notes Q4][v2n]) | Any auto-generated V2 table undercounts overflows | Fix the classifier or use the debrief counts |
| **Failing analyzer test** | 31 passed, 1 failed: vanilla_run3 tool count differs on 3 tasks ([V2 notes Q4][v2n]) | Undermines the "reconciles with harness" claim | Fix or footnote before claiming reconciliation |
| **`compare` config diff** | Prints an empty frame and does not surface the `adapter` field ([V3 notes Q5][v3n]) | Lineage figures cannot rely on it | Diff bundles by hand for the V3 edge |
| **Noise band ±2 vs ±4** | AGENTS.md: a 2-task difference is noise; later debriefs: a net ±4 is noise; measured SD ≈ 2.1 tasks; LB ≥ 0.05 on an identical zip; early LB SD estimate 0.022 ([V2 notes Q4][v2n]; [0.17_run4 debrief §7, §9][d4]) | The plateau claim rests on it | State one rule (SD ≈ 2.1, so ±4 ≈ 2 SD) and use it everywhere; report the LB floor separately |
| **No local replicate** | Noise inferred from near-identical runs ([backlog][backlog]) | Every "within noise" claim inherits this | State it in Limitations |
| **0.17_run1 at 8 vs 7 minutes** | Local traces 8 min; LB zip 7 min ([0.17_run4 debrief §9][d4]) | The best LB config was never measured locally | Asterisk in every table |
| **Prompt vs config budget mismatches** | run1/run2 prompts say 50 calls / 8 min while config enforces 60/7; vanilla_run1 says 50 / 6 min ([V1 notes §2][v1n]; [V2 notes Q6][v2n]) | Confounds the early runs | Note in the lineage figure |
| **Non-single-variable steps** | 0.15→0.17_run1, run1→run2 and the V2 runs changed several variables; only run3→run4, run4→V1_run6 and V1_run6→run7 are clean ([V1 notes §2][v1n]) | Attribution claims must be limited | Label each lineage edge with every changed field |
| **Run7 parent** | Intended parent V1_run6 never ran locally; the Run4 comparison mixes temperature, cap and budget line ([Run7 report][r7]) | Temperature effect is confounded | Say so in §7 |
| **V3 train/serve prompt mismatch** | Training rendered with the 0.17_run1 prompt and placeholder tools (~409 tokens short); served with the Run4 prompt ([V3 notes Q2][v3n]) | A plausible cause of the later first edit, untested | Limitations; mark as hypothesis |
| **V3 contamination and parent change** | 37 of 87 eval tasks were trained on; no OOD set; plan parent 0.17_run1, executed parent 0.17_run4 ([V3 notes Q1, Q5][v3n]) | Evaluation is not out-of-distribution | Report trained and untrained splits separately |
| **Small V3 count conflicts** | "Never edited" 13→17 (debrief) vs empty patches 13→16 (computed); "61 train traces from 37 tasks" vs train set covering 36 tasks (`rich_2943` held-out only) ([V3 notes Q5][v3n]) | Reviewers will check | Pick one definition and footnote |
| **Small V2 count conflict** | Run3 main-agent prompt p90 15,686 (debrief) vs 15,735 (computed) ([V2 notes Q7–Q8][v2n]) | Minor | Use computed values throughout |
| **Lora_0 record** | Bundle exists; no log, LB score or speed measurement; plan said rank 8, built rank 16 ([V3 notes Q4][v3n]) | The "zero-effect check" claim is unverified on the LB | Report only the bundle-validation role |
| **Unknown LB environment** | Whether the LB has `inline_snapshot`/`dirty_equals`, the LB task count, and LB compaction settings are all unknown ([backlog][backlog]) | Local and LB rates cannot share a scale | State explicitly; never plot them on one axis |
| **Deadline** | Assumed Thu 3 Dec, unconfirmed ([plan][plan]) | Writing schedule | Check the Kaggle page |
| **Notebook state** | Analyzer notebook saved on 0.17_run7; cell 36 compares a 30-task rate with 129-task rates ([Run7 report][r7]) | Copied figures would be wrong | Regenerate every figure from the parquets |
| **Missing debriefs and frames** | No debrief for 0.15_run1 or 0.17_run2; no `calls_*.parquet` for them ([V1 notes §4, §7][v1n]) | Tool-call figures cannot include them | Generate frames before plotting |
| **Empty-patch resolve** | fastapi_14851 resolved with an empty patch in 0.17_run1 and 0.17_run5 ([V1 notes §3][v1n]) | Inflates the 0.15→0.17 gain | Report the earned gain as +2/−1 |

## Conclusion

The paper's most defensible thesis is negative but useful. Under a fixed wall clock and a single 4-bit model, the scarce resource is time spent turning a correct localisation into a complete fix, and every lever tried either reshuffled which tasks failed or bought nothing at a time cost the 12-hour cap could not absorb. Prompts that forbid an outcome worked; prompts that schedule behaviour did not. Sub-agents duplicated work the main agent already did. An on-policy LoRA sharpened confidence in choices the model already made, and the adapter's serving overhead alone was enough to turn some of those tasks into timeouts. Framing the report around those mechanisms, rather than the 0.12–0.17 leaderboard series, turns a flat scoreline into a result: the plateau is per-task stochasticity on thin issues, which a single-attempt agent cannot exploit without a selection step.

For the write-up itself, the order of work matters more than the prose. Close the gaps table first, because at least five of its rows (V1_run6, LoRA base and epochs, termination labels, the noise rule and the analyzer test) change numbers that appear in more than one section. Then generate every table and figure from the parquets into `tables/` and `figures/`, and only then paraphrase each milestone into its section. With the layout isolated in one style file, the first compile is a one-time installation problem, not a design problem.

[v1n]: ../research_notes/Gemma%204%20agent%20report%20milestones/v1_single_agent.md
[v2n]: ../research_notes/Gemma%204%20agent%20report%20milestones/v2_and_methodology.md
[v3n]: ../research_notes/Gemma%204%20agent%20report%20milestones/v3_lora_finetuning.md
[lxn]: ../research_notes/Gemma%204%20agent%20report%20milestones/latex_layout.md
[runs]: ../progress/experiment_runs.md
[harness]: ../progress/competition_harness.md
[backlog]: ../progress/fix_backlog.md
[plan]: ../progress/v3_endgame_plan.md
[tune]: ../progress/competition_tuning_discussion.md
[agents]: ../AGENTS.md
[d1]: ../experiment_debrief/trace_0.17_run1.md
[d3]: ../experiment_debrief/trace_0.17_run3.md
[d4]: ../experiment_debrief/trace_0.17_run4.md
[dv1]: ../experiment_debrief/trace_vanilla_run1.md
[dv2]: ../experiment_debrief/trace_vanilla_run2.md
[dv3]: ../experiment_debrief/trace_vanilla_run3.md
[dl]: ../experiment_debrief/trace_v3_run1_lora16.md
[r7]: Run7%20temperature%20trace%20review.md
[r5o]: ../research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md
[r5s]: ../research_notes/Run5%20stall%20rule%20trace%20review/stall_rule_mechanism.md
[r5t]: ../research_notes/Run5%20stall%20rule%20trace%20review/thinking_budget_and_wrong_fixes.md
[sft]: ../tuning/build_sft_data.py
[zero]: ../tuning/build_zero_adapter.py
[nb]: ../notebooks/gemma4_unsloth_lora1.ipynb
[ta]: ../src/rethinking_deeply/trace_analysis.py
[arxiv]: https://arxiv.org/abs/2607.02770
[src]: https://arxiv.org/src/2607.02770
[faq2]: https://texfaq.org/FAQ-2colfloat
[faqb]: https://texfaq.org/FAQ-balance
