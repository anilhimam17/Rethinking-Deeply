# Fix Backlog

Everything flagged in the repo review of 2026-11-15/16, in the order I would fix it.
Tick items off as they land. Numbers quoted were measured on the traces in `traces/`.

## P0 — blocks the next debriefs

- [ ] **Pipeline crashes on sub-agent traces.** `Extra.from_dict` requires `author`
      (`src/rethinking_deeply/trace_structs.py:49`); 142 system steps in `traces_vanilla`
      and `traces_vanilla_v2` have only `elapsed_s` and `timestamp`. Make `author` optional.
      Must be fixed before the full `submission_vanilla` run can be analysed.
- [ ] **Tool counts disagree with the harness.** `count_toolcalls`
      (`trace_analysis.py:207`) differs from the parquet's `tool_calls` column on 71/75
      vanilla tasks and 28/129 `17_v2` tasks. Use the harness column; drop
      `code_analyzer_agent` from `budget_tools`.
- [ ] **Error metric counts empty searches.** `command_status == "error"`
      (`trace_analysis.py:128`, `:237`, `:266`) includes 215 `grep` exit-1 (no match) calls
      in `17_v2`. Read `exit_code` from `content["details"]` (a dict) and split errors into
      no-match search / failing python or pytest / edit failure / budget / timeout.
- [ ] **Notebook holds mixed outputs.** `notebooks/experiment_analyzer.ipynb` is saved as
      `17_v2` but the error cells show `vanilla_v2` numbers; `error_exp_17_v2.parquet` was
      never written. Re-run top to bottom after the fixes above.

## P1 — wrong or misleading numbers

- [ ] Only the first tool call of a step is parsed (`trace_structs.py:173`); 5 steps have 2–3.
- [ ] `step_utilization` divides all steps (incl. system/user/nudge) by `max_turns`
      (`trace_analysis.py:175`); count agent steps instead.
- [ ] `prompt_token_utilization` / `completion_token_utilization` are shares of total
      tokens, not use of a budget (`trace_analysis.py:176`). Replace with max prompt tokens
      per step against the 32,768 context limit.
- [ ] `time_utilization` uses the last trace step's `elapsed_s`; the harness `solve_time`
      is 10–18 s higher on average (max +305 s). Decide which one is the metric.
- [ ] `error_rate` denominator includes steps with no tool call (`trace_analysis.py:238`).
- [ ] Budgets are typed by hand in the notebook (`MAX_TOOL_CALLS`, `MAX_TURNS`, `N_TASKS`);
      load them from `submission_logs/<exp>/eval_config.yaml`. `n_tasks` is unused.
- [ ] Regex classifier: trailing `\b` makes `plan:` and `now passes!` unmatchable
      (`trace_utilities.py:14`, `:24`); 48% of messages are "undetected mode".
- [ ] `extract_model_name` assumes `.../<model>/<version>` (`trace_utilities.py:47`).
- [ ] `generate_taskoutcome_report` crashes on a trace with no parquet row or zero total
      tokens (`trace_analysis.py:176`, `:183`).
- [ ] `construct_expenditure_frame` is built twice per task (error report + all-error report).
- [ ] `ExperimentReport.__init__` prints "Failed accessing…" and then crashes anyway; raise.

## P1 — submission records that do not match what ran

- [ ] `submission_0.17/eval_config.yaml` says `max_time_minutes: 7`, but the `17` traces
      report an 8.0-minute limit (`Agent exceeded session timeout (8.0 min)`, `get_status`
      shows 8.0). The archived config of the best LB run is not the one that ran locally.
- [ ] `submission_0.17_v2/prompts/system.md` tells the agent "50 tool calls" and "stops at
      8 minutes"; the config enforces 60 calls and 7 minutes.
- [ ] `submission_vanilla/prompts/system.md` says 50 calls / 6 minutes; config is 60 / 7.
- [ ] `submission_0.17_v2` carries a leftover `sub_agents/code_analyzer.yaml` (`{}`) and
      `prompts/analyzer.md` that `agent.yaml` does not use.
- [ ] Typos introduced in the `17_v2` prompt: "DISCOVERD", "yeilds".
- [ ] `max_output_tokens: 16384` in `17_v2` kills any task whose prompt passes 16,384 tokens
      (3 tasks: `rich_3942`, `rich_3105`, `rich_3064`, `ContextWindowExceededError`).

## P2 — research-quality structure

- [ ] One folder per experiment (`experiments/<date>-<slug>/`) with bundle, `manifest.yaml`
      (git SHA, bundle zip hash, task list, LB score, parent, hypothesis), results, traces,
      debrief. Stop encoding the LB score in folder names.
- [ ] Back up `traces/` and `experiment_logs/` (gitignored, single copy) as a versioned
      Kaggle dataset; store the checksum in the manifest.
- [ ] Hypothesis written before each run: single change, predicted effect, decision rule.
- [ ] Report paired flips against the parent run plus a noise floor from repeated runs.
- [ ] Fixed stratified tuning / validation split; log both next to each LB score.
- [ ] `tests/` with one trace fixture per experiment family; assert derived metrics
      reconcile with the harness columns.
- [ ] CLI entry point: `rethinking_deeply:main` is declared in `pyproject.toml` but missing.
- [ ] Generate debrief tables from code; hand-write only the interpretation.
- [ ] Failure taxonomy per task (no patch / wrong file / right file wrong fix / environment)
      using `gold_fix` from the parquet.
- [ ] `research/` log linking each README reference to a hypothesis and an experiment id.

## P3 — hygiene

- [ ] Strip notebook outputs before commit (`nbstripout` or jupytext).
- [ ] Move ruff `ignore` under `[tool.ruff.lint]`; add ruff and pytest as dev dependencies.
- [ ] README: add a "how to reproduce" section.
- [ ] `notebooks/experiment_manifold.ipynb` points at `submission_logs/vanilla` (renamed
      to `submission_vanilla`) and writes into `~/Downloads`.
- [ ] `config_notes/baseline_config.md` → `config_analysis/` move is uncommitted.
