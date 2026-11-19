"""Comparisons across experiments.

- `compare(parent, child)`: paired flips on the shared tasks with an exact McNemar test, overall
  and by repo. A 2-task change on 129 tasks is noise; this says how much noise.
- `flip_table(parent, child)`: the gained / lost tasks with each side's failure mode, so a
  debrief can say *why* a task flipped.
- `summary_table(experiments)`: one row of headline metrics per experiment.
- `task_matrix(experiments)`: task x experiment resolved matrix, with how often each task is
  solved: always-solved tasks carry no signal, never-solved tasks are where gains must come
  from, sometimes-solved tasks measure run-to-run variance.
- `config_diff(parent, child)`: which bundle knobs changed between two runs.
"""

from math import comb

import pandas as pd

from .trace_analysis import Experiment


def mcnemar_exact(gained: int, lost: int) -> float:
    """Two-sided exact McNemar p-value (binomial test on the discordant pairs)."""
    n = gained + lost
    if n == 0:
        return 1.0
    k = min(gained, lost)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _paired(parent: Experiment, child: Experiment) -> pd.DataFrame:
    a = parent.tasks.set_index("task_id")
    b = child.tasks.set_index("task_id")
    common = a.index.intersection(b.index)
    frame = pd.DataFrame({
        "repo": a.loc[common, "repo"],
        "parent": a.loc[common, "resolved"],
        "child": b.loc[common, "resolved"],
        "parent_mode": a.loc[common, "failure_mode"],
        "child_mode": b.loc[common, "failure_mode"],
        "parent_termination": a.loc[common, "termination"],
        "child_termination": b.loc[common, "termination"],
    })
    frame["flip"] = "both"
    frame.loc[~frame["parent"] & ~frame["child"], "flip"] = "neither"
    frame.loc[~frame["parent"] & frame["child"], "flip"] = "gained"
    frame.loc[frame["parent"] & ~frame["child"], "flip"] = "lost"
    return frame


def _flip_row(frame: pd.DataFrame, label: str) -> dict:
    counts = frame["flip"].value_counts()
    gained, lost = int(counts.get("gained", 0)), int(counts.get("lost", 0))
    return {
        "group": label,
        "n": len(frame),
        "parent_rate": round(frame["parent"].mean(), 3) if len(frame) else None,
        "child_rate": round(frame["child"].mean(), 3) if len(frame) else None,
        "both": int(counts.get("both", 0)),
        "gained": gained,
        "lost": lost,
        "neither": int(counts.get("neither", 0)),
        "net": gained - lost,
        "p_mcnemar": round(mcnemar_exact(gained, lost), 3),
    }


def compare(parent: Experiment, child: Experiment) -> pd.DataFrame:
    """Paired flips child vs parent on shared tasks, overall and per repo."""
    frame = _paired(parent, child)
    rows = [_flip_row(frame, "all")]
    rows += [_flip_row(g, repo) for repo, g in frame.groupby("repo")]
    out = pd.DataFrame(rows)
    out.attrs["parent"], out.attrs["child"] = parent.name, child.name
    return out


def flip_table(parent: Experiment, child: Experiment) -> pd.DataFrame:
    """Tasks that changed outcome, with the failure mode on the side that failed."""
    frame = _paired(parent, child)
    return frame[frame["flip"].isin(["gained", "lost"])].sort_values(["flip", "repo"])


def mode_shift(parent: Experiment, child: Experiment) -> pd.DataFrame:
    """Failure-mode counts side by side on the shared tasks."""
    frame = _paired(parent, child)
    out = pd.DataFrame({
        parent.name: frame["parent_mode"].value_counts(),
        child.name: frame["child_mode"].value_counts(),
    }).fillna(0).astype(int)
    out["delta"] = out[child.name] - out[parent.name]
    return out.sort_values(parent.name, ascending=False)


def summary_table(experiments: list[Experiment], tasks: set[str] | None = None) -> pd.DataFrame:
    """Headline metrics per experiment, optionally restricted to a shared task subset."""
    rows = []
    for exp in experiments:
        t = exp.tasks if tasks is None else exp.tasks[exp.tasks["task_id"].isin(tasks)]
        solvable = t[t["failure_mode"] != "env_broken"]
        modes = t["failure_mode"].value_counts(normalize=True)
        terms = t["termination"].value_counts()
        rows.append({
            "experiment": exp.name,
            "n": len(t),
            "resolved": int(t["resolved"].sum()),
            "rate": round(t["resolved"].mean(), 3),
            "rate_solvable": round(solvable["resolved"].mean(), 3),
            "patch_rate": round(t["patch_has_source"].mean(), 3),
            "gold_hit": round((t["gold_hit"] != "none").mean(), 3),
            "no_patch": round(modes.get("no_patch", 0), 3),
            "wrong_file": round(modes.get("wrong_file", 0), 3),
            "right_file_wrong_fix": round(modes.get("right_file_wrong_fix", 0)
                                          + modes.get("right_file_import_error", 0)
                                          + modes.get("partial_files", 0), 3),
            "env_broken": int((t["failure_mode"] == "env_broken").sum()),
            "timeouts": int(terms.get("session_timeout", 0)),
            "ctx_errors": int(terms.get("context_window", 0)),
            "submitted": int(terms.get("submitted", 0)),
            "med_calls": t["tool_calls"].median(),
            "med_time_s": round(t["agent_time_s"].median(), 0),
            "med_first_edit_call": t["first_edit_call"].median(),
            "misuse_rate": round(t["misuse_rate"].mean(), 3),
            "compactions": round(t["n_compactions"].mean(), 2),
            "max_prompt_p90": int(t["max_prompt_tokens"].quantile(0.9)),
            "eval_hours": round(t["solve_time"].sum() / 3600, 2),
        })
    return pd.DataFrame(rows).set_index("experiment")


def task_matrix(experiments: list[Experiment]) -> pd.DataFrame:
    """Resolved (1/0, NaN if not run) per task and experiment, plus solve counts."""
    matrix = pd.DataFrame({e.name: e.tasks.set_index("task_id")["resolved"].astype(float)
                           for e in experiments})
    matrix["n_runs"] = matrix[[e.name for e in experiments]].notna().sum(axis=1)
    matrix["n_solved"] = matrix[[e.name for e in experiments]].sum(axis=1)
    matrix["solve_share"] = matrix["n_solved"] / matrix["n_runs"]
    matrix["bucket"] = pd.cut(matrix["solve_share"], [-0.01, 0, 0.999, 1.0],
                              labels=["never", "sometimes", "always"])
    matrix["repo"] = matrix.index.str.rsplit("_", n=1).str[0]
    return matrix.sort_values(["solve_share", "repo"])


def config_diff(parent: Experiment, child: Experiment) -> pd.DataFrame:
    """Bundle knobs that differ between two experiments (prompt length as a proxy for text)."""
    if parent.bundle is None or child.bundle is None:
        return pd.DataFrame()
    a, b = parent.bundle.summary(), child.bundle.summary()
    keys = sorted(set(a) | set(b))
    rows = [{"knob": k, parent.name: a.get(k), child.name: b.get(k)} for k in keys
            if a.get(k) != b.get(k)]
    return pd.DataFrame(rows).set_index("knob") if rows else pd.DataFrame()
