## Task Results
- Produced when evaluation has been completed on a given task.
```python
class TaskResult(adk_eval_core.models.base.BaseTaskResult)
TaskResult(
    task_id: 'str | None' = None, 
    instance_id: 'str | None' = None, 
    error: 'str | None' = None, 
    trace_json_path: 'str | None' = None, 
    *, 
    resolved: bool = False, 
    status: str = 'SUCCESS', 
    duration_seconds: Annotated[float, Ge(ge=0.0)] = 0.0, 
    cost_usd: Annotated[float, Ge(ge=0.0)] = 0.0, 
    total_tokens: Annotated[int, Ge(ge=0)] = 0, 
    total_llm_calls: Annotated[int, Ge(ge=0)] = 0, 
    error_message: str | None = None, 
    trace_path: str | None = None, 
    metadata: dict[str, typing.Any] = <factory>, 
    repo: str = '', 
    agent_patch: str = '', 
    test_output: str = '', 
    test_exit_code: int = 0, 
    trace: Any = None, 
    tool_calls: int = 0, 
    task_index: int | None = None,
    **data: Any
) -> None
```

## Eval Config (self expl.)
```python
class EvalConfig(builtins.object)
EvalConfig(
    tasks_path: 'Path', 
    snapshots_dir: 'Path', 
    results_dir: 'Path' 
    submission_dir: 'Path', 
    models: 'ModelRegistry', 
    image: 'str' = 'swebench-sandbox:latest', 
    sandbox: 'str' = 'docker', 
    wheels_dir: 'Path | None' = None, 
    graph_dir: 'str' = 'data/graphs', 
    embeddings_dir: 'str' = 'data/embeddings', 
    budget: 'EvaluationBudget' = <factory>, 
    harness: 'HarnessLimits' = <factory>, 
    timeout_seconds: 'int | None' = None, 
    verification_timeout_seconds: 'int | None' = None, 
    max_time_minutes: 'int | float | None' = None, 
    max_tool_calls: 'int | None' = None, 
    max_turns: 'int | None' = None, 
    max_llm_calls: 'int | None' = None, 
    task_ids: 'list[str] | None' = None, 
    verbose: 'bool' = False, 
    skip_agent_patch: 'bool' = False, 
    limits: 'SubmissionLimits | None' = None, 
    generation_constraints: 'GenerationConstraints | None' = None, adapter_manifest: 'AdapterManifest | None' = None, 
    context_cache_config: 'ContextCacheConfig | None' = None, events_compaction_config: 'EventsCompactionConfig | None' = None, concurrency: 'int' = 1, 
    shard_index: 'int | None' = None, 
    num_shards: 'int | None' = None, 
    display_mode: "Literal['auto', 'dashboard', 'single', 'quiet'] | str" = 'auto', 
    enable_sandbox_testing: 'bool' = True
) -> None
```