# Problem Setting, Evaluation Methodology and the V2 Multi-Agent Phase

All source links are repo-relative paths in `/Users/taikiinomata/Development/Rethinking-Deeply`. "Computed" means I recomputed the number on 2026-12-02 with `uv run python` against `experiment_logs/*.parquet` and `traces/` using `src/rethinking_deeply` (`Experiment`, `summary_table`, `compare`); scripts were kept in the session scratchpad, not in the repo.

## Q1. Task definition, scoring and submission format

### Takeaway
Each task is a Python repo frozen at a base commit plus a GitHub issue; the agent's `git diff` is applied together with a hidden `test_patch`, and a task counts only if pytest exits 0 and every FAIL_TO_PASS / PASS_TO_PASS test passes without being skipped. Score = resolved / total. Submissions are purely declarative YAML bundles compiled against closed registries; no competitor Python runs.

### Cited Findings
- Competition: Gemma 4 Developer Agent hackathon (Kaggle), SWE-bench-style: build an agent that fixes real GitHub issues — [AGENTS.md](AGENTS.md); [README.md](README.md).
- Stack: three libraries. `adk-submission` (declarative compiler, `compile_submission`, never uses `importlib`; also manages the vLLM server), `adk-eval-core` (sandboxes, 3-tier `apply_replacement` edit engine, `TokenBudget`, ATIF v1.7 `SessionTrace`), `swegemma` (two-container SWE lifecycle, 9 tools, prompt + nudges, diff extraction, hermetic pytest + JUnit XML scoring) — [progress/competition_harness.md §1](progress/competition_harness.md).
- Two-phase lifecycle per task: Container A (agent) extracts the repo snapshot at `base_commit` with **zero future git history** (`git fast-export` up to base commit), adds `.git/info/exclude` patterns, `pip install -e` offline, streams cached test deps, writes a hermetic `pytest.ini` + `conftest.py`, commits `baseline`; then the agent runs. Container B (verification) rebuilds from scratch (`eval_baseline`), applies the agent patch with a 4-pass resilient applier (git apply variants → p0 → GNU patch), resets protected test/config files, applies `test_patch`, runs pytest with JUnit XML — [competition_harness.md §4, §8](progress/competition_harness.md).
- Resolution criterion: `resolved = True` iff pytest exit code 0 AND the JUnit XML exists with `passed_tests > 0`, `failures == 0`, `errors == 0`, and every required test node (FAIL_TO_PASS, PASS_TO_PASS, or tests from `test_patch`) explicitly passed without skip. Metric: Resolution Rate = resolved / total tasks in split, in [0, 1] — [competition_harness.md §8.2](progress/competition_harness.md); [AGENTS.md](AGENTS.md).
- The agent never sees hidden tests — [AGENTS.md](AGENTS.md).
- Anti-tampering: any agent change to files in `test_patch` or to protected paths (`test_*.py`, `*_test.py`, `.py` under `tests/`, `test/`, `testing/`, plus `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`, `.pytest.ini`, `sitecustomize.py`, `usercustomize.py`, `_swegemma_stubs.py`, `*.pth`) is reset via `git checkout HEAD` + `git clean -f` before scoring — [competition_harness.md §8.2.3](progress/competition_harness.md).
- Patch extraction: `git add -N . && git diff --binary _swegemma_baseline || git diff --binary HEAD`; untracked files inside `/workspace` therefore enter the patch. If the agent never calls `submit_patch`, the harness still extracts and scores the working tree — [competition_harness.md §8.1](progress/competition_harness.md); [AGENTS.md](AGENTS.md).
- Submission = zip of a declarative bundle, exactly one root config (`agent.yaml`/`agent.yml`/`root_agent.yaml`/`root_agent.yml`; zero → `MissingRootConfigError`, >1 → `MultipleRootConfigsError`); optional `eval_config.yaml`, `configs/*.yaml`, `prompts/*.md`, `sub_agents/*.yaml`, `skills/*/SKILL.md`, `adapters/<name>/` — [competition_harness.md §2.2](progress/competition_harness.md); [AGENTS.md](AGENTS.md).
- Closed registries: `ToolRegistry`, `ModelRegistry`, `SkillRegistry`, `CallbackRegistry`. Agent classes: `LlmAgent` (default), `SequentialAgent`, `ParallelAgent`, `LoopAgent` (max_iterations 1..500). `LlmAgent` fields include `tools` (names, `agent_tool: {config_path, skip_summarization}`, inline agents), `sub_agents`, `output_key`, `include_contents`, `adapter`, `generate_content_config` — [competition_harness.md §2.3](progress/competition_harness.md).
- `!include`: `.md`/`.txt` → raw string; `.yaml`/`.yml` → parsed recursively (max depth 10, cycle detection); absolute paths, null bytes, `..`, and symlinks leaving the bundle → `PathTraversalError` — [competition_harness.md §2.2](progress/competition_harness.md).
- Allowed extensions: `.yaml .yml .md .txt .py` (skill scripts only) `.json .safetensors`; pickle weights `.bin .pt .pth` rejected; total unpacked size < 3 GiB (3,221,225,472 bytes) incl. adapters. Safety ceilings: 10,000 files, 500 agents, depth 50, 1,000,000 instruction chars per agent — [competition_harness.md §2.4](progress/competition_harness.md).
- `generate_content_config` rejects `tools`, `system_instruction`, `http_options`, `safety_settings`, `response_schema` — [competition_harness.md §2.4](progress/competition_harness.md); [AGENTS.md](AGENTS.md).
- Prompt gotcha: ADK substitutes `{name}` from session state; only `{problem_description}` and `{hints}` are set, so stray curly braces can break an instruction — [AGENTS.md](AGENTS.md); [competition_harness.md §5.1](progress/competition_harness.md).

### Inferences
- Because the patch is applied in a fresh container and test edits are reset, the only lever is source-code edits; scratch files in `/workspace` are a silent patch-pollution risk, which is why every project prompt routes repro scripts to `/tmp` via `run_command`.
- The harness rescues un-submitted working trees, so "edit early, even imperfectly" is rational: a late edit that never gets submitted still scores (seen in V2 as `ended_no_submit` resolves, e.g. `requests_6644`, `rich_3521`).

### Gaps
- The official Kaggle competition page was not consulted (local-repo review only); the harness description is the project's own reference document, not the upstream source code.
- Number and composition of hidden LB tasks are not recorded in the repo.

## Q2. Model, budgets, sandbox, compaction and nudges

### Takeaway
One base model (`gemma-4-31b-it-qat-w4a16-ct`, W4A16) served by vLLM on 4×L4 with a hard 32,768-token window; per-task budgets come only from four `eval_config.yaml` keys; the project ran 7 min / 60 calls / 80 turns / 300 s; the whole evaluation must finish in 12 h. The sandbox is offline, 4 GiB / 2 vCPU, with tight output truncation, and compaction is harness-controlled.

### Cited Findings
- Model rule: every agent must declare the same single base model, and on Kaggle it must be `gemma-4-31b-it-qat-w4a16-ct` (`ALLOWED_MODEL_NAMES`); otherwise `ParticipantVisibleError` — [competition_harness.md §3.2](progress/competition_harness.md); [AGENTS.md](AGENTS.md).
- Serving: 4 × NVIDIA L4 (24 GB each, 96 GB), vLLM `tensor_parallel_size=4`, `gpu_memory_utilization=0.80`, `max_model_len=32768`, `tool_call_parser="gemma4"`, `reasoning_parser="gemma4"`, `enable_thinking: True`, `enable_lora=True`, `max_loras=8`, `max_lora_rank=128`; model weights ~16–18 GB at W4A16 — [competition_harness.md §3.1](progress/competition_harness.md).
- LoRA: up to 8 adapters, max rank 128, `.safetensors` only, per-agent `adapter: <name>` — [AGENTS.md](AGENTS.md); [competition_harness.md §3.4](progress/competition_harness.md).
- Context: prompt tokens + `max_output_tokens` must fit in 32,768 on every call or the task dies with `ContextWindowExceededError`; project rule `max_output_tokens ≤ 8192` — [AGENTS.md](AGENTS.md). Harness defaults are higher (`max_output_tokens` default 16,384; `thinking_budget` default 4,096) — [competition_harness.md §2.4](progress/competition_harness.md) (inconsistency of defaults vs project rule; the project rule is evidence-based, see Q8).
- Budgets read from `eval_config.yaml` (`evaluation:` key): only `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`; the session ends when any one runs out — [AGENTS.md](AGENTS.md). Harness defaults: 60 min, 100 tool calls (inference.py), 500 turns, 300 s per command; setup time is excluded from the agent clock — [competition_harness.md §7.1](progress/competition_harness.md).
- Project settings: 7 minutes, 60 tool calls, 80 turns, 300 s per command — [AGENTS.md](AGENTS.md); identical in all three V2 bundles ([submission_vanilla_run1/eval_config.yaml](submission_logs/submission_vanilla_run1/eval_config.yaml), run2, run3). All V2 bundles also carry `verification_timeout_seconds: 300`, which is not one of the four keys AGENTS.md says are read (likely inert).
- 12-hour cap: the whole evaluation must finish within 12 h or the submission errors — [AGENTS.md](AGENTS.md); [progress/competition_tuning_discussion.md](progress/competition_tuning_discussion.md).
- Free tools: `submit_patch` and `get_status` do not count toward tool calls; sub-agent tool calls and time come out of the same per-task budget — [AGENTS.md](AGENTS.md); [competition_harness.md §6.1](progress/competition_harness.md). A `budget_warning` field is appended when ≤ 10 calls remain (if budget ≥ 20) — [competition_harness.md §6](progress/competition_harness.md).
- Sandbox: Docker `network_mode="none"`, 4 GiB RAM (OOM → exit 137), 2 vCPUs, `/workspace` — [competition_harness.md §4.1](progress/competition_harness.md).
- Tools (9): `run_command`, `submit_patch`, `get_status`, `read_file` (150 lines / 10,000 chars), `edit_file` (3-tier matching exact → flexible whitespace → regex; uniqueness check), `write_file`, plus `get_code_neighbors`, `search_similar_code`, `get_code_subgraph` (only when graph/embedding data exist). Command and diff output truncated at 5,000 chars; command timeout `min(300, remaining time)` without ending the session — [competition_harness.md §6](progress/competition_harness.md). `write_file` rejects paths outside `/workspace` (e.g. `/tmp`) — [AGENTS.md](AGENTS.md); [progress/fix_backlog.md](progress/fix_backlog.md).
- Compaction (harness-set, not bundle-controllable): `compaction_interval 5`, `overlap_size 2`, `token_threshold 14336`, `event_retention_size 5`; context caching (`min_tokens 2048`, `ttl 1800 s`) is configured but "never takes effect in practice"; `ModelRetryPlugin` retries transient errors up to 5 times — [competition_harness.md §7.2](progress/competition_harness.md); [AGENTS.md](AGENTS.md). Leaderboard evaluator settings unknown → experiments must not depend on them — [AGENTS.md](AGENTS.md).
- Continuation nudges: up to 3 consecutive nudges when a turn ends without a tool call; three message variants (unclosed `<|tool_call>` tag / `MAX_TOKENS` finish / normal stop) — [competition_harness.md §5.3](progress/competition_harness.md).
- Initial prompt built by the harness includes problem statement, hints, budget, environment rules (300 s, 5,000 chars, 150 lines, offline), standard instructions, optional code-intelligence section and a 150-entry workspace listing — [competition_harness.md §5.2](progress/competition_harness.md).

### Inferences
- At ~10 s per tool call (stated in the V1/V2 prompts), 60 calls ≈ 600 s > 420 s, so the wall clock, not the tool count, is the binding per-task budget; the 12-hour cap is the binding global budget (129 tasks × ~5.3–5.5 min ≈ 11.3–11.9 h).
- The compaction threshold (14,336) sits well below 32,768 − 8,192 = 24,576, giving the main agent headroom; sub-agents (see Q8) do not get this protection in practice.

### Gaps
- Whether Kaggle's LB evaluator uses the same compaction/caching settings is explicitly unknown ([AGENTS.md](AGENTS.md)).

## Q3. Local dev set, env_broken tasks and rate_solvable

### Takeaway
The local dev set is 129 tasks (67 fastapi, 48 rich, 13 requests, 1 httpx); the earliest runs (incl. V2 runs 1–2) used a 75-task subset. 42 of 129 tasks (33 of the 75) cannot pass locally whatever the patch, so the project reports `rate_solvable` over 87 (or 42) tasks alongside the raw rate.

### Cited Findings
- 129 tasks: 67 fastapi, 48 rich, 13 requests, 1 httpx; early runs used a 75-task subset — [AGENTS.md](AGENTS.md). Computed repo mix of the 75-task subset: 56 fastapi, 13 rich, 5 requests, 1 httpx (computed from [experiment_logs/experiment_vanilla_run1.parquet](experiment_logs/experiment_vanilla_run1.parquet)).
- 42 env-broken tasks: 34 fastapi whose hidden tests import `inline_snapshot`/`dirty_equals` (not installed) and 8 requests tasks with ~190 test errors — [AGENTS.md](AGENTS.md). Computed with `env_broken_tasks()`: 42 = 34 `missing_module` (fastapi) + 8 `mass_errors` (requests).
- Definition in code: a task is env-broken when some run shows an environment signature (hidden tests import a missing third-party module, or the test run ends with ≥ 100 errors, `ENV_BROKEN_ERRORS = 100`) **and no run ever resolved it**; pooled over every parquet in `experiment_logs/` — [src/rethinking_deeply/trace_analysis.py](src/rethinking_deeply/trace_analysis.py) (`env_signature`, `env_broken_tasks`).
- On the 75-task subset, 33 are env-broken (29 fastapi + 4 requests) → 42 solvable — [experiment_debrief/trace_vanilla_run1.md](experiment_debrief/trace_vanilla_run1.md); confirmed by computation.
- The backlog flags an open question: whether the Kaggle evaluator has these packages, i.e. whether LB and local rates are comparable — [progress/fix_backlog.md](progress/fix_backlog.md) ("42 of 129 dev tasks cannot pass locally").
- `rate_solvable` / `resolve_rate_solvable` = resolved / non-env-broken tasks — [src/rethinking_deeply/compare.py](src/rethinking_deeply/compare.py) (`summary_table`); [trace_analysis.py](src/rethinking_deeply/trace_analysis.py) (`headline`).

### Inferences
- Because env-broken status is pooled over all runs, adding a new run (e.g. `v3_run1_lora16`) can in principle shrink the set if it resolves one; the current count is still 42.
- Raw rates on 75 vs 129 tasks are not comparable (75-subset solvable share 42/75 = 56% vs 87/129 = 67%); report solvable rates and same-task paired comparisons only.

### Gaps
- No evidence in the repo on whether the LB environment shares the missing packages.

## Q4. Analysis tooling, tests, notebooks and the experiment protocol

### Takeaway
`src/rethinking_deeply` turns each run (harness parquet + ATIF traces + archived bundle) into tidy task/call/step frames with derived metrics that reconcile with the harness tool count, assigns every task a termination reason and a gold-file-based failure mode, and compares runs by paired flips with an exact McNemar test. The protocol is one variable per run against a named parent, judged by paired flips, with ±2 (and later ±4) tasks treated as noise.

### Cited Findings
- Data per experiment: `submission_logs/submission_<name>/` (exact bundle), `experiment_logs/experiment_<name>.parquet` (columns `id, task_repo, problem_statement, gold_fix, test_patch, resolved, exit_code, agent_patch_len, tool_calls, solve_time, prediction, error, trace_path, test_output_tail`), `traces/traces_<name>/trace_<task>.json` (full trajectories) — [AGENTS.md](AGENTS.md).
- `Experiment(name)` builds `steps` (one row per trace step), `calls` (one row per tool call paired with its observation, classified by outcome and phase), `tasks` (harness results + trace metrics + localisation vs gold patch + termination + failure mode) — [trace_analysis.py docstring](src/rethinking_deeply/trace_analysis.py).
- Tool-budget convention: a call counts when its tool is run_command/read_file/edit_file/write_file (any agent incl. sub-agents), it got an observation, and the harness did not reject it (BudgetExceeded or ADK missing-argument) — reproduces the harness `tool_calls` column; time metric `agent_time_s` (session clock) vs `solve_time` (incl. sandbox overhead, counts toward the 12 h cap) — [trace_analysis.py](src/rethinking_deeply/trace_analysis.py); decision recorded in [progress/fix_backlog.md](progress/fix_backlog.md).
- Termination categories: `context_window`, `session_timeout`, `sandbox_error`, `submitted`, `tool_budget`, `ended_no_submit`, `unknown`. Failure modes (in order): `resolved` → `env_broken` → `no_patch` → `wrong_file` → `partial_files` → `right_file_import_error` (hidden tests failed to collect) → `right_file_wrong_fix`, judged against the gold patch's non-test files — [trace_analysis.py](src/rethinking_deeply/trace_analysis.py) (`_termination`, `_failure_mode`).
- Per-task metrics include tool/time/turn utilisation, max prompt tokens and `context_util`, compactions (prompt drops below 80% of previous call, `COMPACTION_DROP = 0.8`), nudges, misuse rate, first-edit call/time, gold surfaced/read/edited, delegations and delegation time, calls by phase (explore/edit/verify/review), regex message modes (exploring/confident/stalling) — [trace_analysis.py](src/rethinking_deeply/trace_analysis.py).
- `Experiment.audit()` flags prompt vs config budget mismatches, `max_output_tokens > 8192`, unused files, enforced vs archived limits, tool-count mismatches — [progress/fix_backlog.md](progress/fix_backlog.md); computed audits: vanilla_run1 → "prompt states [6] minutes; eval_config enforces 7" and "[50] tool calls; eval_config enforces 60"; vanilla_run2 → `max_output_tokens=12288` on both agents ("any prompt above 20480 tokens raises ContextWindowExceededError"); vanilla_run3 → derived tool count differs on 3 tasks.
- CLI: `uv run rethinking-deeply summary|report|compare|trace`; `compare PARENT CHILD` prints paired flips + McNemar overall and per repo, failure-mode shift, config diff, flipped tasks — [src/rethinking_deeply/cli.py](src/rethinking_deeply/cli.py).
- `mcnemar_exact(gained, lost)` = two-sided exact binomial test on discordant pairs; `task_matrix()` buckets tasks into never / sometimes / always solved across runs — [src/rethinking_deeply/compare.py](src/rethinking_deeply/compare.py).
- Tests: `tests/test_trace_analysis.py` covers command classifiers, call outcome classification, path/patch parsing, `env_signature`, `mcnemar_exact` (e.g. (5,3) → 0.7265625; (10,0) → 2/1024), a synthetic trace with a sub-agent result on an author-less system step, a two-call step, a malformed-arg rejection, a BudgetExceeded rejection and a timeout cut-off, and a real-data reconciliation test per experiment — [tests/test_trace_analysis.py](tests/test_trace_analysis.py). Computed run of `uv run pytest`: **31 passed, 1 failed** (`test_tool_counts_reconcile_with_harness[vanilla_run3]`: derived count ≠ harness on `fastapi_14986`, `rich_4006`, `fastapi_11194`), matching the open backlog item — [progress/fix_backlog.md](progress/fix_backlog.md).
- `notebooks/experiment_analyzer.ipynb` (45 cells, standard per-run report; set `EXPERIMENT` and `PARENT`): 1 Integrity (audit, limits); 2 Where tasks are lost (solve-funnel bar chart over solvable tasks; failure mode × termination); 3 Budget (histogram of agent time per task, resolved vs not, with session-limit line; bar chart of resolve rate by first-edit call bucket 1–10/11–15/16–20/21–30/31–60/never); 4 Tool use (outcome × function table); 5 Context (histogram of largest prompt per task); 6 Sub-agents (delegation reports naming gold); 7 Message modes; 8 Against parent (paired flips, McNemar, config diff); 9 All experiments (bar chart of `rate_solvable` on the shared tasks); 10 Drill-down + saving `tasks_/calls_` parquet — [notebooks/experiment_analyzer.ipynb](notebooks/experiment_analyzer.ipynb). Saved state currently `EXPERIMENT = "0.17_run7"`, `PARENT = "0.17_run4"`.
- `notebooks/experiment_manifold.ipynb` is **not** an analysis notebook: it zips a submission bundle (`compress_submission`, `traverse_zipfile`) and still points at the old `submission_logs/vanilla` path and `~/Downloads` (backlog P3 item) — [notebooks/experiment_manifold.ipynb](notebooks/experiment_manifold.ipynb); [progress/fix_backlog.md](progress/fix_backlog.md).
- Protocol: change one variable per run against a named parent; compare with paired flips (gained/lost, McNemar), not totals; "a 2-task difference on 129 tasks is within run-to-run noise"; debriefs explain mechanisms from traces — [AGENTS.md](AGENTS.md). Later debriefs widen the noise band: "A net change within ±4 is noise (Run2 → Run3 flipped 8 of 87 solvable tasks)" — [trace_vanilla_run1.md](experiment_debrief/trace_vanilla_run1.md); "Run2 → Run3 → Run4 flipped 8–9 tasks per pair" — [trace_vanilla_run3.md](experiment_debrief/trace_vanilla_run3.md).
- LB noise: an identical re-submission of the `0.17_run1` zip scored 0.12 after scoring 0.17 → LB noise ≥ 0.05 on an identical bundle — [progress/experiment_runs.md](progress/experiment_runs.md) (V1_run5). The endgame plan says only a gap above ~0.08 between submissions means anything — same source.
- Backlog P2 items still open: no replicate run existed when written ("Only 16 solvable tasks ever flip between runs"), hypothesis-before-run, fixed tuning/validation split, per-experiment folders with manifests — [progress/fix_backlog.md](progress/fix_backlog.md).

### Inferences
- The methodology's strength is mechanism-level attribution (funnel, failure mode, flip tables with traced causes); its weakness is power: with ~8–9 flips per run pair on 87 solvable tasks, McNemar can only detect effects of roughly ≥ 6–7 net tasks, so nearly every V1/V2 comparison is "not significant" by construction.
- Several V2 runs violated the one-variable rule (V2_run1: 4 variables vs its anchor; V2_run2: 3 vs its parent; V2_run3: verifier + requirements/repro step + intent comments), which the debriefs acknowledge and partly work around with within-run stratification (e.g. verifier-called vs not).

### Gaps
- The `n_subagent_overflow` column is 0 for all V2 runs even though the debriefs count 4 (run1) and 11 (run2) sub-agent overflows: computed outcome counts of agent-tool calls are run1 `{ok 64, error_other 4, subagent_empty 3, no_observation 1}`, run2 `{ok 54, error_other 11, no_observation 1}` — the overflow lands in `error_other`, so the classifier's `context_overflow` branch does not catch it (tooling inconsistency; the debriefs counted overflows by hand).
- Verifier verdicts are not a column yet (open backlog item), so verdict × resolved figures come from ad-hoc scripts in the debrief.

## Q5. Compute budget and how runs were executed

### Takeaway
Local evaluations ran on Kaggle 4×L4 notebooks (same hardware as the LB), which are expensive: a 129-task run takes ~11–12 wall-hours, about 24 quota-hours at the 2× L4 drain. This forced the 75-task subset early, and later 30-task and 55-task subsets; LB submissions were used as free validation.

### Cited Findings
- Kaggle 4×L4 used for evaluation/validation (same hardware as the LB); Colab for fine-tuning — [progress/v3_endgame_plan.md §1](progress/v3_endgame_plan.md).
- Quota as of 23 Nov: 18 h this week + 45 h next week in quota hours; 2× drain on 4×L4 → 31.5 wall-hours total; one 129-task dev run ≈ 12 wall-h ≈ 24 quota-h "not affordable, so never run the dev set locally again"; a 55-task eval set ≈ 5.3 wall-h ≈ 10.6 quota-h — [v3_endgame_plan.md §1.1](progress/v3_endgame_plan.md).
- Wall time per evaluated task, all overheads: ~5.5 min (`vanilla_run3`: 11.90 h / 126 tasks) — [v3_endgame_plan.md](progress/v3_endgame_plan.md).
- Summed solve time (computed from parquets): vanilla_run1 6.92 h / 75; vanilla_run2 6.90 h / 75; vanilla_run3 11.90 h / 126; V1 `0.17_run4` 11.29 h / 129; `0.17_run3` 11.74 h / 129.
- Local harness CLI (`swegemma eval`) supports `--concurrency`, sharding and docker/subprocess sandboxes; writes `summary.json`, `task_results.jsonl`, patches, test outputs, traces and logs — [competition_harness.md §9](progress/competition_harness.md).
- Strong public bundles referenced: 0.18 LB single agent at 8 min / 28 calls / 240 s; 0.24 LB with graph tools unregistered + contract-first prompt — [progress/competition_tuning_discussion.md](progress/competition_tuning_discussion.md).

### Inferences
- The 12-hour cap applies equally to local dev runs on 129 tasks: vanilla_run3 literally hit it locally (126/129 at 11.90 h), so local runs double as a cap test.

### Gaps
- The Kaggle notebook used to drive local runs (concurrency, shard settings) is not in the repo; I could not confirm the per-run concurrency.

## Q6. V2 architecture: agents, prompts, budget sharing, and run-to-run diffs

### Takeaway
V2 is a root `LlmAgent` (`swe_baseline_agent`) with the six standard tools plus one sub-agent wired as an `agent_tool` with `skip_summarization: true`. Runs 1–2 used an **early** read-only localiser (`code_analyzer_agent`, called first, XML `<ANALYSIS_REPORT>`); run 3 replaced it with a **late** verifier (`code_verifier_agent`, `run_command` only, called once after a patch + repro, XML `<VERIFICATION_REPORT>`). The sub-agent has its own context but shares the one per-task budget (60 calls / 7 min); its call caps exist only in prompt text.

### Cited Findings
- Wiring (all three runs): root `name: swe_baseline_agent`, `model: gemma-4-31b-it-qat-w4a16-ct`, `adapter: null`, tools `run_command, read_file, edit_file, write_file, get_status, submit_patch` + `agent_tool: {config_path: sub_agents/<file>.yaml, skip_summarization: true}`; instructions and sampling via `!include` — [submission_vanilla_run1/agent.yaml](submission_logs/submission_vanilla_run1/agent.yaml); [run2/agent.yaml](submission_logs/submission_vanilla_run2/agent.yaml); [run3/agent.yaml](submission_logs/submission_vanilla_run3/agent.yaml).
- `agent_tool` + `skip_summarization: true` returns the sub-agent's final text to the main agent; the sub-agent's context is separate — [AGENTS.md](AGENTS.md). The harness reference recommends this pattern to keep `read_file` output out of the root context — [competition_harness.md §10.4](progress/competition_harness.md).
- Budget sharing: "Its calls and time come out of the shared per-task budget"; "No config field limits a sub-agent" — [trace_vanilla_run1.md §0](experiment_debrief/trace_vanilla_run1.md); [AGENTS.md](AGENTS.md).
- **Run 1 analyzer** (`sub_agents/code_analyzer.yaml`): `code_analyzer_agent`, "Analyzes repository source files to locate the root causes for a problem.", tools `run_command, read_file, get_status`, same sampling file as main (temp 0.2, top_k 64, top_p 0.95, thinking 2048, max output 8192) — [submission_vanilla_run1/sub_agents/code_analyzer.yaml](submission_logs/submission_vanilla_run1/sub_agents/code_analyzer.yaml); [configs/sampling.yaml](submission_logs/submission_vanilla_run1/configs/sampling.yaml). Prompt (2,264 chars): "max 10 tool calls", read-only, `git grep -n -F` then `read_file`, up to 3 ranked findings, output `<ANALYSIS_REPORT><FINDING rank="1"><FILE_PATH>…<LINE_RANGE>…<EXPLANATION>…` or `<NO_FINDINGS>` — [run1/prompts/analyzer.md](submission_logs/submission_vanilla_run1/prompts/analyzer.md).
- **Run 1 main prompt** (5,317 chars, "elite, deterministic Execution Agent"): call the analyzer as Call 1 and do not search yourself; Branch A (read rank-1 file/lines) or Branch B (`<NO_FINDINGS>` → repro script); edit before Call 16; python-heredoc edit fallback; verify calls 16–23; submit calls 24+; stop exploring at Call 35 / 5 min. It states "50 tool calls total; hidden 6-minute wall-clock limit" and names the tool `code_analyzer(issue_description)` — both wrong vs the enforced 60/7 and the registered `code_analyzer_agent(request)` — [run1/prompts/system.md](submission_logs/submission_vanilla_run1/prompts/system.md); [trace_vanilla_run1.md §0](experiment_debrief/trace_vanilla_run1.md).
- **Run 2 vs run 1** (3 variables): main prompt rewritten 5,317 → 10,041 bytes (exit-code table, Pydantic V2/typing primer, FastAPI repro-script template, outdated-workspace-tests policy, "edit mandate" before Call 20, budget/tool name corrected to 60 / 7 min / `code_analyzer_agent(request)`); analyzer prompt 2,264 → 4,978 bytes (same primer + exit-code table, ≤ 80 lines per read, "stop at 7 of 10 calls", search-first); `max_output_tokens` 8192 → 12288 in the shared sampling file — [run2/prompts/system.md](submission_logs/submission_vanilla_run2/prompts/system.md); [run2/prompts/analyzer.md](submission_logs/submission_vanilla_run2/prompts/analyzer.md); [run2/configs/sampling.yaml](submission_logs/submission_vanilla_run2/configs/sampling.yaml); [trace_vanilla_run2.md §0](experiment_debrief/trace_vanilla_run2.md). (Byte counts from `wc -c`; the debrief quotes 10,037 / 4,976 chars.)
- **Run 3** (parent V1 `0.17_run4`, analyzer dropped): main prompt = Run4 prompt + verifier workflow (8,108 → 12,461 chars): budget "SHARED with the verifier… plan for about 30 calls of your own"; edit by Call 14; calls 15–17 write a numbered REQUIREMENTS list and `/tmp/repro.py`; call the verifier once only if ≥ 180 s remain; PASS → submit immediately; FAIL → one ≤ 4-call revision then submit; never revert to an empty diff; intent comment above every changed block (no colons); `get_status` tied to actions ("right after Call 15 and before the verifier"); a note that a continuation message after the report is normal — [run3/prompts/system.md](submission_logs/submission_vanilla_run3/prompts/system.md); diff vs [submission_0.17_run4/prompts/system.md](submission_logs/submission_0.17_run4/prompts/system.md).
- **Run 3 verifier** (`sub_agents/verifier.yaml`): `code_verifier_agent`, tools `run_command` only, own sampling (temp 0.1, thinking 1024, `max_output_tokens` 4096); prompt 8,354 chars: "at most 6 tool calls", read-only (no git stash/checkout/reset/restore/clean/apply), no new tests, checks in order (1 `git diff` + intent, 2 imports, 3 repro on patched code and on original code extracted via `git archive HEAD` into `/tmp/base`, 4 up to two existing test files, 5 re-run a failing test on original to separate pre-existing failures), verdict PASS/FAIL/INCONCLUSIVE with `<ASSESSMENT>`, `<CHECKS>`, `<FAILURES>`, `<UNMET_REQUIREMENTS>`; it embeds the issue via `{problem_description?}` (optional ADK state key, allowed) — [run3/sub_agents/verifier.yaml](submission_logs/submission_vanilla_run3/sub_agents/verifier.yaml); [run3/prompts/verifier.md](submission_logs/submission_vanilla_run3/prompts/verifier.md); [run3/configs/verifier_sampling.yaml](submission_logs/submission_vanilla_run3/configs/verifier_sampling.yaml); [trace_vanilla_run3.md §0](experiment_debrief/trace_vanilla_run3.md).
- Run 3 main sampling: thinking 1024, max output 8192, temp 0.2 (same as V1 Run4) — [run3/configs/sampling.yaml](submission_logs/submission_vanilla_run3/configs/sampling.yaml).
- Naming history: the V2_run1/2 debriefs planned this verifier run as `vanilla_run4` and advised **not** running an earlier prepared `vanilla_run3` bundle (analyzer + verifier, two prompt-capped sub-agents); that bundle was never run and the folder `submission_vanilla_run3` now holds the verifier-only "Run V" — [trace_vanilla_run3.md §0](experiment_debrief/trace_vanilla_run3.md); [trace_vanilla_run1.md "Next steps"](experiment_debrief/trace_vanilla_run1.md).
- Minor plan-vs-run discrepancy: the V2_run2 debrief specified the verifier file as `sub_agents/code_verifier.yaml` with tools `run_command` + `get_status`; the archived bundle is `sub_agents/verifier.yaml` with `run_command` only — [trace_vanilla_run2.md §3 amendments](experiment_debrief/trace_vanilla_run2.md) vs [run3/sub_agents/verifier.yaml](submission_logs/submission_vanilla_run3/sub_agents/verifier.yaml).
- Timeline (git): vanilla prompt results first logged 2026-11-05 (`8f82bbb`); bundles renamed to `submission_vanilla_run1/2` on 2026-11-16 (`4997ef9`); run1/run2 debriefs 2026-11-20 (`b823a81`); run3 bundle and debrief 2026-11-23 (`d3fc7be`, `d636673`) — `git log --date=short`.

### Inferences
- The V2 hypothesis was the harness doc's own tip: isolate exploration context in a sub-agent. The design never had a hard sub-agent budget because the bundle schema offers none; that structural fact, not the prompts, decides most V2 outcomes.
- Recommended architecture figure: root agent box with 6 tools + one `agent_tool` edge to a sub-agent box (own context, own sampling), both drawing from a single shared "60 calls / 420 s" budget bar; show the analyzer at t≈0 (runs 1–2) and the verifier at t≈178 s (run 3) on a session timeline.

### Gaps
- No V2 bundle used `sub_agents:` transfer, `SequentialAgent`/`LoopAgent`, `output_key` or `include_contents`; alternatives that might allow structural bounds were not tested.

## Q7. V2 headline numbers and paired flips

### Takeaway
No V2 run beat its V1 counterpart: run1 22/75 (0.524 solvable) resolves exactly V1 Run1's set; run2 18/75 (0.429) loses 4 with 0 gains; run3 34/126 (0.405 solvable) is −1 net vs its parent `0.17_run4` and overran the 12-hour cap. All differences are inside the project's noise band; McNemar p ≥ 0.125 everywhere.

### Cited Findings
- Headlines (computed with `Experiment(...).headline()` / `summary_table`; match [progress/experiment_runs.md](progress/experiment_runs.md) and the debriefs):

| Run | Tasks | Resolved | Raw rate | Solvable (n) | Solvable rate | Eval hours | Session timeouts | Submitted | Median calls | Median agent time | Max prompt p90 | Compactions/task | LB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vanilla_run1 | 75 | 22 | 0.293 | 42 | 0.524 | 6.92 | 30 | 43 | 30 | 359 s | 21,188 | 0.41 | not submitted |
| vanilla_run2 | 75 | 18 | 0.240 | 42 | 0.429 | 6.90 | 38 | 37 | 29 | 388 s | 19,868 | 0.49 | 0.12 |
| vanilla_run3 | 126 of 129 | 34 | 0.270 | 84 | 0.405 | 11.90 | 37 | 84 | 29 | 359 s | 17,621 | 1.16 | not submitted |
| V1 0.17_run1 (ref) | 75 | 22 | 0.293 | 42 | 0.524 | 6.94 | 16 | 57 | 28 | 342 s | 16,374 | 1.47 | 0.17 (later 0.12 on resubmit) |
| V1 0.17_run3 (ref) | 129 | 36 | 0.279 | 87 | 0.414 | 11.74 | 45 | 78 | 28 | 346 s | 15,735 | 1.37 | 0.13 |
| V1 0.17_run4 (ref) | 129 | 35 | 0.271 | 87 | 0.402 | 11.29 | 42 | 83 | 26 | 343 s | 15,625 | 1.38 | 0.13 |

  Sources: computed from [experiment_logs/](experiment_logs/) and [traces/](traces/); LB from [progress/experiment_runs.md](progress/experiment_runs.md).
- On the common 75 tasks (computed `summary_table(tasks=shared75)`): 0.17_run1, 0.17_run3, 0.17_run4 and vanilla_run1 all resolve 22/75 (0.524 solvable); vanilla_run2 18; vanilla_run3 21 (0.500). Eval hours on those 75: 6.94 / 6.72 / 6.46 / 6.92 / 6.90 / 6.83.
- Failure modes (computed): run1 `{env_broken 33, resolved 22, no_patch 7, partial_files 6, right_file_wrong_fix 5, wrong_file 2}`; run2 `{env_broken 33, resolved 18, no_patch 13, partial 6, wrong_fix 4, wrong_file 1}`; run3 `{env_broken 42, resolved 34, wrong_fix 19, partial 14, no_patch 9, wrong_file 6, import_error 2}`.
- Paired flips (computed with `compare()`; exact McNemar):

| Child vs parent | Shared n | Parent rate | Child rate | Gained | Lost | Net | p |
|---|---|---|---|---|---|---|---|
| vanilla_run1 vs 0.17_run1 (origin) | 75 | 0.293 | 0.293 | 0 | 0 | 0 | 1.000 |
| vanilla_run1 vs 0.17_run3 (anchor) | 75 | 0.293 | 0.293 | 1 (`fastapi_9753`) | 1 (`fastapi_14419`) | 0 | 1.000 |
| vanilla_run1 vs 0.17_run4 | 75 | 0.293 | 0.293 | 0 | 0 | 0 | 1.000 |
| vanilla_run2 vs vanilla_run1 (parent) | 75 | 0.293 | 0.240 | 0 | 4 (`fastapi_14492`, `9753`, `5624`, `9425`) | −4 | 0.125 |
| vanilla_run2 vs 0.17_run3 | 75 | 0.293 | 0.240 | 0 | 4 (`14492`, `5624`, `14419`, `9425`) | −4 | 0.125 |
| vanilla_run2 vs 0.17_run1 / 0.17_run4 | 75 | 0.293 | 0.240 | 0 | 4 | −4 | 0.125 |
| vanilla_run3 vs 0.17_run4 (parent) | 126 | 0.278 | 0.270 | 3 (`rich_4079`, `rich_3777`, `rich_3521`) | 4 (`fastapi_14851`, `rich_3772`, `rich_3676`, `rich_3506`) | −1 | 1.000 |
| vanilla_run3 vs 0.17_run3 (best local V1) | 126 | 0.286 | 0.270 | 3 | 5 | −2 | 0.727 |
| vanilla_run3 vs 0.17_run1 (best LB V1) | 75 | 0.293 | 0.280 | 0 | 1 (`fastapi_14851`) | −1 | 1.000 |
| vanilla_run3 vs vanilla_run2 | 75 | 0.240 | 0.280 | 4 | 1 | +3 | 0.375 |

  All four run2 losses are fastapi tasks that went `resolved → no_patch`; all of run3's gains/losses vs Run4 are in rich except `fastapi_14851` (→ `right_file_import_error`) — computed `flip_table`.
- vanilla_run3 did not finish: 126 of 129 tasks at 11.90 h; missing `rich_3061`, `rich_3063`, `rich_3064` (none resolved by Run4, so no bias to the comparison); ~12.2 h projected for 129 → over the cap; "On the LB this bundle would most likely error" — [trace_vanilla_run3.md §0](experiment_debrief/trace_vanilla_run3.md); [experiment_runs.md](progress/experiment_runs.md).
- vanilla_run2's LB 0.12 "matches the direction" of its local result — [trace_vanilla_run2.md](experiment_debrief/trace_vanilla_run2.md); but the identical 0.17 bundle also scored 0.12 on resubmission (LB noise ≥ 0.05) — [experiment_runs.md](progress/experiment_runs.md).

### Inferences
- The best-supported summary is "V2 = V1 ± noise, at equal or higher time cost": three architectures/prompt sets (V1 Run1, V1 Run3/Run4, V2 Run1) resolve the identical 22 tasks on the 75-subset, suggesting a capability ceiling on the solvable set rather than an orchestration ceiling.
- vanilla_run2's −4 is the only consistent-direction signal (4 losses, 0 gains, each with a traced mechanism) but is still p = 0.125.

### Gaps
- No V2 replicate exists, so the within-V2 noise floor is unmeasured; the ±4 band comes from V1 run pairs.

## Q8. Mechanisms from the debriefs: what went right and wrong with sub-agents

### Takeaway
The early analyzer solved a problem V1 did not have (localisation was already ~90%+), consumed 27–41% of the clock, could not be capped by prompt, overflowed its uncompacted context, and was followed by main-agent re-exploration anyway. The late verifier was bounded but only reached tasks that were already succeeding, its verdicts barely tracked hidden tests (the agent's own repro passed 59/59), and its fixed costs pushed the run past 12 hours.

### Cited Findings
**Early analyzer (runs 1–2)**
- Delegation rate: 71/75 tasks (72 delegations) in run1; 66/75 in run2 (5 solvable tasks never delegated despite the corrected tool name) — [trace_vanilla_run1.md §0, §3](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §0, §3](experiment_debrief/trace_vanilla_run2.md).
- Delegation duration median / mean / max: run1 109 / 128 / 381 s; run2 120 / 140 / 365 s — [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md). Computed p90: run1 261 s, run2 275 s (run3 verifier: median 56 s, p90 93 s, max 174 s).
- Prompt caps did not bind: run1 36/71 delegations exceeded "max 10 tool calls" (median 11, p75 20, max 47; per-delegation recount 35/72); run2's stricter "stop at 7 of 10" + ≤ 80-line reads made it worse: median 14 calls, 44/66 (67%) over cap, only 7 delegations checked `get_status`, reads 378 → 443 — [trace_vanilla_run1.md §3](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md). Conclusion: "no prompt-only cap bounds a sub-agent. The bundle has no config field that can." — [trace_vanilla_run2.md Bottom line](experiment_debrief/trace_vanilla_run2.md).
- Share of the shared budget (computed): sub-agent tool calls were 42.4% (950 calls) of all counted calls in run1, 44.6% (1,036) in run2, 13.2% (520) in run3. Debrief means (solvable): resolved tasks 63 s / 27% of agent time, unresolved 154 s / 40% (run1); 60 s / 24% vs 155 s / 41% (run2) — [trace_vanilla_run1.md §3](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md).
- Context isolation moved, rather than removed, the pressure: main-agent compactions fell to ~0.3–0.5 per task (V1 ~1.4), but the sub-agent's context is **never compacted** (all compactions on the main agent) and overflowed 4× in run1 (prompt reached 23,579 tokens with 8,192 output) and 11× in run2 (all died between 19,442 and 20,477 prompt tokens, i.e. at the 32,768 − 12,288 = 20,480 line; at 8,192 output, 8 run1 sub-agents survived above 20,480). Main-agent prompt peaks rose (p90 21,188 vs 15,686 in Run3) because reports run up to 21k chars — [trace_vanilla_run1.md §3, §5](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md).
- Failed delegations are fatal: 8/71 failed in run1 (4 overflow, 3 empty, 1 no observation), 12/66 (18%) in run2; across both runs **0 of 9 solvable tasks hit by a failed delegation resolved**; a failed delegation costs ~260 s (~60% of the clock) — [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md).
- Report quality: rank-1 `<FILE_PATH>` is a gold file in 28/39 (run1) and 24/37 (run2) first delegations on solvable tasks; rank-1 gold + main agent patched it → 17/25 (run1), 11/18 (run2) resolved; wrong/missing/failed → 2/11 and 3/13 — [trace_vanilla_run1.md §3](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §3](experiment_debrief/trace_vanilla_run2.md). XML compliance 32/40 (run1), 50/66 (run2); `<NO_FINDINGS>` was used once (run1) and never (run2), so Branch B never triggered in run2.
- Localisation was not the bottleneck: V1 already read the gold file in 88–93% of solvable tasks; V2 run1 95%, run2 93% — [trace_vanilla_run1.md §2, Bottom line](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §2](experiment_debrief/trace_vanilla_run2.md).
- Duplicate exploration: after the report the main agent still made ~3.5–3.9 searches and 6–7.5 reads per task (run1: 390 of 617 post-report calls were exploration; run2: 751 of 1,187), ignoring "do not waste turns re-searching"; explore phase 72–79% of budgeted calls — "Localisation is paid for twice" — [trace_vanilla_run1.md §3, §6](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §3, §6](experiment_debrief/trace_vanilla_run2.md).
- Where it hurt: the read → edit drop. Run1: 9 solvable tasks never edited (Run3: 5); all 7 no-patch failures sat behind long delegations; in 10 of 13 solvable timeouts the delegation alone took ≥ 160 s. Run2: 14 never edited, no-patch 13, 10 of 17 solvable timeouts behind a ≥ 160 s delegation; timed-out sessions took 65% of eval time — [trace_vanilla_run1.md §2, §5](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §2, §5](experiment_debrief/trace_vanilla_run2.md).
- Resolve rate by first-edit call (run1, solvable): 1–10 → 92% (12 tasks), 11–15 → 71%, 16–20 → 25%, 21–30 → 43%, 31–60 → 33%, never → 11% (9) — [trace_vanilla_run1.md §4](experiment_debrief/trace_vanilla_run1.md).
- Prompt-bug cost (run1): `fastapi_15785` used all 60 calls (26 in the sub-agent) and submitted an empty patch reasoning "the prompt says 50 tool calls total. I've used 60" — [trace_vanilla_run1.md §0](experiment_debrief/trace_vanilla_run1.md).
- Run2-specific mechanisms: `max_output_tokens` 12288 → overflow line 20,480 (harmful); Pydantic/FastAPI primer → fastapi 17 → 13, 0 gained, +750 tokens per sub-agent turn; repro template moved work before the edit (pre-edit repro runs 1.8 → 2.6 per task; `fastapi_9753` ran 13 repro scripts and never edited); exit-code table → `command_failed` 19 → 6 (small gain) — [trace_vanilla_run2.md §8](experiment_debrief/trace_vanilla_run2.md).
- Side observation: `edit_file` rejections nearly vanished in run1 (2/79 on solvable tasks vs 18/126 in Run3), but run2 showed this was task mix (30 rejections, all in 4 env-broken fastapi tasks with annotated parameters splitting at `: `) — [trace_vanilla_run1.md §6](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §6](experiment_debrief/trace_vanilla_run2.md).
- Generation speed: thinking 2048 brought back long turns (slow-turn seconds > 40 s per task: 73 in run1/run2 vs 22 in Run3 at thinking 1024) — [trace_vanilla_run1.md §5](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md §5](experiment_debrief/trace_vanilla_run2.md).

**Late verifier (run 3)**
- Bounded: 65 delegations in 65 tasks, never twice; called at median call 18 / 178 s; duration median 56 s, p90 93 s, max 174 s; inner calls median 8, max 15 (prompt says 6; > 6 in 41 of 60); 520 budgeted calls (13%); ~1.0 h of verifier time per run; the V2_run2 kill rule (median > 10 calls or > 120 s, > 25% over 10 calls, p90 > 180 s) did not fire — [trace_vanilla_run3.md §3, §9](experiment_debrief/trace_vanilla_run3.md).
- Rule violations: 16 of 65 started with < 180 s left (9 with < 120 s); 5 cut off by the clock with no report — [trace_vanilla_run3.md §3](experiment_debrief/trace_vanilla_run3.md).
- Selection / reach: solvable tasks that called it resolved 26/43 (60%) — exactly Run4's 26 on the same tasks; those that never called it 8/41 (Run4 9); 21 of 25 solvable clock-outs never reached it — [trace_vanilla_run3.md §3](experiment_debrief/trace_vanilla_run3.md).
- Signal: PASS → 21/32 resolved (66%), FAIL → 4/8 (50%), base 60%; `repro_patched: pass` on 59/59 reports; 7 of 8 FAILs came from existing tests failing, and 4 of those resolved anyway because the hidden `test_patch` rewrites the tests that pin the old behaviour — [trace_vanilla_run3.md §3](experiment_debrief/trace_vanilla_run3.md).
- Action on verdict: PASS → submit followed 48/51 (cost `rich_3676`, submitted a partial patch at 237 s that Run4 had completed); FAIL → only 2/8 edited; no patch reverted to empty — [trace_vanilla_run3.md §3](experiment_debrief/trace_vanilla_run3.md).
- Fixed costs on every task: starting prompt 5,420 vs 4,265 tokens; 63 continuation nudges (Run4: 6), about one per returned report; tasks that never called the verifier still took +29 s each (383 vs 354 s); +0.91 h on 126 tasks — [trace_vanilla_run3.md §1, §4](experiment_debrief/trace_vanilla_run3.md). Computed nudge totals are similar in runs 1–2 (72 and 67), so the post-`agent_tool` continuation nudge is a general V2 cost.
- Intent comments: in 66/75 solvable patches, 20.5% of added lines; 4 contained a colon despite the rule; `edit_file` rejected share 15.6% → 19.8%; one comment broke a CSS string template (`rich_3944`) — "No measurable benefit, and one measured harm" — [trace_vanilla_run3.md §7](experiment_debrief/trace_vanilla_run3.md).
- Transferable win: tying `get_status` to actions raised usage from 32/87 (Run4) to 62/84 solvable tasks — [trace_vanilla_run3.md §7](experiment_debrief/trace_vanilla_run3.md). (V1 `0.17_run5` later tested a stall rule built on it; it never fired — [experiment_runs.md](progress/experiment_runs.md).)
- Wrong fixes stayed too small: median 6 changed lines (4 excl. comments) vs 12 in the gold patch — [trace_vanilla_run3.md §2](experiment_debrief/trace_vanilla_run3.md).
- Early vs late summary: analyzer reaches every task (95%) at call 0 but has nothing to verify and adds nothing; verifier reaches only the easy half (52% of tasks) at the scarcest time; "a late sub-agent cannot help the tasks that fail, and it costs every task" — [trace_vanilla_run3.md §4](experiment_debrief/trace_vanilla_run3.md).

### Inferences
- Under a 7-minute, single-model, shared-budget regime, a sub-agent only pays if it **replaces** main-agent work with information the main agent cannot get cheaply; neither placement did. The debrief's own re-entry condition: replace work, ≤ +0.2 h per 129 tasks, and use independent evidence (e.g., an issue reading that never sees the agent's REQUIREMENTS/repro) — [trace_vanilla_run3.md "Next steps"](experiment_debrief/trace_vanilla_run3.md).
- "Self-verification by the same model on its own repro" is structurally blind to the dominant failure (right file, wrong/incomplete fix: 19 tasks), which is the bridge argument into V3 (changing the model's behaviour via LoRA rather than adding orchestration).

### Gaps
- No per-delegation token or latency breakdown separating thinking time from tool time inside sub-agents.
- The effect of intent comments cannot be separated from the verifier in run3 (second variable).

## Q9. Relationship to V1 and V3, and recommended figures/tables

### Takeaway
V2 branched from V1 `0.17_run1` (runs 1–2) and later from V1 `0.17_run4` (run 3); it closed with the decision that `0.17_run4` stays the base and that the remaining lever — the wrong fix in the right file — lies outside prompt/orchestration, i.e. a skill or LoRA adapter (V3).

### Cited Findings
- Lineage: vanilla_run1 derived from `0.17_run1` (anchor `0.17_run3`); vanilla_run2 parent vanilla_run1; vanilla_run3 parent `0.17_run4` — [trace_vanilla_run1.md](experiment_debrief/trace_vanilla_run1.md); [trace_vanilla_run2.md](experiment_debrief/trace_vanilla_run2.md); [trace_vanilla_run3.md](experiment_debrief/trace_vanilla_run3.md).
- V2 outcomes fed V1: "Close the analyzer-first line"; `max_output_tokens` ≤ 8192 main, 4096 sub-agents; no domain primers/templates in the main prompt; `0.17_run4` stays the base at 11.29 h; any change must be time-neutral (≤ 11.3 h, ≤ 5.3 min/task); drop verification process and intent comments; carry the action-anchored `get_status` idea to V1 — [trace_vanilla_run2.md "Next steps"](experiment_debrief/trace_vanilla_run2.md); [trace_vanilla_run3.md "Next steps"](experiment_debrief/trace_vanilla_run3.md).
- Lead into V3: "The wrong fix in the right file (17–19 tasks) is still untouched by any prompt or sub-agent… the next lever is outside the prompt text: a skill or a LoRA adapter" — [trace_vanilla_run3.md](experiment_debrief/trace_vanilla_run3.md). V3 run1 (`adapter: main_lora`, parent `0.17_run4`, no sub-agents) scored 33/87 vs Run4 35/87, +4/−6, p = 0.75, 13% slower — [experiment_runs.md](progress/experiment_runs.md). Final picks: the `0.17_run4` prompt, no adapter, no sub-agents, 7 or 8 min — [experiment_runs.md "Endgame"](progress/experiment_runs.md).
- `experiment_runs.md` section header calls V3 "LoRA Adapters (No Sub-Agents, No Skills)" and V2 "Sub-Agents (No Adapters, No Skills)" — skills were never tested in any phase — [experiment_runs.md](progress/experiment_runs.md).

### Inferences
Recommended figures/tables for the report (all reproducible from `Experiment` frames):
1. **Architecture diagram** (V1 vs V2-early vs V2-late): root agent + tools; `agent_tool` edge with `skip_summarization`; separate context boxes; one shared 60-call / 420 s budget bar; compaction present only on the root.
2. **Session timeline strip** (median task): analyzer occupying 0–109 s (runs 1–2) vs verifier at 178–234 s (run 3), with first-edit markers (resolved vs unresolved).
3. **Headline + paired-flip table** (Q7 tables), with LB column and the LB-noise caveat.
4. **Delegation-cost distributions**: histogram/ECDF of delegation seconds (run1, run2, run3) and of sub-agent calls per delegation with the prompt cap (10 / 10 / 6) as a vertical line — shows caps ignored.
5. **Sub-agent overflow scatter**: last sub-agent prompt tokens vs delegation, with overflow lines at 24,576 (run1) and 20,480 (run2).
6. **Solve funnel** side by side (V1 Run3 vs V2 run1 vs run2) on the 42 solvable tasks: highlight the read → edit drop.
7. **Resolve rate by first-edit call** bars (V2 run1/run2/run3 vs Run4).
8. **Verifier verdict × resolved** 2×3 table (PASS/FAIL/none) with base rate.
9. **Eval-hours bar vs the 12 h cap** (scaled to 129 tasks): Run4 11.29, Run3 11.74, V2 run1/run2 ~11.9 projected, V2 run3 ~12.2 projected.
10. Methodology figures: the env-broken breakdown (34 + 8) and the noise band (task matrix never/sometimes/always).

### Gaps
- No LB score exists for vanilla_run1 or vanilla_run3; only vanilla_run2 (0.12) was submitted, and LB noise makes it uninformative on its own.
