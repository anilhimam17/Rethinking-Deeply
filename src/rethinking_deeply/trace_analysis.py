"""Turns one experiment (traces + harness results + bundle) into three tidy frames.

- `Experiment.steps`: one row per trace step (LLM calls, harness events, late observations).
- `Experiment.calls`: one row per tool call, paired with its observation, classified.
- `Experiment.tasks`: one row per task, harness results joined with trace-derived metrics,
  termination reason, localization against the gold patch, and a failure mode.

Conventions (measured on the traces, see `progress/fix_backlog.md`):
- Tool budget: a call costs budget when its tool is run_command/read_file/edit_file/write_file
  (whoever called it, sub-agents included), it got an observation, and the harness did not
  reject it (BudgetExceeded, or an ADK missing-argument error before the tool ran). This
  reproduces the harness `tool_calls` column exactly; `tool_count_match` checks it per task.
- Time: `agent_time_s` (last trace step) is what the session limit is enforced against, so
  `time_util` uses it. `solve_time` (harness) adds sandbox setup/teardown; use it to plan the
  12-hour evaluation cap.
- Turns: `llm_calls_main` counts LLM calls of the root agent (steps with token metrics).
- Context: `max_prompt_tokens` + `max_output_tokens` must stay under 32,768 per call.
"""

import re

from collections import deque
from functools import cached_property, lru_cache
from pathlib import Path

import pandas as pd

from .submission import CONTEXT_LIMIT, Bundle, audit_bundle, load_bundle
from .trace_structs import TaskStruct
from .trace_utilities import (
    BUDGETED_TOOLS,
    FREE_TOOLS,
    HARNESS_STOP,
    TOOL_MISUSE,
    call_phase,
    classify_agent_confidence,
    classify_call,
    command_kind,
    edit_target,
    exit_code_of,
    is_source_path,
    is_test_path,
    normalize_path,
    patch_files,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
COMPACTION_DROP = 0.8          # prompt tokens falling below 80% of the previous call
ENV_BROKEN_ERRORS = 100        # test-collection errors that mean the sandbox env is broken

TEST_RESULT = {0: "passed", 1: "tests_failed", 2: "collection_error", 4: "usage_error",
               5: "no_tests", 124: "test_timeout", -1: "not_run"}


def list_experiments(root: Path = REPO_ROOT) -> list[str]:
    """Names of all experiments that have a results parquet."""
    return sorted(p.stem.removeprefix("experiment_")
                  for p in (root / "experiment_logs").glob("experiment_*.parquet"))


_MISSING_MODULE = re.compile(r"No module named '([\w.]+)'")
# Top-level packages that belong to the task repos: a missing one is the agent's job to create.
_REPO_PACKAGES = {"fastapi", "rich", "requests", "httpx", "scripts", "docs_src", "tests", "src"}


def env_signature(test_output_tail: str | None) -> str | None:
    """Why the local test environment cannot pass this task, if it cannot.

    - `missing_module:<pkg>`: the hidden tests import a third-party package that is not
      installed in the sandbox (e.g. inline_snapshot, dirty_equals);
    - `mass_errors`: the test run ends with >= ENV_BROKEN_ERRORS errors (the requests suite).
    """
    if not test_output_tail:
        return None
    third_party = sorted({m.split(".")[0] for m in _MISSING_MODULE.findall(test_output_tail)}
                         - _REPO_PACKAGES)
    if third_party:
        return "missing_module:" + ",".join(third_party)
    if _count(test_output_tail, "error") >= ENV_BROKEN_ERRORS:
        return "mass_errors"
    return None


@lru_cache(maxsize=4)
def env_broken_tasks(root: Path = REPO_ROOT) -> dict[str, str]:
    """Tasks the local environment cannot resolve, pooled over every run in `experiment_logs/`.

    A task is env-broken when some run shows an environment signature and no run ever resolved
    it. Pooling matters: a run that produced no patch never ran the tests, so it alone cannot
    tell whether the task is solvable.
    """
    signature: dict[str, str] = {}
    resolved_any: set[str] = set()
    for path in sorted((Path(root) / "experiment_logs").glob("experiment_*.parquet")):
        frame = pd.read_parquet(path, columns=["id", "resolved", "test_output_tail"])
        for r in frame.itertuples():
            if r.resolved:
                resolved_any.add(r.id)
            sig = env_signature(r.test_output_tail)
            if sig and r.id not in signature:
                signature[r.id] = sig
    return {t: s for t, s in signature.items() if t not in resolved_any}


def _short(text: object, n: int = 160) -> str | None:
    if text is None:
        return None
    text = str(text).replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


class Experiment:
    """One experiment run: `Experiment("0.17_run3")`."""

    def __init__(
            self,
            name: str,
            root: Path = REPO_ROOT,
            *,
            traces_dir: Path | None = None,
            results_path: Path | None = None,
            bundle_dir: Path | None = None,
        ) -> None:
        self.name = name
        self.root = Path(root)
        self.traces_dir = traces_dir or self.root / "traces" / f"traces_{name}"
        self.results_path = results_path or self.root / "experiment_logs" / f"experiment_{name}.parquet"
        self.bundle_dir = bundle_dir or self.root / "submission_logs" / f"submission_{name}"

        if not self.results_path.is_file():
            raise FileNotFoundError(f"Results parquet not found: {self.results_path}")
        if not self.traces_dir.is_dir():
            raise FileNotFoundError(f"Trace directory not found: {self.traces_dir}")

        self.results = pd.read_parquet(self.results_path, engine="pyarrow")
        self.bundle: Bundle | None = load_bundle(self.bundle_dir) if self.bundle_dir.is_dir() else None

    def __repr__(self) -> str:
        return f"Experiment({self.name!r}, tasks={len(self.results)})"

    # ==================== Budgets ====================

    @property
    def max_tool_calls(self) -> int | None:
        return self.observed_limits.get("max_tool_calls") or (self.bundle and self.bundle.max_tool_calls)

    @property
    def max_turns(self) -> int | None:
        return self.observed_limits.get("max_turns") or (self.bundle and self.bundle.max_turns)

    @property
    def max_time_minutes(self) -> float | None:
        return self.observed_limits.get("max_time_minutes") or (self.bundle and self.bundle.max_time_minutes)

    @property
    def max_output_tokens(self) -> int | None:
        return self.bundle.root.max_output_tokens if self.bundle else None

    @cached_property
    def observed_limits(self) -> dict:
        """Limits the harness actually enforced, recovered from `get_status` results, budget
        errors and session-timeout messages. These win over the archived config."""
        limits: dict = {}
        for task in self.taskstructs.values():
            for step in task.task_steps:
                obs = step.observation
                if obs is None:
                    continue
                content = obs.content
                if "max_tool_calls" in content and "max_time_minutes" in content:
                    for key in ("max_tool_calls", "max_time_minutes", "max_turns"):
                        limits.setdefault(key, content.get(key))
                    limits.setdefault("timeout_seconds", content.get("command_timeout_seconds"))
                match = re.search(r"budget exhausted \((\d+) calls\)", str(content.get("error_message", "")))
                if match:
                    limits.setdefault("max_tool_calls", int(match.group(1)))
        for error in self.results["error"].fillna(""):
            match = re.search(r"session timeout \(([\d.]+) min\)", error)
            if match:
                limits.setdefault("max_time_minutes", float(match.group(1)))
        return {k: v for k, v in limits.items() if v is not None}

    def audit(self) -> list[str]:
        """Bundle problems, plus mismatches between the archived config and the traces."""
        issues = audit_bundle(self.bundle, self.observed_limits) if self.bundle else [
            f"no bundle at {self.bundle_dir}"]
        missing = set(self.results["id"]) - set(self.taskstructs)
        if missing:
            issues.append(f"{len(missing)} tasks in results have no trace: {sorted(missing)[:5]}")
        extra = set(self.taskstructs) - set(self.results["id"])
        if extra:
            issues.append(f"{len(extra)} traces have no results row: {sorted(extra)[:5]}")
        tasks = self.tasks
        bad = tasks[tasks["has_trace"] & ~tasks["tool_count_match"]]
        if len(bad):
            issues.append(f"derived tool count differs from harness on {len(bad)} tasks: "
                          f"{bad['task_id'].tolist()[:5]}")
        return issues

    # ==================== Parsing ====================

    @cached_property
    def taskstructs(self) -> dict[str, TaskStruct]:
        """Parsed traces by task id."""
        structs = {}
        for path in sorted(self.traces_dir.glob("*.json")):
            task = TaskStruct.from_file(path)
            structs[task.task_id] = task
        return structs

    @cached_property
    def main_agent(self) -> str:
        """Name of the root agent."""
        if self.bundle is not None:
            return self.bundle.root.name
        for task in self.taskstructs.values():
            for step in task.task_steps:
                if step.source == "agent" and step.author:
                    return step.author
        return "unknown"

    @cached_property
    def agent_tool_names(self) -> set[str]:
        """Function names that invoke a sub-agent."""
        if self.bundle is not None:
            return {n for a in self.bundle.agents.values() for n in a.agent_tools}
        names = set()
        for task in self.taskstructs.values():
            for step in task.task_steps:
                if step.source == "agent" and step.author and step.author != self.main_agent:
                    names.add(step.author)
        return names

    # ==================== Frames ====================

    @cached_property
    def steps(self) -> pd.DataFrame:
        """One row per trace step."""
        rows = []
        for task_id, task in self.taskstructs.items():
            last_prompt: dict[str, int] = {}
            prev_author = None
            for step in task.task_steps:
                author = step.author
                metrics = step.metrics
                is_llm = step.source == "agent" and metrics is not None
                compaction = False
                if is_llm:
                    # A sub-agent invocation starts a fresh context: reset its series when it
                    # takes over from another author.
                    if author != self.main_agent and author != prev_author:
                        last_prompt.pop(author, None)
                    prev = last_prompt.get(author)
                    compaction = prev is not None and metrics.prompt_tokens < COMPACTION_DROP * prev
                    last_prompt[author] = metrics.prompt_tokens
                    prev_author = author
                message = step.message if step.source == "agent" else None
                rows.append({
                    "task_id": task_id,
                    "step_id": step.step_id,
                    "source": step.source,
                    "author": author,
                    "event_type": step.extra.event_type,
                    "is_main": author == self.main_agent,
                    "is_llm_call": is_llm,
                    "elapsed_s": step.extra.elapsed_s,
                    "prompt_tokens": metrics.prompt_tokens if metrics else 0,
                    "completion_tokens": metrics.completion_tokens if metrics else 0,
                    "cached_tokens": metrics.cached_tokens if metrics else 0,
                    "n_toolcalls": len(step.toolcalls),
                    "is_nudge": step.extra.event_type == "continuation_nudge",
                    "is_compaction": compaction,
                    "message": message,
                    "mode": classify_agent_confidence(message) if message else None,
                })
        return pd.DataFrame(rows)

    @cached_property
    def calls(self) -> pd.DataFrame:
        """One row per tool call, paired with its observation (which may arrive on a later
        step: agent-tool results and the 2nd+ results of a multi-call step)."""
        gold = self._gold_files
        rows = []
        for task_id, task in self.taskstructs.items():
            task_gold = gold.get(task_id, set())
            pending: deque[dict] = deque()
            task_rows = []
            for step in task.task_steps:
                for tc in step.toolcalls:
                    row = {
                        "task_id": task_id,
                        "call_idx": len(task_rows),
                        "step_id": step.step_id,
                        "author": tc.extra.author or step.author,
                        "function": tc.function_name,
                        "arguments": tc.arguments,
                        "t_call_s": tc.extra.elapsed_s,
                        "prompt_tokens": step.metrics.prompt_tokens if step.metrics else None,
                        "_content": None,
                        "obs_step_id": None,
                        "t_obs_s": None,
                    }
                    task_rows.append(row)
                    pending.append(row)
                obs = step.observation
                if obs is not None:
                    match = self._pop_pending(pending, obs.extra.tool_name, obs.extra.author)
                    if match is not None:
                        match["_content"] = obs.content
                        match["obs_step_id"] = step.step_id
                        match["t_obs_s"] = obs.extra.elapsed_s

            counted = 0
            for row in task_rows:
                rows.append(self._finish_call(row, task_gold))
                if rows[-1]["counted"]:
                    counted += 1
                rows[-1]["budget_index"] = counted

        frame = pd.DataFrame(rows)
        return frame

    @staticmethod
    def _pop_pending(pending: deque, tool_name: str | None, author: str | None) -> dict | None:
        """Earliest unanswered call with this tool name (and author, when it matches)."""
        fallback = None
        for i, row in enumerate(pending):
            if row["function"] != tool_name:
                continue
            if author is None or row["author"] == author:
                del pending[i]
                return row
            if fallback is None:
                fallback = i
        if fallback is not None:
            row = pending[fallback]
            del pending[fallback]
            return row
        return None

    def _finish_call(self, row: dict, task_gold: set[str]) -> dict:
        content = row.pop("_content")
        args = row.pop("arguments") or {}
        fn = row["function"]
        is_agent_tool = fn in self.agent_tool_names
        outcome = classify_call(fn, args, content)
        command = args.get("command") if fn == "run_command" else None
        kind = command_kind(command) if command is not None else None
        filepath = normalize_path(str(args["filepath"])) if args.get("filepath") else None
        is_edit = fn in {"edit_file", "write_file"}
        if kind in ("python_edit", "shell_write"):
            # Shell/python fallback edits: the file they rewrite is the call's target.
            filepath = edit_target(command)
            is_edit = filepath is not None
        is_edit = is_edit and outcome == "ok" and filepath is not None

        # Did a gold file surface in this call (read, edited, named in a command, in search
        # output, or in a sub-agent's report)?
        text = " ".join(str(x) for x in (filepath, command) if x)
        if content and kind in ("search", "view"):
            text += " " + str(content.get("stdout", ""))[:5000]
        if content and is_agent_tool:
            text += " " + str(content.get("raw", ""))
        surfaced = sorted(g for g in task_gold if g in text)

        row.update({
            "main": row["author"] == self.main_agent,
            "is_agent_tool": is_agent_tool,
            "command": command,
            "command_kind": kind,
            "filepath": filepath,
            "outcome": outcome,
            "is_error": outcome != "ok",
            "is_misuse": outcome in TOOL_MISUSE,
            "is_harness_stop": outcome in HARNESS_STOP,
            "counted": (fn in BUDGETED_TOOLS and outcome not in
                        {"no_observation", "budget_exhausted", "missing_args", "malformed_args"}),
            "phase": call_phase(fn, args, is_agent_tool),
            "exit_code": exit_code_of(content) if content else None,
            "duration_s": (row["t_obs_s"] - row["t_call_s"]) if row["t_obs_s"] is not None else None,
            "error_message": _short(content.get("error_message") or content.get("error"))
                             if content and outcome != "ok" else None,
            "edits_source": is_edit and is_source_path(filepath),
            "edits_test": is_edit and is_test_path(filepath),
            "gold_surfaced": bool(surfaced),
            "touches_gold": filepath in task_gold if filepath else False,
            "submitted": fn == "submit_patch" and outcome == "ok",
            "delegate_report": _short(content.get("raw"), 400) if is_agent_tool and content else None,
        })
        return row

    @cached_property
    def _gold_files(self) -> dict[str, set[str]]:
        return {r.id: {f for f in patch_files(r.gold_fix) if not is_test_path(f)}
                for r in self.results.itertuples()}

    @cached_property
    def tasks(self) -> pd.DataFrame:
        """One row per task in the results parquet."""
        calls, steps = self.calls, self.steps
        call_groups = dict(tuple(calls.groupby("task_id"))) if len(calls) else {}
        step_groups = dict(tuple(steps.groupby("task_id"))) if len(steps) else {}
        max_time_s = (self.max_time_minutes or 0) * 60
        max_out = self.max_output_tokens or 0
        env_broken = env_broken_tasks(self.root)

        rows = []
        for r in self.results.itertuples():
            gold = self._gold_files.get(r.id, set())
            patch = patch_files(r.prediction)
            patch_src = [f for f in patch if is_source_path(f)]
            hit = gold & set(patch_src)
            row = {
                "task_id": r.id,
                "repo": r.id.rsplit("_", 1)[0],
                "resolved": bool(r.resolved),
                "exit_code": r.exit_code,
                "test_result": TEST_RESULT.get(r.exit_code, f"exit_{r.exit_code}"),
                "n_test_errors": _count(r.test_output_tail, "error"),
                "env_broken": env_broken.get(r.id),
                "solve_time": r.solve_time,
                "tool_calls": r.tool_calls,
                "tool_util": r.tool_calls / self.max_tool_calls if self.max_tool_calls else None,
                "harness_error": r.error or None,
                "patch_len": r.agent_patch_len,
                "gold_files": sorted(gold),
                "patch_files": patch,
                "n_gold_files": len(gold),
                "patch_has_source": bool(patch_src),
                "patch_tests_only": bool(patch) and all(is_test_path(f) for f in patch),
                "gold_hit": ("all" if gold and hit == gold else "partial" if hit else "none"),
                "has_trace": r.id in self.taskstructs,
            }
            c = call_groups.get(r.id)
            s = step_groups.get(r.id)
            if c is not None and s is not None:
                row.update(self._trace_metrics(c, s, max_time_s, max_out))
                row["overhead_s"] = row["solve_time"] - row["agent_time_s"]
            row["termination"] = self._termination(row)
            row["failure_mode"] = self._failure_mode(row)
            rows.append(row)
        frame = pd.DataFrame(rows)
        if "tool_calls_derived" in frame:
            frame["tool_count_match"] = frame["tool_calls_derived"] == frame["tool_calls"]
        else:
            frame["tool_count_match"] = False
        return frame

    def _trace_metrics(self, c: pd.DataFrame, s: pd.DataFrame, max_time_s: float,
                       max_out: int) -> dict:
        counted = c[c["counted"]]
        work = c[~c["function"].isin(FREE_TOOLS)]           # calls that do something
        llm_main = s[s["is_llm_call"] & s["is_main"]]
        agent_time = float(s["elapsed_s"].max())
        max_prompt = int(s["prompt_tokens"].max())
        src_edits = c[c["edits_source"]]
        first_edit = src_edits.iloc[0] if len(src_edits) else None
        gold_seen = c[c["gold_surfaced"]]
        gold_read = c[(c["function"] == "read_file") & c["touches_gold"] & (c["outcome"] == "ok")]
        verify_after = (first_edit is not None and
                        bool((c[(c["phase"] == "verify") & (c["call_idx"] > src_edits.iloc[-1]["call_idx"])]).shape[0]))
        delegates = c[c["is_agent_tool"]]
        outcome_counts = work["outcome"].value_counts()
        phase_counts = counted["phase"].value_counts()
        msgs = s["mode"].dropna()

        def oc(name: str) -> int:
            return int(outcome_counts.get(name, 0))

        return {
            "tool_calls_derived": len(counted),
            "calls_main": int(counted["main"].sum()),
            "calls_subagents": int((~counted["main"]).sum()),
            "n_delegations": len(delegates),
            "delegation_time_s": float(delegates["duration_s"].fillna(0).sum()),
            "llm_calls_main": len(llm_main),
            "llm_calls_total": int(s["is_llm_call"].sum()),
            "turn_util": len(llm_main) / self.max_turns if self.max_turns else None,
            "agent_time_s": agent_time,
            "time_util": agent_time / max_time_s if max_time_s else None,
            "max_prompt_tokens": max_prompt,
            "context_util": (max_prompt + max_out) / CONTEXT_LIMIT if max_out else max_prompt / CONTEXT_LIMIT,
            "completion_tokens": int(s["completion_tokens"].sum()),
            "prompt_tokens": int(s["prompt_tokens"].sum()),
            "n_compactions": int(s["is_compaction"].sum()),
            "n_nudges": int(s["is_nudge"].sum()),
            "n_errors": int(work["is_error"].sum()),
            "n_misuse": int(work["is_misuse"].sum()),
            "error_rate": float(work["is_error"].mean()) if len(work) else 0.0,
            "misuse_rate": float(work["is_misuse"].mean()) if len(work) else 0.0,
            "n_search_no_match": oc("search_no_match"),
            "n_timeouts": oc("timeout"),
            "n_edit_no_match": oc("edit_no_match"),
            "n_bad_args": oc("missing_args") + oc("malformed_args"),
            "n_subagent_overflow": oc("context_overflow"),
            "n_write_blocked": oc("write_blocked"),
            "n_explore": int(phase_counts.get("explore", 0)),
            "n_edit": int(phase_counts.get("edit", 0)),
            "n_verify": int(phase_counts.get("verify", 0)),
            "n_review": int(phase_counts.get("review", 0)),
            "n_source_edits": len(src_edits),
            "edited_tests": bool(c["edits_test"].any()),
            "first_edit_call": int(first_edit["budget_index"]) if first_edit is not None else None,
            "first_edit_time_s": float(first_edit["t_call_s"]) if first_edit is not None else None,
            "verified_after_edit": verify_after,
            "submitted": bool(c["submitted"].any()),
            "gold_surfaced": len(gold_seen) > 0,
            "first_gold_call": int(gold_seen.iloc[0]["budget_index"]) if len(gold_seen) else None,
            "read_gold": len(gold_read) > 0,
            "edited_gold": bool((src_edits["touches_gold"]).any()),
            "budget_exhausted": oc("budget_exhausted") > 0,
            "share_exploring": float((msgs == "exploring").mean()) if len(msgs) else None,
            "share_confident": float((msgs == "confident").mean()) if len(msgs) else None,
            "share_stalling": float((msgs == "stalling").mean()) if len(msgs) else None,
            "share_undetected": float((msgs == "undetected mode").mean()) if len(msgs) else None,
        }

    @staticmethod
    def _termination(row: dict) -> str:
        """How the session ended."""
        error = row.get("harness_error") or ""
        if "ContextWindowExceeded" in error:
            return "context_window"
        if "session timeout" in error:
            return "session_timeout"
        if error:
            return "sandbox_error"
        if row.get("submitted"):
            return "submitted"
        if row.get("budget_exhausted"):
            return "tool_budget"
        if not row.get("has_trace"):
            return "unknown"
        return "ended_no_submit"

    @staticmethod
    def _failure_mode(row: dict) -> str:
        """Where the task was lost, from the patch against the gold fix and the test run."""
        if row["resolved"]:
            return "resolved"
        if row["env_broken"]:
            return "env_broken"
        if not row["patch_has_source"]:
            return "no_patch"
        if row["gold_hit"] == "none":
            return "wrong_file"
        if row["gold_hit"] == "partial":
            return "partial_files"
        if row["test_result"] == "collection_error":
            # Hidden tests failed to import: usually a name/module the fix should have added.
            return "right_file_import_error"
        return "right_file_wrong_fix"

    # ==================== Views ====================

    def headline(self) -> dict:
        """Headline numbers for this run."""
        t = self.tasks
        solvable = t[t["failure_mode"] != "env_broken"]
        return {
            "experiment": self.name,
            "n_tasks": len(t),
            "resolved": int(t["resolved"].sum()),
            "resolve_rate": round(t["resolved"].mean(), 3),
            "resolve_rate_solvable": round(solvable["resolved"].mean(), 3),
            "n_env_broken": int((t["failure_mode"] == "env_broken").sum()),
            "patch_rate": round(t["patch_has_source"].mean(), 3),
            "gold_hit_rate": round((t["gold_hit"] != "none").mean(), 3),
            "submitted_rate": round(t.get("submitted", pd.Series(dtype=bool)).mean(), 3),
            "session_timeouts": int((t["termination"] == "session_timeout").sum()),
            "context_errors": int((t["termination"] == "context_window").sum()),
            "median_tool_calls": float(t["tool_calls"].median()),
            "median_agent_time_s": float(t["agent_time_s"].median()) if "agent_time_s" in t else None,
            "total_solve_time_h": round(t["solve_time"].sum() / 3600, 2),
            "tool_count_match": f"{int(t['tool_count_match'].sum())}/{int(t['has_trace'].sum())}",
        }

    def funnel(self) -> pd.DataFrame:
        """Tasks surviving each stage: gold file seen, read, edited, patch hits gold, resolved."""
        t = self.tasks[self.tasks["failure_mode"] != "env_broken"]
        stages = [
            ("tasks (env-broken excluded)", pd.Series(True, index=t.index)),
            ("gold file surfaced", t["gold_surfaced"].fillna(False).astype(bool)),
            ("gold file read", t["read_gold"].fillna(False).astype(bool)),
            ("source edit made", t["n_source_edits"].fillna(0) > 0),
            ("patch has source change", t["patch_has_source"]),
            ("patch touches a gold file", t["gold_hit"] != "none"),
            ("resolved", t["resolved"]),
        ]
        n = len(t)
        return pd.DataFrame([{"stage": name, "n": int(mask.sum()), "share": round(mask.sum() / n, 3)}
                             for name, mask in stages])

    def error_table(self) -> pd.DataFrame:
        """Tool call outcomes by function: counts and share of calls."""
        work = self.calls[~self.calls["function"].isin(FREE_TOOLS)]
        table = pd.crosstab(work["outcome"], work["function"], margins=True, margins_name="total")
        return table.sort_values("total", ascending=False)

    def trace(self, task_id: str, width: int = 110) -> str:
        """Compact, readable timeline of one task: one line per tool call."""
        c = self.calls[self.calls["task_id"] == task_id]
        lines = []
        for r in c.itertuples():
            what = r.command or r.filepath or ""
            who = "" if r.main else f"[{r.author}] "
            flag = "" if r.outcome == "ok" else f"  <{r.outcome}>"
            lines.append(f"{r.budget_index:>3} {r.t_call_s:6.0f}s {r.phase:<8} {who}{r.function}: "
                         f"{_short(what, width)}{flag}")
        return "\n".join(lines)


def _count(text: str | None, word: str) -> int:
    """Number from the pytest summary line, e.g. `197 errors` -> 197."""
    if not text:
        return 0
    match = re.findall(rf"(\d+) {word}s?\b", text)
    return int(match[-1]) if match else 0
