"""This script will house the classes and methods used to 
construct a python structure for the log traces generated from an 
experiment post run.
"""

from dataclasses import dataclass


# ====================== Utility Structures for Sub-Dicts in a Trace ======================

@dataclass
class ToolCalls:
    """This class provides a python container for the tool calls."""
    tool_call_id: str
    function_name: str
    arguments: str
    extra: dict

    def __str__(self) -> str:
        """Provides a string representation for the ToolCalls class."""
        representation_str = (
            "ToolCalls(\n"
            f"  tool_call_id: {self.tool_call_id}\n"
            f"  function_name: {self.function_name}\n"
            f"  arguments: {self.arguments}\n"
            f"  extra: {self.extra}\n"
            ")"
        )
        return representation_str


@dataclass
class Observation:
    """This class provides a python container for the observations."""
    content: str
    extra: dict

    def __str__(self) -> str:
        """Provides a string representation for the Observation class."""
        representation_str = (
            "Observation(\n"
            f"  content: {self.content}\n"
            f"  extra: {self.extra}\n"
            ")"
        )
        return representation_str


@dataclass
class Metrics:
    """This class provides a python container for the metrics."""
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    total_tokens: int

    def __str__(self) -> str:
        """Provides a string representation for the Metrics class."""
        representation_str = (
            "Metrics(\n"
            f"  prompt_tokens: {self.prompt_tokens}\n"
            f"  completion_tokens: {self.completion_tokens}\n"
            f"  cached_tokens: {self.cached_tokens}\n"
            f"  total_tokens: {self.total_tokens}\n"
            ")"
        )
        return representation_str


# ====================== Main Structures compling a Log Traces per Task / Step ======================


@dataclass
class LogStruct:
    """This class provides a python container for log traces."""
    task_id: str
    step_id: int
    source: str
    message: str | None
    model_name: str | None
    toolcalls: ToolCalls | None
    observation: Observation | None
    metrics: Metrics | None
    llm_call_count: int | None
    extra: dict

    def __str__(self) -> str:
        """Provides a string representation for the LogStruct class."""
        representation_str = (
            "LogStruct(\n"
            f"  task_id: {self.task_id}\n"
            f"  step_id: {self.step_id}\n"
            f"  source: {self.source}\n"
            f"  message: {self.message}\n"
            f"  model_name: {self.model_name}\n"
            f"  toolcalls: {self.toolcalls}\n"
            f"  observation: {self.observation}\n"
            f"  metrics: {self.metrics}\n"
            f"  llm_call_count: {self.llm_call_count}\n"
            f"  extra: {self.extra}\n"
            ")"
        )
        return representation_str

    @classmethod
    def from_dict(cls, json_dict: dict, task_id: str) -> 'LogStruct':
        """Constructs the LogStruct instance from JSON dict."""
        
        # Safe access for all the conditional properties 
        model_name_parsed = json_dict.get("model_name", None)
        message_parsed = json_dict.get("message", None)
        llm_call_count_parsed = json_dict.get("llm_call_count", None)

        raw_tool_calls = json_dict.get("tool_calls", None)
        tool_calls_parsed = (
            ToolCalls(**raw_tool_calls[0])
            if raw_tool_calls is not None
            else None
        )

        raw_observation = json_dict.get("observation", None)
        observation_parsed = (
            Observation(**raw_observation)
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
            toolcalls=tool_calls_parsed,
            observation=observation_parsed,
            metrics=metrics_parsed,
            llm_call_count=llm_call_count_parsed,
            extra=json_dict["extra"]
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
