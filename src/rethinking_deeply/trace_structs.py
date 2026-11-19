"""Python containers for the ATIF log traces written by the harness.

A trace is a list of steps. Each step is one of:
- a harness event (system instruction, task prompt, continuation nudge), source system/user;
- an LLM call (source agent) by the main agent or a sub-agent, carrying zero or more tool
  calls, the token metrics of that call, and usually the observation of its first tool call;
- an author-less system step that carries a late observation: the result of an agent tool
  (sub-agent) call, or the 2nd/3rd result of a step that issued several tool calls.

Observations are therefore not always on the step of their tool call; `trace_analysis`
pairs them back up.
"""

import json

from dataclasses import dataclass, field
from pathlib import Path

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
    """The `extra` dict of a step, tool call or observation."""
    elapsed_s: float
    timestamp: float | None = None
    author: str | None = None          # Missing on system steps that carry late observations
    event_type: str | None = None
    tool_name: str | None = None       # Set on observations
    model_version: str | None = None   # Set on tool calls

    def __str__(self) -> str:
        fields = {k: v for k, v in self.__dict__.items() if v is not None}
        return _format_block("Extra", fields)

    @classmethod
    def from_dict(cls, extra_dict: dict) -> 'Extra':
        return Extra(
            elapsed_s=extra_dict["elapsed_s"],
            timestamp=extra_dict.get("timestamp"),
            author=extra_dict.get("author"),
            event_type=extra_dict.get("event_type"),
            tool_name=extra_dict.get("tool_name"),
            model_version=extra_dict.get("model_version"),
        )


@dataclass
class ToolCall:
    """A tool call issued by an agent."""
    tool_call_id: str
    function_name: str
    arguments: dict
    extra: Extra

    def __str__(self) -> str:
        return _format_block("ToolCall", {
            "tool_call_id": self.tool_call_id,
            "function_name": self.function_name,
            "arguments": self.arguments,
            "extra": self.extra,
        })

    @classmethod
    def from_dict(cls, tool_call_dict: dict) -> 'ToolCall':
        arguments = tool_call_dict.get("arguments") or {}
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {"raw": arguments}
        return ToolCall(
            tool_call_id=tool_call_dict["tool_call_id"],
            function_name=tool_call_dict["function_name"],
            arguments=arguments,
            extra=Extra.from_dict(extra_dict=tool_call_dict["extra"]),
        )


@dataclass
class Observation:
    """The result of a tool call. `content` is the decoded JSON payload.

    Payload shapes seen in the traces:
    - tool result: `status` ("ok"/"error"), plus tool specific keys;
      failed commands put `exit_code` in `details` (a dict);
    - ADK argument validation failure: only `error` (no `status`), the tool never ran;
    - agent tool (sub-agent) result: only `raw`, the sub-agent's final text.
    """
    content: dict
    extra: Extra

    def __str__(self) -> str:
        return _format_block("Observation", {"content": self.content, "extra": self.extra})

    @classmethod
    def from_dict(cls, observation_dict: dict) -> 'Observation':
        raw = observation_dict.get("content")
        if isinstance(raw, dict):
            content = raw
        else:
            try:
                content = json.loads(raw)
                if not isinstance(content, dict):
                    content = {"raw": content}
            except (json.JSONDecodeError, TypeError):
                content = {"raw": raw}
        return Observation(content=content, extra=Extra.from_dict(observation_dict["extra"]))


@dataclass
class Metrics:
    """Token metrics of one LLM call."""
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    total_tokens: int

    def __str__(self) -> str:
        return _format_block("Metrics", self.__dict__)

    @classmethod
    def from_dict(cls, metrics_dict: dict) -> 'Metrics':
        return Metrics(
            prompt_tokens=metrics_dict.get("prompt_tokens", 0) or 0,
            completion_tokens=metrics_dict.get("completion_tokens", 0) or 0,
            cached_tokens=metrics_dict.get("cached_tokens", 0) or 0,
            total_tokens=metrics_dict.get("total_tokens", 0) or 0,
        )


# ====================== Main Structures compiling a Log Trace per Task / Step ======================


@dataclass
class LogStruct:
    """A single step in a log trace."""
    task_id: str
    step_id: int
    source: str
    message: str | None
    model_name: str | None
    toolcalls: list[ToolCall]
    observation: Observation | None
    metrics: Metrics | None
    llm_call_count: int | None
    extra: Extra

    @property
    def author(self) -> str | None:
        """Agent that produced the step; falls back to the observation's author."""
        if self.extra.author is not None:
            return self.extra.author
        if self.observation is not None:
            return self.observation.extra.author
        return None

    def __str__(self) -> str:
        return _format_block("LogStruct", {
            "task_id": self.task_id,
            "step_id": self.step_id,
            "source": self.source,
            "message": self.message,
            "model_name": self.model_name,
            "toolcalls": "\n".join(str(t) for t in self.toolcalls) or None,
            "observation": self.observation,
            "metrics": self.metrics,
            "llm_call_count": self.llm_call_count,
            "extra": self.extra,
        })

    @classmethod
    def from_dict(cls, json_dict: dict, task_id: str) -> 'LogStruct':
        model_name_raw = json_dict.get("model_name")
        raw_observation = json_dict.get("observation")
        raw_metrics = json_dict.get("metrics")
        return LogStruct(
            task_id=task_id,
            step_id=json_dict["step_id"],
            source=json_dict["source"],
            message=json_dict.get("message"),
            model_name=extract_model_name(model_name_raw) if model_name_raw else None,
            toolcalls=[ToolCall.from_dict(tc) for tc in json_dict.get("tool_calls") or []],
            observation=(
                Observation.from_dict(raw_observation) if raw_observation is not None else None
            ),
            metrics=Metrics.from_dict(raw_metrics) if raw_metrics is not None else None,
            llm_call_count=json_dict.get("llm_call_count"),
            extra=Extra.from_dict(json_dict["extra"]),
        )


@dataclass
class TaskStruct:
    """All the steps of one task trace."""
    task_id: str                      # e.g. "fastapi_14851" (the "trace_" prefix is stripped)
    task_steps: list[LogStruct]
    final_metrics: dict = field(default_factory=dict)
    schema_version: str | None = None

    @classmethod
    def from_file(cls, path: Path) -> 'TaskStruct':
        with open(path, "r") as json_file:
            task_json = json.load(json_file)
        task_id = path.stem.removeprefix("trace_")
        return TaskStruct(
            task_id=task_id,
            task_steps=[LogStruct.from_dict(s, task_id=task_id) for s in task_json["steps"]],
            final_metrics=task_json.get("final_metrics") or {},
            schema_version=task_json.get("schema_version"),
        )
