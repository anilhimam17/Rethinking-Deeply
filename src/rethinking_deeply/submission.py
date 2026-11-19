"""Loads an archived submission bundle (`submission_logs/submission_<name>/`) and audits it.

The bundle is the declarative YAML the harness ran: `eval_config.yaml` holds the per-task
budgets, `agent.yaml` the root agent, `sub_agents/*.yaml` the agent tools, and `!include`
pulls prompts and sampling configs in. Budgets used by the analysis come from here instead of
being typed into the notebook.
"""

import re

from dataclasses import dataclass, field
from pathlib import Path

import yaml


ALLOWED_MODEL = "gemma-4-31b-it-qat-w4a16-ct"
CONTEXT_LIMIT = 32_768
ROOT_CONFIG_NAMES = ("agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml")
STATE_KEYS = {"problem_description", "hints"}


def _make_loader(base_dir: Path, bundle_root: Path, seen: set[Path]) -> type:
    """A SafeLoader whose `!include` resolves relative to `base_dir`."""

    class IncludeLoader(yaml.SafeLoader):
        pass

    def include(loader: yaml.SafeLoader, node: yaml.Node) -> object:
        relative = loader.construct_scalar(node)
        path = (base_dir / relative).resolve()
        if bundle_root not in path.parents and path != bundle_root:
            raise ValueError(f"!include leaves the bundle: {relative}")
        seen.add(path)
        if path.suffix in {".yaml", ".yml"}:
            return _load_yaml(path, bundle_root, seen)
        return path.read_text()

    IncludeLoader.add_constructor("!include", include)
    return IncludeLoader


def _load_yaml(path: Path, bundle_root: Path, seen: set[Path]) -> object:
    seen.add(path.resolve())
    loader = _make_loader(path.parent, bundle_root, seen)
    with open(path) as fh:
        return yaml.load(fh, Loader=loader)


@dataclass
class AgentConfig:
    """One agent of the bundle (the root agent or an agent tool)."""
    name: str
    model: str | None
    adapter: str | None
    instruction: str
    tools: list[str]
    agent_tools: list[str]                 # names of sub-agents wired as agent tools
    sampling: dict
    source: Path

    @property
    def max_output_tokens(self) -> int | None:
        return self.sampling.get("max_output_tokens")

    @property
    def thinking_budget(self) -> int | None:
        return (self.sampling.get("thinking_config") or {}).get("thinking_budget")


@dataclass
class Bundle:
    """A loaded submission bundle."""
    path: Path
    evaluation: dict
    root: AgentConfig
    agents: dict[str, AgentConfig]          # every agent incl. root, by name
    files: list[Path]                       # all files in the bundle
    referenced: set[Path] = field(default_factory=set)

    @property
    def max_tool_calls(self) -> int | None:
        return self.evaluation.get("max_tool_calls")

    @property
    def max_turns(self) -> int | None:
        return self.evaluation.get("max_turns")

    @property
    def max_time_minutes(self) -> float | None:
        return self.evaluation.get("max_time_minutes")

    @property
    def command_timeout_s(self) -> int | None:
        return self.evaluation.get("timeout_seconds")

    @property
    def sub_agents(self) -> list[str]:
        return [n for n in self.agents if n != self.root.name]

    def summary(self) -> dict:
        """Flat dict of the knobs that experiments vary."""
        out = {
            "max_tool_calls": self.max_tool_calls,
            "max_turns": self.max_turns,
            "max_time_minutes": self.max_time_minutes,
            "command_timeout_s": self.command_timeout_s,
            "sub_agents": ",".join(self.sub_agents) or None,
        }
        for agent in self.agents.values():
            prefix = "root" if agent is self.root else agent.name
            out[f"{prefix}.max_output_tokens"] = agent.max_output_tokens
            out[f"{prefix}.thinking_budget"] = agent.thinking_budget
            out[f"{prefix}.temperature"] = agent.sampling.get("temperature")
            out[f"{prefix}.prompt_chars"] = len(agent.instruction)
        return out


def _agent_from_dict(data: dict, source: Path, bundle_root: Path, seen: set[Path],
                     agents: dict[str, AgentConfig]) -> AgentConfig:
    tools, agent_tools = [], []
    for tool in data.get("tools") or []:
        if isinstance(tool, str):
            tools.append(tool)
        elif isinstance(tool, dict) and "agent_tool" in tool:
            spec = tool["agent_tool"] or {}
            sub_path = (source.parent / spec["config_path"]).resolve()
            sub_data = _load_yaml(sub_path, bundle_root, seen) or {}
            sub = _agent_from_dict(sub_data, sub_path, bundle_root, seen, agents)
            agent_tools.append(sub.name)
    agent = AgentConfig(
        name=data.get("name", source.stem),
        model=data.get("model"),
        adapter=data.get("adapter"),
        instruction=data.get("instruction") or "",
        tools=tools,
        agent_tools=agent_tools,
        sampling=data.get("generate_content_config") or {},
        source=source,
    )
    agents[agent.name] = agent
    return agent


def load_bundle(bundle_dir: Path) -> Bundle:
    """Loads a submission bundle directory."""
    bundle_root = bundle_dir.resolve()
    root_file = next((bundle_root / n for n in ROOT_CONFIG_NAMES if (bundle_root / n).exists()),
                     None)
    if root_file is None:
        raise FileNotFoundError(f"No root agent config in {bundle_dir}")

    seen: set[Path] = set()
    agents: dict[str, AgentConfig] = {}
    root = _agent_from_dict(_load_yaml(root_file, bundle_root, seen) or {}, root_file,
                            bundle_root, seen, agents)

    evaluation: dict = {}
    eval_file = bundle_root / "eval_config.yaml"
    if eval_file.exists():
        evaluation = (_load_yaml(eval_file, bundle_root, seen) or {}).get("evaluation", {})

    files = sorted(p for p in bundle_root.rglob("*") if p.is_file() and p.name != ".DS_Store")
    return Bundle(path=bundle_root, evaluation=evaluation, root=root, agents=agents,
                  files=files, referenced=seen)


# ==================== Audit ====================

_CALLS_STATED = [
    re.compile(r"(\d{2,3})\s+(?:total\s+)?tool calls", re.IGNORECASE),
    re.compile(r"max(?:imum)? tool calls[^.\n\d]{0,40}(\d{2,3})", re.IGNORECASE),
]
# The stated session budget ("7-minute wall clock", "stops at 8 minutes"), not checkpoints
# such as "if you reach 5 minutes of elapsed time".
_MINUTES_STATED = re.compile(r"(\d{1,2})-minute|stops at (\d{1,2}) minutes", re.IGNORECASE)
# ADK substitutes `{name}` / `{name?}` / `{app:name}` from session state; other brace content
# (e.g. `json={...}`) is left alone.
_BRACES = re.compile(r"\{+\s*((?:app:|user:|temp:)?[A-Za-z_]\w*)\??\s*\}+")


def _stated(pattern_list: list[re.Pattern], text: str) -> set[int]:
    found = set()
    for pattern in pattern_list:
        for match in pattern.finditer(text):
            found.update(int(g) for g in match.groups() if g)
    return found


def audit_bundle(bundle: Bundle, observed: dict | None = None) -> list[str]:
    """Returns human-readable problems with a bundle.

    `observed` holds limits recovered from the traces (see `Experiment.observed_limits`):
    when the harness enforced a different budget than `eval_config.yaml` says, the archived
    config is not the one that ran.
    """
    issues: list[str] = []
    observed = observed or {}

    for agent in bundle.agents.values():
        if agent.model != ALLOWED_MODEL:
            issues.append(f"[{agent.name}] model is {agent.model!r}, must be {ALLOWED_MODEL!r}")
        mot = agent.max_output_tokens
        if mot and mot > 8192:
            issues.append(
                f"[{agent.name}] max_output_tokens={mot}: any prompt above "
                f"{CONTEXT_LIMIT - mot} tokens raises ContextWindowExceededError "
                f"(compaction only triggers at ~14.3k)"
            )
        for key in set(_BRACES.findall(agent.instruction)) - STATE_KEYS:
            issues.append(f"[{agent.name}] prompt contains {{{key}}}: ADK will try to substitute it")

        minutes = {m for m in _stated([_MINUTES_STATED], agent.instruction)}
        limit = bundle.max_time_minutes
        if limit is not None and minutes and minutes != {limit}:
            issues.append(f"[{agent.name}] prompt states {sorted(minutes)} minutes; "
                          f"eval_config enforces {limit}")
        if agent is bundle.root:
            calls = _stated(_CALLS_STATED, agent.instruction)
            if bundle.max_tool_calls is not None and calls and calls != {bundle.max_tool_calls}:
                issues.append(f"[{agent.name}] prompt states {sorted(calls)} tool calls; "
                              f"eval_config enforces {bundle.max_tool_calls}")

    unused = [p.relative_to(bundle.path) for p in bundle.files
              if p.resolve() not in bundle.referenced and p.suffix in {".yaml", ".yml", ".md"}]
    for path in unused:
        issues.append(f"unused file in bundle: {path}")

    for key, value in observed.items():
        configured = bundle.evaluation.get(key)
        if value is not None and configured is not None and float(value) != float(configured):
            issues.append(f"traces show {key}={value} but archived eval_config says {configured}: "
                          f"the archived bundle is not the one that ran")
    return issues
