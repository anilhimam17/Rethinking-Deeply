"""This script will house the classes and methods used to
analyse the post experiment log traces.
"""

from collections import defaultdict
from pathlib import Path

import json
import pandas as pd

from .trace_structs import LogStruct, TaskStruct, TaskOutcome
from .trace_utilities import classify_agent_confidence


class ExperimentReport:
    """Generates a post-experiment report from the log traces."""
    def __init__(
            self, 
            trace_dir_path: Path, 
            experiment_solve_frame_path: Path,
            *,
            max_time_per_task: int,
            max_tool_calls: int,
            max_turns: int,
            n_tasks: int
        ) -> None:
        """Class constructor."""
        # Resolving the experiment trace directory
        self.trace_dir_path = trace_dir_path
        if self.trace_dir_path.exists() and self.trace_dir_path.is_dir():
            print("Accessed Traces")
        else:
            print("Failed accessing the traces.")

        # Resolving the experiment solve dataframe
        self.solve_frame_path = experiment_solve_frame_path
        if self.solve_frame_path.exists() and self.solve_frame_path.is_file():
            print("Accessed Solve Frame")
        else:
            print("Failed accessing the solve frame.")
        self.experiment_frame = pd.read_parquet(
            path=self.solve_frame_path,
            engine="pyarrow"
        )

        # Experiment specific parameters
        self.max_time_per_task = max_time_per_task
        self.max_tool_calls = max_tool_calls
        self.max_turns = max_turns
        self.n_tasks = n_tasks

    def construct_taskstructs(self) -> list[TaskStruct]:
        """Iterates through all the detected traces and constructs LogStructs."""
        all_traces = list(self.trace_dir_path.glob("*.json"))
        print(f"Detected: {len(all_traces)} Traces")

        all_taskstructs = []
        for trace in all_traces:
            with open(trace, "r") as json_file:
                task_json = json.load(json_file)

            task_id = trace.stem
            task_steps = task_json["steps"]
            task_final_metrics = task_json["final_metrics"]

            all_logstructs = []
            for step_dict in task_steps:
                parsed_step = LogStruct.from_dict(
                    json_dict=step_dict,
                    task_id=task_id
                )
                all_logstructs.append(parsed_step)

            task_struct = TaskStruct(
                task_id=task_id,
                task_steps=all_logstructs,
                final_metrics=task_final_metrics
            )
            all_taskstructs.append(task_struct)

        return all_taskstructs

    def construct_expenditure_frame(
            self, 
            task: TaskStruct
        ) -> pd.DataFrame:
        """Constructs and returns the expenditure frame for each task."""

        # Expenditure Log
        expenditure_log = defaultdict(list)

        # Accessing and Iterating over the Task Steps
        task_steps = task.task_steps
        for step in task_steps:
            step_message = step.message
            if step_message is not None:
                cls_confidence = classify_agent_confidence(agent_message=step_message)
                expenditure_log["agent_message"].append(step_message)
                expenditure_log["agent_confidence"].append(cls_confidence)
            else:
                expenditure_log["agent_message"].append(None)
                expenditure_log["agent_confidence"].append(None)
            
            toolcalls = step.toolcalls
            observations = step.observation
            metrics = step.metrics
            extras = step.extra
            
            if toolcalls:
                tool_author = toolcalls.extra.get("author")
                tool_time = toolcalls.extra.get("elapsed_s")
                expenditure_log["tool_author"].append(tool_author)
                expenditure_log["tool_function"].append(toolcalls.function_name)
                expenditure_log["tool_time"].append(tool_time)
            else:
                expenditure_log["tool_author"].append(None)
                expenditure_log["tool_function"].append(None)
                expenditure_log["tool_time"].append(None)

            if observations:
                obs_author = observations.extra.get("author", None)
                obs_time = observations.extra.get("elapsed_s", 0)
                obs_content = eval(
                    observations.content
                    .replace("true", "True")
                    .replace("false", "False")
                )
                expenditure_log["observation_author"].append(obs_author)
                expenditure_log["observation_time"].append(obs_time)
                expenditure_log["command_status"].append(obs_content.get("status"))
                expenditure_log["command_exit_code"].append(obs_content.get("exit_code"))
            else:
                # If both toolcalls and observations were none it was a system phase
                if toolcalls is None:
                    expenditure_log["observation_author"].append(extras.get("author", None))
                    expenditure_log["observation_time"].append(extras.get("elapsed_s", 0))
                else:
                    expenditure_log["observation_author"].append(None)
                    expenditure_log["observation_time"].append(None)
                expenditure_log["command_status"].append(None)
                expenditure_log["command_exit_code"].append(None)

            if metrics:
                expenditure_log["prompt_tokens"].append(metrics.prompt_tokens)
                expenditure_log["completion_tokens"].append(metrics.completion_tokens)
                expenditure_log["cached_tokens"].append(metrics.cached_tokens)
                expenditure_log["total_tokens"].append(metrics.total_tokens)
            else:
                expenditure_log["prompt_tokens"].append(0)
                expenditure_log["completion_tokens"].append(0)
                expenditure_log["cached_tokens"].append(0)
                expenditure_log["total_tokens"].append(0)

            expenditure_log["event_type"].append(extras.get("event_type", None))

        expenditure_frame = pd.DataFrame.from_dict(data=expenditure_log)
        return expenditure_frame

    def generate_taskoutcome_report(
            self, 
            experiment_taskstructs: list[TaskStruct]
        ) -> list[TaskOutcome]:
        """Constructs the final task outcome report using all taskstructs."""
        all_taskoutcomes = []

        # Iterating through all the taskstructs
        for taskstruct in experiment_taskstructs:
            # Task Metadata and Final Metrics
            task_id = taskstruct.task_id.split("trace_")[-1]
            task_final_metrics = taskstruct.final_metrics

            # Task budget utilization
            final_logstruct = taskstruct.task_steps[-1]
            total_toolcalls = self.count_toolcalls(task_steps=taskstruct.task_steps)
            tool_util = round(total_toolcalls / self.max_tool_calls, 3)
            step_util = round(task_final_metrics["total_steps"] / self.max_turns, 3)
            time_util = round(final_logstruct.extra["elapsed_s"] / (self.max_time_per_task * 60), 3)
            prompt_token_util = round(task_final_metrics["total_prompt_tokens"] / task_final_metrics["total_tokens"], 3)
            completion_token_util = round(task_final_metrics["total_completion_tokens"] / task_final_metrics["total_tokens"], 3)

            # Task solution state
            task_solve_log = self.experiment_frame[
                self.experiment_frame["id"] == task_id
            ]
            resolve_status = task_solve_log["resolved"].tolist()[0]
            submission_status = task_solve_log["prediction"].tolist() != ["NO_PATCH"]

            # Constructing the final Task Outcome
            task_outcome = TaskOutcome(
                task_id=task_id,
                solved=resolve_status,
                submission_present=submission_status,
                total_steps_used=task_final_metrics["total_steps"],
                total_tokens_used=task_final_metrics["total_tokens"],
                total_prompt_tokens_used=task_final_metrics["total_prompt_tokens"],
                total_completion_tokens_used=task_final_metrics["total_completion_tokens"],
                total_time_elapsed_s=final_logstruct.extra["elapsed_s"],
                total_tools_used=total_toolcalls,
                step_utilization=step_util,
                time_utilization=time_util,
                tool_utilization=tool_util,
                prompt_token_utilization=prompt_token_util,
                completion_token_utilization=completion_token_util
            )
            all_taskoutcomes.append(task_outcome)

        return all_taskoutcomes

    def count_toolcalls(
            self, 
            task_steps: list[LogStruct]
        ) -> int:
        """Returns a count of all the toolcalls made with cost."""
        total_tool_calls = 0
        budget_tools = ["run_command", "read_file", "edit_file", "write_file", "code_analyzer_agent"]

        for step in task_steps:
            tool_call = step.toolcalls
            if tool_call is None:
                continue
            if tool_call.function_name in budget_tools:
                total_tool_calls += 1

        return total_tool_calls

    def generate_error_report(
            self, 
            experiment_taskstructs: list[TaskStruct]
        ) -> pd.DataFrame:
        """Returns a dataframe with the first error step and error rate for each task."""
        error_log = defaultdict(list)

        # Iterating through all the task LogStruct to analyze 
        # the error rate and first error step.
        for task in experiment_taskstructs:
            task_id = task.task_id.split("trace_")[-1]
            
            expenditure_frame = self.construct_expenditure_frame(task=task)
            expenditure_frame["is_error"] = (expenditure_frame["command_status"] == "error").astype(int)
            error_rate = expenditure_frame["is_error"].mean()
            if error_rate > 0:
                error_steps = expenditure_frame[expenditure_frame["is_error"] == 1]
                first_error_step = error_steps.iloc[0].name
            else:
                first_error_step = None

            error_log["task_id"].append(task_id)
            error_log["first_error_step"].append(first_error_step)
            error_log["error_rate"].append(error_rate)
            error_log["is_error"].append(bool(error_rate))

            del expenditure_frame

        error_analysis_frame = pd.DataFrame.from_dict(data=error_log)
        return error_analysis_frame

    def generate_all_error_report(
            self,
            experiment_taskstructs: list[TaskStruct]
        ) -> pd.DataFrame:
        """Returns a dataframe representing all the errors in the experiment."""
        all_errors = defaultdict(list)

        for task in experiment_taskstructs:
            task_id = task.task_id.split("trace_")[-1]
            task_category = task_id.split("_")[0]
            expenditure_frame = self.construct_expenditure_frame(task=task)
            error_steps = expenditure_frame[expenditure_frame["command_status"] == "error"]
            n_error = len(error_steps)

            all_errors["category"].extend([task_category] * n_error)
            all_errors["task_id"].extend([task_id] * n_error)
            all_errors["function_name"].extend(error_steps["tool_function"].tolist())
            all_errors["agent_message"].extend(error_steps["agent_message"].tolist())

            del expenditure_frame

        full_error_frame = pd.DataFrame.from_dict(data=all_errors)
        return full_error_frame



        