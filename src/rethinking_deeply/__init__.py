from .trace_structs import LogStruct, TaskStruct
from .trace_analysis import Experiment, list_experiments
from .submission import Bundle, audit_bundle, load_bundle
from .compare import (
    compare,
    config_diff,
    flip_table,
    mcnemar_exact,
    mode_shift,
    summary_table,
    task_matrix,
)


__all__ = [
    "Bundle",
    "Experiment",
    "LogStruct",
    "TaskStruct",
    "audit_bundle",
    "compare",
    "config_diff",
    "flip_table",
    "list_experiments",
    "load_bundle",
    "main",
    "mcnemar_exact",
    "mode_shift",
    "summary_table",
    "task_matrix",
]


def main() -> None:
    from .cli import main as cli_main
    cli_main()
