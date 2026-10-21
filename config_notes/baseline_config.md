# Baseline Configurations

This file stores the naive configurations used to tune the intial development of the model making the first solves and LB submission.

## Harness Limits
- ### Max NB run-time 12hrs ~ 720mins: 
    - 129 tasks in dev set
    - Amounts to 5.5mins per task incl (Patch Generations, Eval, Sandbox Setup and Teardown)
    - **Naive Time Split:** 4mins (patch generation), 1min (patch validation & testing), 0.5min (sandbox orchestration)

- ### Max Context Limit ~ 32768tokens:
    - `read_file` is capped at 150 lines or 10000 chars.
    - **Naive Token / Context Allocation Strategy:** 
        - Thinking Budget: 8192 tokens
        - Max Output Tokens: 8192 tokens
        - Input / Context History budget: 16K tokens
        - The input / context budget will maintain the persistent state of growing input context over the multi-turn solve and not just retain the literal history for the conversations.

- ### Cacheing and Compaction:
    - `Compaction`: It enables managing the long-context conversation taking place between the agents through proactive compression and summarisation of previous turns to manage the persistent state.
    - **Naive Cacheing Config**
    ```python
    context_cache_config=ContextCacheConfig(
        min_tokens=2048,        # Min no of tokens accured before Cacheing is relevant 
        ttl_seconds=1800,       # Time before cache shard is considered stale
        cache_intervals=10      # No of turns before a cache update is sought by the system
    )
    ```
    - **Naive Compaction Config**
    ```python
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=5,      # No of turns or steps before Compaction is checked
        overlap_size=5,             # Context Continuity when applying tokenization for considering overlaps between tokens in the same turn
        token_threshold=8192,       # Raw threshold after which Compaction action is carried
        event_retention_size=10,    # Abstract meaningful states held in memory after radical pruning of context
    )
    ```

## Hardware and Accelerator Config
- ### VLLM:
    - tensor_parallel_size = 4
    - gpu_memory_utilization = 0.9
    - max_model_len = 32768 (inc. of all the token budgets)
    - enable_auto_tool_choice = True
    - tool_call_parser = "gemma4"
    - reasoning_parser = "gemma4"

## LoRA Sizing and Serving
- Submission support multiple LoRA adapters with various specialisations instead of a single generalisation.
- ### LoRA limits:
    - Max Rank: 128
    - Max LoRAs: Couldn't find a limit
    - Default LoRAs: 8
- ### LoRA sizing guide:
    - For a 31B model in bfloat16 targeting all linear projections (q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj) while fitting within the combined submission budget of 3GB:
        - Rank r = 16: ~110-220 MB per adapter (easily fits 8 specialized adapters within < 3 GiB).
        - Rank r = 32: ~220-450 MB per adapter (fits 6-8 adapters within < 3 GiB).
        - Rank r = 64: ~450-900 MB per adapter (fits 3-6 adapters within < 3 GiB).
        - Rank r = 128 (max_lora_rank): ~0.9-1.8 GB per adapter (fits 1-3 high-rank adapters within < 3 GiB).
- **For the Naive Baseline I am not considering any LoRA adapters. Will add them in as performance enhancer post the baseline which gets on the LB**

## Miscellaneous Limits
- ### Tool Calls: 
    - Hard Limit: 100 
    - Default: 10
    - Naive Baseline: 50

- ### Reasoning Turns:
    - Hard Limit: 500
    - Default: 50
    - Naive Baseline: 50

- ### Single Command Timeout:
    - Hard Limit: 300 seconds
    - Naive Baseline: 120 seconds
