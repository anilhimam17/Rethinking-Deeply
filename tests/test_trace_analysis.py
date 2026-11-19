"""Tests for the trace analyzer.

The synthetic trace covers every shape that broke the old parser: a sub-agent whose result
arrives on a later author-less system step, a step with two tool calls, a malformed-argument
rejection, a BudgetExceeded rejection, and a call cut off by the session timeout.
The reconciliation test runs on the real traces when they are present (they are gitignored).
"""

import json

from pathlib import Path

import pandas as pd
import pytest

from rethinking_deeply import Experiment, list_experiments, mcnemar_exact
from rethinking_deeply.trace_analysis import REPO_ROOT, env_signature
from rethinking_deeply.trace_utilities import (
    classify_agent_confidence,
    classify_call,
    command_kind,
    edit_target,
    extract_model_name,
    is_test_path,
    patch_files,
)


# ==================== Classifiers ====================

@pytest.mark.parametrize("command, kind", [
    ('timeout 15 git grep -n -F "Form" | head -20', "search"),
    ("timeout 15 grep -rn foo src/", "search"),
    ("timeout 15 env PYTHONPATH=/workspace:. python3 - <<'EOF'\nimport x\nEOF", "python"),
    ("cat > /tmp/r.py <<'EOF'\nprint(1)\nEOF\ntimeout 15 python3 /tmp/r.py", "python"),
    ("timeout 60 python -m pytest tests/test_x.py -q", "test"),
    ("git diff", "git_review"),
    ("timeout 15 sed -n '10,20p' fastapi/routing.py", "view"),
    ("sed -i 's/a/b/' fastapi/routing.py", "shell_write"),
    ("timeout 15 bash -c 'cat <<EOF > /tmp/r.py\nx\nEOF\npython3 /tmp/r.py'", "python"),
    ("cd /workspace && git status", "git_review"),
    ("timeout 15 pip show rich", "other"),
    ("python3 - <<'EOF'\np = 'rich/logging.py'\ns = open(p).read()\nopen(p, 'w').write(s)\nEOF",
     "python_edit"),
    ("python3 - <<'EOF'\nopen('/tmp/out.py', 'w').write('x')\nEOF", "python"),
])
def test_command_kind(command, kind):
    assert command_kind(command) == kind


def test_edit_target():
    assert edit_target("sed -i 's/a/b/' fastapi/routing.py") == "fastapi/routing.py"
    assert edit_target("python3 - <<'EOF'\nopen('tests/test_x.py','w').write('')\nEOF") is None
    assert edit_target("timeout 15 git grep -n foo") is None


def test_classify_call_outcomes():
    grep = {"command": "timeout 15 git grep -n foo"}
    no_match = {"status": "error", "error_type": "CommandError", "details": {"exit_code": 1}}
    assert classify_call("run_command", grep, no_match) == "search_no_match"
    py = {"command": "timeout 15 python3 - <<'EOF'\nraise SystemExit(1)\nEOF"}
    assert classify_call("run_command", py, no_match) == "python_error"
    assert classify_call("run_command", grep, {"status": "error", "details": {"exit_code": 124}}) == "timeout"
    assert classify_call("run_command", grep, None) == "no_observation"
    missing = {"error": "Invoking `edit_file()` failed as the following mandatory input parameters are not present:\nold_string"}
    assert classify_call("edit_file", {"filepath": "a.py", "new_string": "x"}, missing) == "missing_args"
    assert classify_call("edit_file", {"filepath": "a.py", "new_string": "x", "if prefix": "y"},
                         missing) == "malformed_args"
    assert classify_call("edit_file", {}, {"status": "error", "error_type": "FileEditError",
                                           "error_message": "old_string not found"}) == "edit_no_match"
    assert classify_call("write_file", {}, {"status": "error", "error_type": "FileWriteError",
                                            "error_message": "Path traversal detected"}) == "write_blocked"
    assert classify_call("read_file", {}, {"status": "error", "error_type": "BudgetExceeded"}) == "budget_exhausted"
    assert classify_call("code_analyzer_agent", {}, {"raw": "<ANALYSIS_REPORT/>"}) == "ok"


def test_message_modes_reach_punctuated_phrases():
    # The old patterns ended in `\b`, which can never follow ":" or "!".
    assert classify_agent_confidence("Plan: read routing.py") == "exploring"
    assert classify_agent_confidence("The repro now passes!") == "confident"
    assert classify_agent_confidence("Output was truncated, re-reading") == "stalling"


def test_paths_and_patches():
    diff = ("diff --git a/fastapi/sse.py b/fastapi/sse.py\n--- a/fastapi/sse.py\n+++ b/fastapi/sse.py\n"
            "--- /dev/null\n+++ b/scripts/new.py\n")
    assert patch_files(diff) == ["fastapi/sse.py", "scripts/new.py"]
    assert patch_files("NO_PATCH") == []
    assert is_test_path("tests/test_x.py") and is_test_path("pyproject.toml")
    assert not is_test_path("fastapi/routing.py")
    raw = "/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2"
    assert extract_model_name(raw) == "gemma-4-31b-it-qat-w4a16-ct"
    assert extract_model_name("gemma-4-31b-it-qat-w4a16-ct") == "gemma-4-31b-it-qat-w4a16-ct"


def test_env_signature():
    assert env_signature("E   ModuleNotFoundError: No module named 'inline_snapshot'") \
        == "missing_module:inline_snapshot"
    assert env_signature("E   ModuleNotFoundError: No module named 'rich._unicode_data'") is None
    assert env_signature("190 errors in 3.1s") == "mass_errors"
    assert env_signature("3 failed, 10 passed") is None


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(5, 3) == pytest.approx(0.7265625)
    assert mcnemar_exact(10, 0) == pytest.approx(2 / 1024)


# ==================== Synthetic experiment ====================

MAIN, SUB = "swe_baseline_agent", "code_analyzer_agent"


def _call(cid, fn, args, t, author):
    return {"tool_call_id": cid, "function_name": fn, "arguments": args,
            "extra": {"elapsed_s": t, "author": author}}


def _obs(content, t, author, tool):
    return {"content": json.dumps(content), "extra": {"elapsed_s": t, "author": author, "tool_name": tool}}


def _agent(step_id, t, author, calls=(), obs=None, prompt=1000, msg="Let me check"):
    step = {"step_id": step_id, "source": "agent", "message": msg, "model_name": "/m/gemma/2",
            "llm_call_count": 1, "tool_calls": list(calls),
            "metrics": {"prompt_tokens": prompt, "completion_tokens": 50, "cached_tokens": 0,
                        "total_tokens": prompt + 50},
            "extra": {"event_type": "thinking", "elapsed_s": t, "author": author}}
    if obs is not None:
        step["observation"] = obs
    return step


OK_RUN = {"status": "ok", "stdout": "pkg/mod.py:1:def f", "stderr": "", "exit_code": 0}


def _synthetic_trace() -> dict:
    steps = [
        {"step_id": 1, "source": "system", "message": "sys",
         "extra": {"event_type": "system_instruction", "elapsed_s": 0.0, "author": "harness"}},
        {"step_id": 2, "source": "user", "message": "task",
         "extra": {"event_type": "task_prompt", "elapsed_s": 0.0, "author": "harness"}},
        # Main agent delegates; the result comes back on step 6.
        _agent(3, 1.0, MAIN, [_call("c1", SUB, {"request": "find bug"}, 1.0, MAIN)]),
        # Sub-agent issues two calls in one step; the 2nd observation arrives on step 5.
        _agent(4, 2.0, SUB, [_call("c2", "run_command", {"command": "git grep -n f"}, 2.0, SUB),
                             _call("c3", "read_file", {"filepath": "pkg/mod.py"}, 2.0, SUB)],
               obs=_obs(OK_RUN, 2.1, SUB, "run_command")),
        {"step_id": 5, "source": "system", "extra": {"elapsed_s": 2.2},
         "observation": _obs({"status": "ok", "filepath": "pkg/mod.py", "content": "x"}, 2.2, SUB, "read_file")},
        {"step_id": 6, "source": "system", "extra": {"elapsed_s": 3.0},
         "observation": _obs({"raw": "<ANALYSIS_REPORT>pkg/mod.py</ANALYSIS_REPORT>"}, 3.0, MAIN, SUB)},
        # Malformed edit: rejected by ADK, not counted.
        _agent(7, 4.0, MAIN, [_call("c4", "edit_file", {"filepath": "pkg/mod.py", "new_string": "y",
                                                         "if x": "z"}, 4.0, MAIN)],
               obs=_obs({"error": "Invoking `edit_file()` failed as the following mandatory input "
                                  "parameters are not present:\nold_string"}, 4.0, MAIN, "edit_file")),
        # Good edit, counted. Prompt drops by >20%: a compaction.
        _agent(8, 5.0, MAIN, [_call("c5", "edit_file", {"filepath": "pkg/mod.py", "old_string": "x",
                                                         "new_string": "y"}, 5.0, MAIN)],
               obs=_obs({"status": "ok", "filepath": "pkg/mod.py"}, 5.1, MAIN, "edit_file"), prompt=500),
        # Budget exhausted: rejected, not counted.
        _agent(9, 6.0, MAIN, [_call("c6", "run_command", {"command": "python3 x.py"}, 6.0, MAIN)],
               obs=_obs({"status": "error", "error_type": "BudgetExceeded",
                         "error_message": "Tool call budget exhausted (3 calls)"}, 6.0, MAIN, "run_command")),
        # Cut off by the session timeout: no observation, not counted.
        _agent(10, 7.0, MAIN, [_call("c7", "read_file", {"filepath": "pkg/mod.py"}, 7.0, MAIN)]),
    ]
    return {"schema_version": "ATIF-v1.7", "agent": {}, "steps": steps,
            "final_metrics": {"total_steps": len(steps)}}


@pytest.fixture
def synthetic(tmp_path: Path) -> Experiment:
    (tmp_path / "traces" / "traces_syn").mkdir(parents=True)
    (tmp_path / "experiment_logs").mkdir()
    (tmp_path / "traces" / "traces_syn" / "trace_pkg_1.json").write_text(json.dumps(_synthetic_trace()))
    gold = "--- a/pkg/mod.py\n+++ b/pkg/mod.py\n@@\n-x\n+y\n"
    pd.DataFrame([{
        "id": "pkg_1", "task_repo": "o/pkg", "problem_statement": "", "gold_fix": gold,
        "test_patch": "", "resolved": True, "exit_code": 0, "agent_patch_len": len(gold),
        "tool_calls": 3, "solve_time": 20.0, "prediction": gold,
        "error": "Agent exceeded session timeout (7.0 min)", "trace_path": "", "test_output_tail": "1 passed",
    }]).to_parquet(tmp_path / "experiment_logs" / "experiment_syn.parquet")
    return Experiment("syn", root=tmp_path)


def test_synthetic_pairing_and_counting(synthetic: Experiment):
    calls = synthetic.calls.set_index("step_id")
    assert len(synthetic.calls) == 7
    # Late observations are paired with their calls.
    sub_call = synthetic.calls[synthetic.calls["function"] == SUB].iloc[0]
    assert sub_call["obs_step_id"] == 6 and sub_call["outcome"] == "ok" and sub_call["phase"] == "delegate"
    read = synthetic.calls[(synthetic.calls["step_id"] == 4) & (synthetic.calls["function"] == "read_file")].iloc[0]
    assert read["obs_step_id"] == 5 and not read["main"]
    assert calls.loc[7, "outcome"] == "malformed_args" and not calls.loc[7, "counted"]
    assert calls.loc[9, "outcome"] == "budget_exhausted" and not calls.loc[9, "counted"]
    assert calls.loc[10, "outcome"] == "no_observation" and not calls.loc[10, "counted"]

    task = synthetic.tasks.iloc[0]
    assert task["tool_calls_derived"] == 3 and task["tool_count_match"]
    assert task["calls_subagents"] == 2 and task["calls_main"] == 1
    assert task["n_delegations"] == 1
    assert task["first_edit_call"] == 3 and task["edited_gold"] and task["read_gold"]
    assert task["n_compactions"] == 1
    assert task["termination"] == "session_timeout"
    assert task["failure_mode"] == "resolved"
    assert synthetic.observed_limits["max_tool_calls"] == 3
    assert synthetic.observed_limits["max_time_minutes"] == 7.0


def test_missing_paths_raise(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        Experiment("nope", root=tmp_path)


# ==================== Real data reconciliation ====================

REAL = [n for n in list_experiments(REPO_ROOT) if (REPO_ROOT / "traces" / f"traces_{n}").is_dir()]


@pytest.mark.skipif(not REAL, reason="no local traces (gitignored)")
@pytest.mark.parametrize("name", REAL)
def test_tool_counts_reconcile_with_harness(name):
    tasks = Experiment(name).tasks
    traced = tasks[tasks["has_trace"]]
    mismatched = traced.loc[~traced["tool_count_match"], "task_id"].tolist()
    assert not mismatched, f"{name}: derived tool count != harness on {mismatched}"
