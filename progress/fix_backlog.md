# Fix Backlog

Everything flagged in the repo review of 2026-11-15/16, in the order I would fix it.
Tick items off as they land. Numbers quoted were measured on the traces in `traces/`.

## P0 — blocks the next debriefs

- [x] **Pipeline crashes on sub-agent traces.** `Extra.from_dict` requires `author`
      (`src/rethinking_deeply/trace_structs.py:49`); 142 system steps in `traces_vanilla`
      and `traces_vanilla_v2` have only `elapsed_s` and `timestamp`. Make `author` optional.
      Must be fixed before the full `submission_vanilla` run can be analysed.
- [x] **Tool counts disagree with the harness.** `count_toolcalls`
      (`trace_analysis.py:207`) differs from the parquet's `tool_calls` column on 71/75
      vanilla tasks and 28/129 `17_v2` tasks. Use the harness column; drop
      `code_analyzer_agent` from `budget_tools`.
      *Done:* derived count now reproduces the harness on all 558 task runs (6 experiments): budgeted tools by any
      agent, excluding BudgetExceeded, ADK missing/malformed-argument rejections, and calls cut
      off with no observation. Enforced by `tests/test_trace_analysis.py`.
- [x] **Error metric counts empty searches.** `command_status == "error"`
      (`trace_analysis.py:128`, `:237`, `:266`) includes 215 `grep` exit-1 (no match) calls
      in `17_v2`. Read `exit_code` from `content["details"]` (a dict) and split errors into
      no-match search / failing python or pytest / edit failure / budget / timeout.
- [x] **Notebook holds mixed outputs.** `notebooks/experiment_analyzer.ipynb` is saved as
      `17_v2` but the error cells show `vanilla_v2` numbers; `error_exp_17_v2.parquet` was
      never written. Re-run top to bottom after the fixes above.
      *Done:* notebook rebuilt on the `Experiment` API and executed top to bottom on `0.17_run3`.

## P1 — wrong or misleading numbers

- [x] Only the first tool call of a step is parsed (`trace_structs.py:173`); 5 steps have 2–3.
- [x] `step_utilization` divides all steps (incl. system/user/nudge) by `max_turns`
      (`trace_analysis.py:175`); count agent steps instead.
- [x] `prompt_token_utilization` / `completion_token_utilization` are shares of total
      tokens, not use of a budget (`trace_analysis.py:176`). Replace with max prompt tokens
      per step against the 32,768 context limit.
- [x] `time_utilization` uses the last trace step's `elapsed_s`; the harness `solve_time`
      is 10–18 s higher on average (max +305 s). Decide which one is the metric.
      *Decision:* `time_util` = agent time (what the session limit is enforced on);
      `overhead_s` = `solve_time` - agent time, which counts toward the 12-hour cap.
- [x] `error_rate` denominator includes steps with no tool call (`trace_analysis.py:238`).
- [x] Budgets are typed by hand in the notebook (`MAX_TOOL_CALLS`, `MAX_TURNS`, `N_TASKS`);
      load them from `submission_logs/<exp>/eval_config.yaml`. `n_tasks` is unused.
      *Done:* limits come from the traces (`get_status`, budget/timeout messages) first, then
      the bundle; `Experiment.audit()` flags any disagreement.
- [x] Regex classifier: trailing `\b` makes `plan:` and `now passes!` unmatchable
      (`trace_utilities.py:14`, `:24`); 48% of messages are "undetected mode".
      *Done:* 27% undetected on `0.17_run3`. Call-level `phase` is the primary signal now.
- [x] `extract_model_name` assumes `.../<model>/<version>` (`trace_utilities.py:47`).
- [x] `generate_taskoutcome_report` crashes on a trace with no parquet row or zero total
      tokens (`trace_analysis.py:176`, `:183`).
- [x] `construct_expenditure_frame` is built twice per task (error report + all-error report).
- [x] `ExperimentReport.__init__` prints "Failed accessing…" and then crashes anyway; raise.

## P1 — submission records that do not match what ran

Archived bundles are records of what ran, so they stay as they are. `Experiment.audit()` now
flags every item below automatically (prompt vs config budgets, enforced vs archived limits,
`max_output_tokens` > 8192, unused files). Check `audit()` before zipping the next bundle.


- [x] `submission_0.17/eval_config.yaml` says `max_time_minutes: 7`, but the `17` traces
      report an 8.0-minute limit (`Agent exceeded session timeout (8.0 min)`, `get_status`
      shows 8.0). The archived config of the best LB run is not the one that ran locally.
      *Resolved 2026-11-22:* the uploaded zip (sha256 `a647907b…51bc0d7`) matches the archive
      exactly, so the LB ran 7 min. `eval_config.yaml` was edited (8 → 7) on 2026-11-07, after
      the local run. The 8-minute local traces are a different config from the LB 0.17 run.
- [ ] `submission_0.17_v2/prompts/system.md` tells the agent "50 tool calls" and "stops at
      8 minutes"; the config enforces 60 calls and 7 minutes.
- [ ] `submission_vanilla/prompts/system.md` says 50 calls / 6 minutes; config is 60 / 7.
- [ ] `submission_0.17_v2` carries a leftover `sub_agents/code_analyzer.yaml` (`{}`) and
      `prompts/analyzer.md` that `agent.yaml` does not use.
- [ ] Typos introduced in the `17_v2` prompt: "DISCOVERD", "yeilds".
- [ ] `max_output_tokens: 16384` in `17_v2` kills any task whose prompt passes 16,384 tokens
      (3 tasks: `rich_3942`, `rich_3105`, `rich_3064`, `ContextWindowExceededError`).

## P1 — found in the `0.17_run4` debrief (2026-11-22)

- [x] Run4's logs and traces are named `v1_run4` but its bundle is `submission_0.17_run4`, so
      `Experiment("v1_run4")` loads no bundle: `audit()` only says "no bundle" and
      `config_diff` returns an empty frame, which looks like "no config change". Rename one side
      or let the notebook pass `bundle_dir`; make `config_diff` raise when a bundle is missing.
- [ ] `Experiment.trace()` prints `nan` for every non-`run_command` call
      (`trace_analysis.py:607`): `r.command` is a float NaN, which is truthy, so
      `r.command or r.filepath` never reaches the path.
      *Logs and traces renamed to `0.17_run4`, so the bundle loads; `config_diff` still returns an
      empty frame silently when a bundle is missing.*

## P1 — found in the `vanilla_run3` debrief (2026-11-23)

- [ ] Derived tool count is one short of the harness on 3 tasks (`fastapi_14986`, `rich_4006`,
      `fastapi_11194`). All three ended on the clock, and `fastapi_11194` was cut off inside a
      verifier delegation. Likely cause: a call the harness counts that never got an observation
      (`no_observation` is excluded from `counted`). Confirm and make the rule match.
- [ ] Verifier verdicts are not a column: parse `<VERDICT>` and the `<CHECKS>` lines from the
      `code_verifier_agent` observation (`content["raw"]`) into `calls`, so the notebook's
      sub-agent section can show verdict × resolved without ad-hoc scripts.
- [ ] Runs that hit the 12 h cap: the notebook should report missing tasks (results vs the
      129-task list) in the integrity section, not only `n_tasks`.

## P2 — research-quality structure

- [ ] One folder per experiment (`experiments/<date>-<slug>/`) with bundle, `manifest.yaml`
      (git SHA, bundle zip hash, task list, LB score, parent, hypothesis), results, traces,
      debrief. Stop encoding the LB score in folder names.
- [ ] Back up `traces/` and `experiment_logs/` (gitignored, single copy) as a versioned
      Kaggle dataset; store the checksum in the manifest.
- [ ] Hypothesis written before each run: single change, predicted effect, decision rule.
- [ ] Report paired flips against the parent run plus a noise floor from repeated runs.
- [ ] Fixed stratified tuning / validation split; log both next to each LB score.
- [~] `tests/` with one trace fixture per experiment family; assert derived metrics
      reconcile with the harness columns.
- [x] CLI entry point: `uv run rethinking-deeply summary|report|compare|trace`.
- [ ] Generate debrief tables from code; hand-write only the interpretation.
- [x] Failure taxonomy per task (no patch / wrong file / right file wrong fix / environment)
      using `gold_fix` from the parquet.
- [ ] `research/` log linking each README reference to a hypothesis and an experiment id.

## P3 — hygiene

- [ ] Strip notebook outputs before commit (`nbstripout` or jupytext).
- [ ] README: add a "how to reproduce" section.
- [ ] `notebooks/experiment_manifold.ipynb` points at `submission_logs/vanilla` (renamed
      to `submission_vanilla`) and writes into `~/Downloads`.
- [ ] `config_notes/baseline_config.md` → `config_analysis/` move is uncommitted.
- [x] Move ruff `ignore` under `[tool.ruff.lint]`; add ruff and pytest as dev dependencies.

## New, found while rebuilding the analyzer (2026-11-18)

- [ ] **42 of 129 dev tasks cannot pass locally.** 34 fastapi tasks, never resolved in any run, fail collection with `No module named 'inline_snapshot'` / `'dirty_equals'`; plus the
      8 `requests` tasks. Local numbers should use `rate_solvable` (87 tasks). Check whether the
      Kaggle evaluator has these packages before treating the LB and local rates as comparable.
- [ ] **No replicate run exists.** Every archived pair of bundles differs. Only 16 solvable tasks
      ever flip between runs; run one bundle twice to measure the noise floor.
- [ ] **edit_file argument corruption.** In `0.17_run3`, 108/404 `edit_file` calls (27%) are
      rejected by ADK before running: the model's arguments split at `: ` inside
      `old_string`/`new_string` into stray keys, so a mandatory argument goes missing.
- [ ] **write_file cannot write to /tmp** (`Path traversal detected ... escapes workspace root`).
      Prompts that say "write temporary files to /tmp" must mean via `run_command`.
- [ ] **Sub-agent context overflow.** 11/66 `code_analyzer_agent` calls in `vanilla_run2` died
      with ContextWindowExceededError (sub-agent prompts reach ~21k with `max_output_tokens` 12288).
