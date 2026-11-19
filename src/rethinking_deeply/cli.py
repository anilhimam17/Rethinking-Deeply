"""Command line entry point: `uv run rethinking-deeply <command>`.

    summary [NAME ...]          headline table for the named (default: all) experiments
    report NAME                 headline, audit, funnel, failure modes, termination, errors
    compare PARENT CHILD        paired flips + McNemar, mode shift, config diff, flipped tasks
    trace NAME TASK_ID          one-line-per-call timeline of a task
"""

import argparse

import pandas as pd

from .compare import compare, config_diff, flip_table, mode_shift, summary_table
from .trace_analysis import Experiment, list_experiments


def _print(title: str, obj: object) -> None:
    print(f"\n=== {title} ===")
    print(obj)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="rethinking-deeply")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("summary")
    p.add_argument("names", nargs="*")
    p = sub.add_parser("report")
    p.add_argument("name")
    p = sub.add_parser("compare")
    p.add_argument("parent")
    p.add_argument("child")
    p = sub.add_parser("trace")
    p.add_argument("name")
    p.add_argument("task_id")
    args = parser.parse_args(argv)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 40)

    if args.cmd == "summary":
        names = args.names or list_experiments()
        _print("summary", summary_table([Experiment(n) for n in names]))
    elif args.cmd == "report":
        exp = Experiment(args.name)
        _print("headline", pd.Series(exp.headline()))
        _print("audit", "\n".join(exp.audit()) or "clean")
        _print("funnel", exp.funnel())
        _print("failure modes", exp.tasks["failure_mode"].value_counts())
        _print("termination", exp.tasks["termination"].value_counts())
        _print("tool call outcomes", exp.error_table())
    elif args.cmd == "compare":
        parent, child = Experiment(args.parent), Experiment(args.child)
        _print(f"{child.name} vs {parent.name}", compare(parent, child))
        _print("failure-mode shift", mode_shift(parent, child))
        _print("config diff", config_diff(parent, child))
        _print("flipped tasks", flip_table(parent, child))
    elif args.cmd == "trace":
        print(Experiment(args.name).trace(args.task_id))


if __name__ == "__main__":
    main()
