"""This script will house the classes and methods used to 
construct a python structure for the log traces generated from an 
experiment post run.
"""

import json

from dataclasses import dataclass
from .trace_utilities import extract_model_name


def _format_block(name: str, fields: dict[str, object]) -> str:
    """Formats a struct as an indented block, indenting multi-line field values under their key."""
    lines = [f"{name}("]
    for key, value in fields.items():
        value_lines = str(value).splitlines() or [""]
        lines.append(f"  {key}: {value_lines[0]}")
        lines.extend(f"  {line}" for line in value_lines[1:])
    lines.append(")")
    return "\n".join(lines)


# ====================== Utility Structures for Sub-Dicts in a Trace ======================

@dataclass
class Extra:
    """This class provides a python container for the extra args in each turn."""
    elapsed_s: float
    author: str
    event_type: str | None = None
    tool_name: str | None = None

    def __str__(self) -> str:
        """Provides a string representation for the extra args called in a turn."""
        fields: dict[str, object] = {
            "author": self.author,
            "elapsed_s": self.elapsed_s,
        }
        if self.event_type:
            fields["event_type"] = self.event_type
        if self.tool_name:
            fields["tool_name"] = self.tool_name
        return _format_block("Extra", fields)

    @classmethod
    def from_dict(cls, extra_dict: dict) -> 'Extra':
        """Reconstructs the Extra object from the dict."""
        return Extra(
            author=extra_dict["author"],
            elapsed_s=extra_dict["elapsed_s"],
            event_type=extra_dict.get("event_type"),
            tool_name=extra_dict.get("tool_name")
        )


@dataclass
class ToolCall:
    """This class provides a python container for the toolcall made by the agent."""
    tool_call_id: str
    function_name: str
    arguments: dict
    extra: Extra

    def __str__(self) -> str:
        """Provides a string representation for the ToolCall class."""
        return _format_block("ToolCall", {
            "tool_call_id": self.tool_call_id,
            "function_name": self.function_name,
            "arguments": self.arguments,
            "extra": self.extra,
        })

    @classmethod
    def from_dict(cls, tool_call_dict: dict) -> 'ToolCall':
        """Reconstructs the ToolClass object from dict."""
        extra_dict = tool_call_dict["extra"]

        return ToolCall(
            tool_call_id=tool_call_dict["tool_call_id"],
            function_name=tool_call_dict["function_name"],
            arguments=tool_call_dict["arguments"],
            extra=Extra.from_dict(extra_dict=extra_dict)
        )


@dataclass
class Observation:
    """This class provides a python container for the observations."""
    content: dict
    extra: Extra

    def __str__(self) -> str:
        """Provides a string representation for the Observation class."""
        return _format_block("Observation", {
            "content": self.content,
            "extra": self.extra,
        })

    @classmethod
    def from_dict(cls, observation_dict: dict) -> 'Observation':
        "Reconstructs the Observation object from dict."
        return Observation(
            content=json.loads(observation_dict["content"]),
            extra=Extra.from_dict(extra_dict=observation_dict["extra"])
        )


@dataclass
class Metrics:
    """This class provides a python container for the metrics."""
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    total_tokens: int

    def __str__(self) -> str:
        """Provides a string representation for the Metrics class."""
        return _format_block("Metrics", {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cached_tokens": self.cached_tokens,
            "total_tokens": self.total_tokens,
        })


# ====================== Main Structures compling a Log Traces per Task / Step ======================


@dataclass
class LogStruct:
    """This class provides a python container for a single step in log trace."""
    task_id: str
    step_id: int
    source: str
    message: str | None
    model_name: str | None
    toolcall: ToolCall | None
    observation: Observation | None
    metrics: Metrics | None
    llm_call_count: int | None
    extra: Extra

    def __str__(self) -> str:
        """Provides a string representation for the LogStruct class."""
        return _format_block("LogStruct", {
            "task_id": self.task_id,
            "step_id": self.step_id,
            "source": self.source,
            "message": self.message,
            "model_name": self.model_name,
            "toolcall": self.toolcall,
            "observation": self.observation,
            "metrics": self.metrics,
            "llm_call_count": self.llm_call_count,
            "extra": self.extra,
        })

    @classmethod
    def from_dict(cls, json_dict: dict, task_id: str) -> 'LogStruct':
        """Constructs the LogStruct instance from JSON dict."""
        
        # Safe access for all the conditional properties 
        model_name_raw = json_dict.get("model_name", None)
        model_name_parsed = (
            extract_model_name(model_name_raw=model_name_raw)
            if model_name_raw else None
        )
        message_parsed = json_dict.get("message", None)
        llm_call_count_parsed = json_dict.get("llm_call_count", None)

        raw_tool_call = json_dict.get("tool_calls", None)
        tool_calls_parsed = (
            ToolCall.from_dict(tool_call_dict=raw_tool_call[0])
            if raw_tool_call else None
        )

        raw_observation = json_dict.get("observation", None)
        observation_parsed = (
            Observation.from_dict(observation_dict=raw_observation)
            if raw_observation is not None
            else None
        )

        raw_metrics = json_dict.get("metrics", None)
        metrics_parsed = (
            Metrics(**raw_metrics)
            if raw_metrics is not None
            else None
        )

        return LogStruct(
            task_id=task_id,
            step_id=json_dict["step_id"],
            source=json_dict["source"],
            message=message_parsed,
            model_name=model_name_parsed,
            toolcall=tool_calls_parsed,
            observation=observation_parsed,
            metrics=metrics_parsed,
            llm_call_count=llm_call_count_parsed,
            extra=Extra.from_dict(extra_dict=json_dict["extra"])
        )


@dataclass
class TaskStruct:
    """This class provides a python container for all the steps in each task trace."""
    task_id: str
    task_steps: list[LogStruct]
    final_metrics: dict


@dataclass
class TaskOutcome:
    """This class provides key summary metrics for a task."""
    # Task meta data
    task_id: str
    solved: bool
    
    # Called submit patch
    submission_present: bool

    # Task Expenditure
    total_steps_used: int
    total_tokens_used: int                  # All token inc.
    total_prompt_tokens_used: int           # All input tokens (inc. explicit instructions & chat history)
    total_completion_tokens_used: int       # All output tokens (generated as result of input)
    total_time_elapsed_s: float
    total_tools_used: int

    # Budget usage stats
    step_utilization: float
    time_utilization: float
    tool_utilization: float
    prompt_token_utilization: float
    completion_token_utilization: float
