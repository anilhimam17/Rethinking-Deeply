# AGENTS.md

Context for any coding agent working in this repository. The full harness reference is
[progress/competition_harness.md](progress/competition_harness.md); this file is the summary.

## The competition

**Gemma 4 Developer Agent hackathon (Kaggle).** Build a software-engineering agent that fixes
real GitHub issues, SWE-bench style.

- Each task is a Python repository frozen at a base commit plus a problem statement (an issue).
  The agent works in a sandbox, edits the source, and its `git diff` becomes the prediction.
- A task is **resolved** only if, after the agent's patch and the hidden `test_patch` are
  applied, `pytest` exits 0 and every required test (`FAIL_TO_PASS` and `PASS_TO_PASS`) passes
  without being skipped.
- **Score = resolution rate** = resolved tasks / total tasks, in [0, 1].
- The agent never sees the hidden tests.

## Rules and hard limits

### What a submission is
- A zip of a **declarative bundle**: no Python entry points. Everything is YAML resolved against
  closed registries of tools and models.
- Exactly one root config: `agent.yaml` (or `agent.yml`, `root_agent.yaml`, `root_agent.yml`).
- Optional files: `eval_config.yaml`, `configs/*.yaml`, `prompts/*.md`, `sub_agents/*.yaml`,
  `skills/*/SKILL.md`, `adapters/<name>/` (PEFT LoRA).
- `!include` embeds `.md`/`.txt` as strings and parses `.yaml` recursively. Absolute paths, `..`
  and symlinks leaving the bundle are rejected.
- Allowed file types: `.yaml .yml .md .txt .py` (skill scripts only) `.json .safetensors`.
  Pickle weights (`.bin .pt .pth`) are rejected.
- Total unpacked size **under 3 GiB**, adapters included.

### Model
- **One base model for every agent: `gemma-4-31b-it-qat-w4a16-ct`.** Declaring any other model,
  or two different models, fails validation.
- Different agents may use different LoRA adapters on that model (`adapter: <name>`): at most
  8 adapters, max rank 128, `.safetensors` only.
- Served by vLLM on 4 x L4 GPUs with `max_model_len = 32768`. **Prompt tokens +
  `max_output_tokens` must fit in 32,768 on every call**, or the task dies with
  `ContextWindowExceededError`. Use `max_output_tokens: 8192` or lower.
- `generate_content_config` accepts sampling fields and `thinking_config`; it rejects `tools`,
  `system_instruction`, `http_options`, `safety_settings` and `response_schema`.

### Per-task budgets (`eval_config.yaml`, key `evaluation:`)
- Only `timeout_seconds` (per command), `max_tool_calls`, `max_time_minutes`, `max_turns` are
  read. The session ends when any one runs out.
- Our current settings: 7 minutes, 60 tool calls, 80 turns, 300 s per command.
- **The whole evaluation must finish within 12 hours or the submission errors.** Per-task time
  is chosen so the task set fits inside that cap.
- `submit_patch` and `get_status` are free (no tool-call cost). Sub-agent tool calls and time
  come out of the same per-task budget.

### Sandbox
- Offline (no network, no pip), 4 GiB RAM, 2 vCPUs, working directory `/workspace`.
- Tools: `run_command`, `read_file` (150 lines / 10,000 chars), `edit_file`, `write_file`,
  `submit_patch`, `get_status`, plus three graph tools that only work when graph data exists.
  Command output is truncated at 5,000 chars.
- Edits to test files and runner configs (`tests/`, `test_*.py`, `conftest.py`, `pytest.ini`,
  `pyproject.toml`, `setup.cfg`, `tox.ini`, ...) are **reset before scoring**. Only source fixes
  count.
- Untracked files inside `/workspace` end up in the patch. Scratch files belong in `/tmp`, written
  via `run_command`: `write_file` rejects paths outside `/workspace`.
- If the agent never calls `submit_patch`, the harness still scores whatever is in the working
  tree.

### What the bundle does not control
- Context compaction is set by the harness (`compaction_interval 5`, `overlap_size 2`,
  `token_threshold 14336`, `event_retention_size 5`). The leaderboard evaluator's settings are
  unknown, so **experiments must not depend on changing them**.
- Prefix caching is configured but never takes effect in practice.
- The harness injects up to 3 continuation nudges when a turn ends without a tool call.

## Gotchas for writing prompts and configs

- **No curly braces in prompts.** ADK substitutes `{name}` from session state; a stray `{` can
  break the instruction. `{problem_description}` and `{hints}` are the only state keys set.
- A sub-agent wired as `agent_tool` with `skip_summarization: true` returns its final text to the
  main agent; its context is separate from the main agent's.
- Prompts should state the real budget from `eval_config.yaml`; mismatches have happened before.

## This repository

| Path | Contents |
|---|---|
| `submission_logs/submission_<name>_run<N>/` | Exact bundle used for each experiment (`0.15`, `0.17` = V1 single agent; `vanilla` = V2 with sub-agents) |
| `experiment_logs/experiment_<name>_run<N>.parquet` | Per-task results: `id, task_repo, problem_statement, gold_fix, test_patch, resolved, exit_code, agent_patch_len, tool_calls, solve_time, prediction, error, trace_path, test_output_tail` |
| `traces/traces_<name>_run<N>/trace_<task>.json` | Full agent trajectories (steps, tool calls, observations, token metrics) |
| `src/rethinking_deeply/` | Trace parsing (`trace_structs.py`) and analysis (`trace_analysis.py`, `trace_utilities.py`) |
| `notebooks/` | Analysis notebooks |
| `experiment_debrief/` | Written debriefs per experiment |
| `progress/` | Harness reference, tuning notes, and `fix_backlog.md` (open bugs, check here first) |

- `traces/`, `experiment_logs/`, `analysis_logs/` and `.env` are gitignored. `.env` holds
  secrets: do not print or commit it.
- Python is managed with `uv`; run scripts with `uv run python ...`.
- The local dev set has 129 tasks (67 fastapi, 48 rich, 13 requests, 1 httpx); early runs used
  a 75-task subset. 42 tasks cannot pass locally whatever the patch: 34 fastapi tasks whose
  hidden tests import `inline_snapshot`/`dirty_equals` (not installed), and 8 `requests` tasks
  with ~190 test errors. The analyzer flags them as `env_broken` and reports `rate_solvable`.
- Analysis: `Experiment("<name>")` in `src/rethinking_deeply/` gives `tasks`, `calls` and `steps`
  frames; `notebooks/experiment_analyzer.ipynb` is the standard per-run report, and
  `uv run rethinking-deeply compare <parent> <child>` gives paired flips. Run `uv run pytest`
  after changing the analyzer.

## How experiments are run here

- Change one variable per run against a named parent run, and say which.
- Compare runs with paired flips on the same tasks (gained / lost, McNemar), not just the total:
  a 2-task difference on 129 tasks is within run-to-run noise.
- Debriefs explain mechanisms from the traces (edits, timeouts, compactions, gold-file coverage),
  not only the score.
