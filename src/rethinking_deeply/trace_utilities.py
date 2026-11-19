"""Classification and parsing helpers for trace analysis.

- `classify_agent_confidence`: regex mode of an agent message (exploring / stalling / confident).
- `command_kind`: what a `run_command` call does (search, view, test, python, ...).
- `classify_call`: outcome of one tool call (ok, search_no_match, edit_no_match, timeout, ...).
- `call_phase`: which phase of the solve a call belongs to (explore, edit, verify, ...).
- `patch_files` / `is_test_path`: files touched by a unified diff, and whether the harness
  resets them before scoring.
"""

import re


# ==================== Agent message modes ====================

# Alternatives end with a non-word character in some cases ("plan:", "now passes!"), so the
# right edge is a negative lookahead instead of `\b` (which needs a word character to its left).
_ALT_END = r"(?!\w)"

PATTERNS = {
    # Planning, investigative reads, searches, and "Wait, let me..." course-corrections
    'exploring': re.compile(
        r"\b(?:let'?s (?:start|read|check|create|refine|run|look|find|search|see|examine|inspect)"
        r"|plan:|need to (?:find|verify|check|see|look)|i'll (?:read|check|search|list|look)"
        r"|now i will (?:read|examine)|search for|find (?:where|the)|see how"
        r"|wait, (?:let me|i should|i see)|let me (?:check|look|read|search|find|see))" + _ALT_END,
        re.IGNORECASE,
    ),
    # Environment errors, truncation issues, or adjustments mid-stream
    'stalling': re.compile(
        r"\b(?:truncated|didn't read enough lines|has moved|i should adjust|wait, the output says"
        r"|still fail(?:s|ing)?|didn't work|did not work|not found|no output)" + _ALT_END,
        re.IGNORECASE,
    ),
    # Root-cause identification, successful test passes, file updates, and final reporting
    'confident': re.compile(
        r"\b(?:confidence is high|found the root cause|found it|successfully|correct and minimal"
        r"|exactly as intended|now passes!?|i will apply the changes|bug was caused by"
        r"|i fixed this|the fix (?:works|is)|the bug is|root cause)" + _ALT_END,
        re.IGNORECASE,
    ),
}


def classify_agent_confidence(agent_message: str) -> str:
    """Classifies an agent message into: stalling, confident, exploring or undetected mode."""
    if PATTERNS["stalling"].search(agent_message):
        return "stalling"
    elif PATTERNS["confident"].search(agent_message):
        return "confident"
    elif PATTERNS["exploring"].search(agent_message):
        return "exploring"
    else:
        return "undetected mode"


def extract_model_name(model_name_raw: str) -> str:
    """Returns the model name from a raw model path such as
    `/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2`.

    The last path segment that is not a bare version number is the model name.
    """
    parts = [p for p in model_name_raw.strip().strip("/").split("/") if p]
    for part in reversed(parts):
        if not part.isdigit():
            return part
    return model_name_raw


# ==================== run_command classification ====================

_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_HEREDOC = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?")
_SEGMENT_SPLIT = re.compile(r"&&|\|\||;")

_SEARCH = {"grep", "egrep", "fgrep", "rg", "ag", "find", "ls", "tree", "locate"}
_VIEW = {"cat", "head", "tail", "nl", "awk", "wc", "less", "more", "sed"}
_WRITE = {"tee", "patch", "mv", "cp", "rm", "mkdir", "touch", "echo", "printf"}
_GIT_REVIEW = {"diff", "status", "show", "log", "blame", "stash"}
_GIT_SEARCH = {"grep", "ls-files"}
_GIT_MUTATE = {"checkout", "apply", "reset", "restore", "commit", "add", "clean"}


def _shell_lines(command: str) -> list[str]:
    """Lines of a shell command with heredoc bodies removed."""
    lines, marker = [], None
    for line in command.splitlines():
        if marker is not None:
            if line.strip() == marker:
                marker = None
            continue
        lines.append(line)
        match = _HEREDOC.search(line)
        if match:
            marker = match.group(1)
    return lines


def _strip_wrappers(tokens: list[str]) -> list[str]:
    """Drops `timeout 15`, `env A=B`, `A=B`, `time`, `nice` prefixes."""
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "timeout":
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
            i += 1  # the duration
        elif tok == "env":
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        elif _ENV_ASSIGN.match(tok) or tok in {"time", "nice", "command", "stdbuf", "exec"}:
            i += 1
        else:
            break
    return tokens[i:]


def _segment_kind(segment: str) -> str | None:
    """Kind of one shell segment (a pipeline); None for `cd` and empty segments."""
    pipeline = segment.split("|")
    tokens = _strip_wrappers(pipeline[0].split())
    if not tokens:
        return None
    head = tokens[0].rsplit("/", 1)[-1]
    rest = tokens[1:]
    redirects = ">" in segment.replace("2>&1", "").replace("2>/dev/null", "").replace(">&2", "")

    if head == "cd":
        return None
    if head in {"pytest", "py.test", "tox", "nox"}:
        return "test"
    if head.startswith("python"):
        if "pytest" in rest[:3] or "unittest" in rest[:3]:
            return "test"
        return "python"
    if head == "git":
        sub = rest[0] if rest else ""
        if sub in _GIT_SEARCH:
            return "search"
        if sub in _GIT_REVIEW:
            return "git_review"
        if sub in _GIT_MUTATE:
            return "git_mutate"
        return "other"
    if head == "sed" and any(t.startswith("-i") for t in rest):
        return "shell_write"
    if head in _VIEW:
        return "shell_write" if redirects and head in {"cat", "awk"} else "view"
    if head in _SEARCH:
        return "search"
    if head in _WRITE:
        return "shell_write" if (redirects or head not in {"echo", "printf"}) else "other"
    return "other"


_SHELL_C = re.compile(r"^\s*(?:timeout\s+\S+\s+)?(?:ba)?sh\s+-c\s+(['\"])(.*)\1\s*$", re.DOTALL)
_PY_WRITE = re.compile(r"\.write\(|write_text\(|open\([^)]*,\s*['\"][wa]")
_PATH_LITERAL = re.compile(r"['\"]((?:/workspace/)?[\w./-]+\.py)['\"]")
_SED_TARGET = re.compile(r"\bsed\s+-i\S*\s+.*?\s['\"]?([\w./-]+\.py)['\"]?\s*$", re.MULTILINE)


def edit_target(command: str | None) -> str | None:
    """Workspace file a `run_command` rewrites (python heredoc writing a file, `sed -i`),
    if any. Agents fall back to this when `edit_file` fails, so it is an edit."""
    if not command:
        return None
    candidates = []
    if _PY_WRITE.search(command):
        candidates += _PATH_LITERAL.findall(command)
    candidates += _SED_TARGET.findall(command)
    for path in candidates:
        path = normalize_path(path)
        if not path.startswith("/") and not is_test_path(path):
            return path
    return None


def command_kind(command: str) -> str:
    """Classifies a `run_command` command.

    Returns one of: test, python_edit, python, shell_write, git_mutate, git_review, search,
    view, other. A command made of several segments (e.g. `cat > /tmp/r.py <<EOF ... EOF` then
    `python3 /tmp/r.py`) takes the kind of its most consequential segment.
    `bash -c '...'` / `sh -c "..."` wrappers are unwrapped. `python_edit` is a python run that
    rewrites a workspace file.
    """
    kind = _command_kind(command)
    if kind == "python" and edit_target(command):
        return "python_edit"
    return kind


def _command_kind(command: str) -> str:
    wrapped = _SHELL_C.match(command or "")
    if wrapped:
        return _command_kind(wrapped.group(2))
    kinds = []
    for line in _shell_lines(command or ""):
        for segment in _SEGMENT_SPLIT.split(line):
            kind = _segment_kind(segment.strip())
            if kind is not None:
                kinds.append(kind)
    if not kinds:
        return "other"
    for kind in ("test", "python", "git_mutate", "shell_write", "git_review", "search", "view"):
        if kind in kinds:
            return kind
    return kinds[0]


# ==================== Tool call outcomes and phases ====================

BUDGETED_TOOLS = frozenset({"run_command", "read_file", "edit_file", "write_file"})
FREE_TOOLS = frozenset({"submit_patch", "get_status"})
GRAPH_TOOLS_PREFIX = ("graph_", "get_graph", "query_graph")

TOOL_ARGS = {
    "run_command": {"command"},
    "read_file": {"filepath", "start_line", "end_line"},
    "edit_file": {"filepath", "old_string", "new_string"},
    "write_file": {"filepath", "content"},
}

# Outcomes that are the agent misusing a tool, as opposed to a command legitimately failing.
TOOL_MISUSE = frozenset({
    "malformed_args", "missing_args", "edit_no_match", "edit_failed", "read_failed",
    "write_blocked", "write_failed", "command_not_found",
})
# Outcomes where the harness stopped the call.
HARNESS_STOP = frozenset({"timeout", "budget_exhausted", "no_observation"})


def exit_code_of(content: dict) -> int | None:
    """Exit code of a run_command result: top level on success, under `details` on error."""
    if "exit_code" in content:
        return content["exit_code"]
    details = content.get("details")
    if isinstance(details, dict):
        return details.get("exit_code")
    return None


def classify_call(function_name: str, arguments: dict, content: dict | None) -> str:
    """Outcome of a tool call given its observation payload (None if it never got one).

    ok, no_observation, malformed_args, missing_args, budget_exhausted, timeout,
    search_no_match, test_failed, python_error, command_not_found, command_failed,
    edit_no_match, edit_failed, read_failed, write_blocked, write_failed, subagent_empty,
    context_overflow, error_other.

    `malformed_args`: the model's tool-call JSON broke apart (e.g. an `old_string` containing
    `: ` split into stray keys) so a mandatory argument went missing; `missing_args` is the
    same rejection without stray keys.
    """
    if content is None:
        return "no_observation"
    if "status" not in content and "error" in content:
        message = str(content["error"])
        if "mandatory input" in message:
            known = TOOL_ARGS.get(function_name)
            stray = known is not None and bool(set(arguments) - known)
            return "malformed_args" if stray else "missing_args"
        if "ContextWindowExceeded" in message:
            return "context_overflow"
        return "error_other"
    if "status" not in content and "raw" in content:
        return "ok" if str(content["raw"]).strip() else "subagent_empty"

    error_type = content.get("error_type")
    if error_type == "BudgetExceeded":
        return "budget_exhausted"
    if error_type == "TimeoutExceeded":
        return "timeout"
    if content.get("status") == "ok":
        return "ok"

    message = str(content.get("error_message") or content.get("error") or "")
    if function_name == "run_command":
        code = exit_code_of(content)
        kind = command_kind(arguments.get("command", ""))
        if code == 124 or code == 137:
            return "timeout"
        if kind == "search" and code == 1:
            return "search_no_match"
        if code in (126, 127):
            return "command_not_found"
        if kind == "test":
            return "test_failed"
        if kind == "python":
            return "python_error"
        return "command_failed"
    if function_name == "edit_file":
        return "edit_no_match" if "not found" in message else "edit_failed"
    if function_name == "read_file":
        return "read_failed"
    if function_name == "write_file":
        return "write_blocked" if "traversal" in message.lower() else "write_failed"
    return "error_other"


def call_phase(function_name: str, arguments: dict, is_agent_tool: bool) -> str:
    """Phase of the solve a tool call belongs to.

    delegate (agent tool), explore (read/search/view), edit (workspace edits),
    verify (python/test runs), review (git diff/status), control (submit/status), other.
    """
    if is_agent_tool:
        return "delegate"
    if function_name in FREE_TOOLS:
        return "control"
    if function_name == "read_file":
        return "explore"
    if function_name in {"edit_file", "write_file"}:
        path = str(arguments.get("filepath", ""))
        return "verify" if path.startswith("/tmp") else "edit"
    if function_name == "run_command":
        command = arguments.get("command", "")
        kind = command_kind(command)
        if kind == "shell_write" and edit_target(command) is None:
            return "verify"  # writing a scratch file (e.g. /tmp/repro.py)
        return {
            "search": "explore", "view": "explore", "test": "verify", "python": "verify",
            "python_edit": "edit", "git_review": "review", "shell_write": "edit",
            "git_mutate": "edit",
        }.get(kind, "other")
    return "other"


# ==================== Patches and file paths ====================

_RUNNER_CONFIGS = {
    "conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini", "setup.py",
    "noxfile.py", ".coveragerc",
}


def normalize_path(path: str) -> str:
    """Repo-relative path: strips `/workspace/`, `./` and `a/`/`b/` diff prefixes."""
    path = path.strip().strip("`'\"")
    for prefix in ("/workspace/", "./"):
        path = path.removeprefix(prefix)
    return path


def is_test_path(path: str) -> bool:
    """True if the harness resets edits to this file before scoring (tests and runner configs)."""
    path = normalize_path(path)
    parts = path.split("/")
    name = parts[-1]
    if name in _RUNNER_CONFIGS:
        return True
    if name.startswith("test_") or name.endswith("_test.py"):
        return True
    return any(p in {"tests", "test", "testing"} for p in parts[:-1])


def patch_files(diff: str | None) -> list[str]:
    """Files touched by a unified diff, in order of appearance."""
    if not diff or diff == "NO_PATCH":
        return []
    files: list[str] = []
    for line in diff.splitlines():
        path = None
        if line.startswith(("+++ ", "--- ")):
            target = line[4:].split("\t")[0].strip()
            if target != "/dev/null":
                path = target[2:] if target[:2] in ("a/", "b/") else target
        elif line.startswith("diff --git "):
            match = re.match(r"diff --git a/(\S+) b/(\S+)", line)
            if match:
                path = match.group(2)
        if path and path not in files:
            files.append(path)
    return files


def is_source_path(path: str) -> bool:
    """A Python file the harness keeps when scoring (not a test or runner config).

    `docs_src/` and `scripts/` count: gold fixes land there too (fastapi tutorials are tested).
    """
    path = normalize_path(path)
    return path.endswith(".py") and not is_test_path(path)
