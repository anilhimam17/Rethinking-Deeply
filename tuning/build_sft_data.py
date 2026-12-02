"""Builds the Lora_1 SFT set: resolved V1 traces rebuilt as the exact token sequences vLLM served.

How a sample is made
--------------------
A V1 trace is one long model turn. Each LLM call sees the system prompt, the task prompt and
every earlier call, thoughts included, and the tool results passed through raw. This was checked
against the recorded `prompt_tokens`: rendered with `gemma4_chat_template.jinja`, the context
grows by exactly the recorded amount on every call.

That holds until the first compaction. After it, ADK replaces old events with an LLM-written
summary that the traces do not record, so those prompts cannot be rebuilt. A sample is therefore
the **pre-compaction window** of a trace: one sequence holding every call before the first
compaction, with the loss on what the model wrote in each call:

    <|channel>thought ... <channel|><|tool_call>call:NAME{...}<tool_call|><|tool_response>

The final `<|tool_response>` is the model's stop token (eos id 50), so it is trained too.
Prompts, tool declarations and tool results are masked.

The system and task prompts are re-rendered as the V3 bundle will send them: the bundle's
`system.md`, and the task prompt's budget lines taken from its `eval_config.yaml`.

Curation (plan O4); every tier is reported in the output summary:
  0 not an env_broken task · 1 resolved · 2 source patch, no test edits, touches a gold file,
  diff ≤ 3× gold · 4 no 3 identical calls in a row (the window itself ends before the first
  leaked thought or rejected call, so neither is ever trained on) ·
  5 verified after the last edit · cap: the 2 fastest traces per task.
Tier 3 (faithful reasoning) needs a reader, not a script, and is not applied.

Usage:
    uv run python tuning/build_sft_data.py --tokenizer-dir <dir with tokenizer.json> \
        [--tools tuning/tool_declarations.json] [--max-len 16384] [--out analysis_logs/lora1]
"""

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

import jinja2
import pandas as pd
import yaml
from transformers import PreTrainedTokenizerFast

from rethinking_deeply.trace_analysis import Experiment

ROOT = Path(__file__).resolve().parents[1]
RUNS = ["0.15_run1", "0.17_run1", "0.17_run2", "0.17_run3", "0.17_run4"]
BUNDLE = ROOT / "submission_logs" / "submission_0.17_run1"
TEMPLATE = Path(__file__).with_name("gemma4_chat_template.jinja")
LEAK = ("<|channel>", "<channel|>", "<|tool_call>", "<tool_call|>", "<|tool_response>")
TURN_OPEN = "<|turn>model\n"
CALL_CLOSE = "<tool_call|><|tool_response>"
RESPONSE_CLOSE = "<tool_response|>"

# Placeholder declarations. Replace with the exact ones the harness sends (`--tools`): the
# recorded first-call prompt is ~430 tokens longer than these render to.
DEFAULT_TOOLS = [
    ("run_command", "Execute a shell command in /workspace.", {"command": "string"}, ["command"]),
    ("read_file", "Read a file from /workspace with optional 1-indexed inclusive line range.",
     {"filepath": "string", "start_line": "integer", "end_line": "integer"}, ["filepath"]),
    ("edit_file", "Replace old_string with new_string in a file in /workspace.",
     {"filepath": "string", "old_string": "string", "new_string": "string",
      "allow_multiple": "boolean"}, ["filepath", "old_string", "new_string"]),
    ("write_file", "Create or overwrite a file in /workspace.",
     {"filepath": "string", "content": "string"}, ["filepath", "content"]),
    ("get_status", "Return budget consumption and patch status.", {}, []),
    ("submit_patch", "Capture the workspace diff as the final patch.", {}, []),
]


def default_tools() -> list[dict]:
    return [{"type": "function", "function": {
        "name": n, "description": d,
        "parameters": {"type": "object", "properties": {k: {"type": t} for k, t in p.items()},
                       "required": r}}} for n, d, p, r in DEFAULT_TOOLS]


def load_template() -> jinja2.Template:
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True,
                             extensions=["jinja2.ext.loopcontrols"])
    env.globals["raise_exception"] = lambda msg: (_ for _ in ()).throw(ValueError(msg))
    return env.from_string(TEMPLATE.read_text())


def shipped_prompts() -> tuple[str, dict]:
    system = (BUNDLE / "prompts" / "system.md").read_text()
    ev = yaml.safe_load((BUNDLE / "eval_config.yaml").read_text())
    ev = ev.get("evaluation", ev)
    return system, ev


def rebudget(task_prompt: str, ev: dict) -> str:
    """Rewrite the task prompt's budget lines to what the shipped eval_config enforces."""
    out = re.sub(r"- Time allowance: [\d.]+ minutes",
                 f"- Time allowance: {float(ev['max_time_minutes'])} minutes", task_prompt)
    out = re.sub(r"- Tool calls allowance: \d+ calls",
                 f"- Tool calls allowance: {ev['max_tool_calls']} calls", out)
    return re.sub(r"- Max loop iterations: \d+ turns",
                  f"- Max loop iterations: {ev['max_turns']} turns", out)


def window0(steps: list[dict]) -> tuple[list[dict], str]:
    """Agent calls before the first compaction, nudge, text turn or leaked thought."""
    calls, prev = [], None
    for s in steps[2:]:
        tcs = s.get("tool_calls") or []
        pt = (s.get("metrics") or {}).get("prompt_tokens")
        if s["source"] != "agent" or len(tcs) != 1 or pt is None:
            return calls, "stop_event"
        if prev is not None and pt < prev:
            return calls, "compaction"
        if any(tag in (s.get("message") or "") for tag in LEAK):
            return calls, "leak"
        if not tool_ran(s):
            return calls, "bad_call"
        calls.append(s)
        prev = pt
        if tcs[0]["function_name"] == "submit_patch":
            return calls, "submitted"
    return calls, "end"


def tool_ran(step: dict) -> bool:
    """False for calls the tool never ran: ADK rejected malformed or missing arguments."""
    try:
        content = json.loads((step.get("observation") or {}).get("content", ""))
    except (json.JSONDecodeError, TypeError):
        return False
    return isinstance(content, dict) and "status" in content


def repeated_calls(calls: list[dict], n: int = 3) -> bool:
    sig = [json.dumps(c["tool_calls"][0]["arguments"], sort_keys=True)
           + c["tool_calls"][0]["function_name"] for c in calls]
    return any(len(set(sig[i:i + n])) == 1 for i in range(len(sig) - n + 1))


def messages(system: str, task: str, calls: list[dict]) -> list[dict]:
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    for c in calls:
        tc = c["tool_calls"][0]
        m = {"role": "assistant", "content": "", "tool_calls": [{
            "id": tc["tool_call_id"], "type": "function",
            "function": {"name": tc["function_name"], "arguments": tc["arguments"]}}]}
        if c.get("message"):
            m["reasoning_content"] = c["message"]
        msgs.append(m)
        msgs.append({"role": "tool", "tool_call_id": tc["tool_call_id"],
                     "content": observation((c.get("observation") or {}).get("content", ""))})
    return msgs


def observation(content: str) -> str:
    """The trace stores tool output with ASCII escapes (\\u2500); the server got the characters."""
    try:
        return json.dumps(json.loads(content), ensure_ascii=False)
    except (json.JSONDecodeError, TypeError):
        return content


def loss_spans(text: str, n_calls: int) -> list[tuple[int, int]]:
    """Char spans the model wrote: thought + tool call + stop token, one per call."""
    spans, pos = [], text.index(TURN_OPEN) + len(TURN_OPEN)
    for _ in range(n_calls):
        end = text.index(CALL_CLOSE, pos) + len(CALL_CLOSE)
        spans.append((pos, end))
        pos = text.index(RESPONSE_CLOSE, end) + len(RESPONSE_CLOSE)
    return spans


def tokenize(tok, text: str, spans: list[tuple[int, int]]) -> tuple[list[int], list[int]]:
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    ids, mask, si = enc["input_ids"], [], 0
    for a, b in enc["offset_mapping"]:
        while si < len(spans) and a >= spans[si][1]:
            si += 1
        mask.append(int(si < len(spans) and a >= spans[si][0] and b <= spans[si][1]))
    return ids, mask


def diff_size(diff: str | None) -> int:
    return sum(1 for line in (diff or "").splitlines()
               if line[:1] in "+-" and not line.startswith(("+++", "---")))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer-dir", required=True)
    ap.add_argument("--tools", default=None)
    ap.add_argument("--max-len", type=int, default=16384)
    ap.add_argument("--per-task", type=int, default=2)
    ap.add_argument("--heldout", type=int, default=4)
    ap.add_argument("--out", default=str(ROOT / "analysis_logs" / "lora1"))
    args = ap.parse_args()

    tok = PreTrainedTokenizerFast(tokenizer_file=str(Path(args.tokenizer_dir) / "tokenizer.json"))
    tools = json.loads(Path(args.tools).read_text()) if args.tools else default_tools()
    tmpl = load_template()
    system, ev = shipped_prompts()

    def render(msgs):
        return tmpl.render(messages=msgs, tools=tools, bos_token="<bos>",
                           add_generation_prompt=False, enable_thinking=True)

    rows, samples, calib = [], [], []
    for run in RUNS:
        exp = Experiment(run)
        gold_len = {r.id: diff_size(r.gold_fix) for r in exp.results.itertuples()}
        for t in exp.tasks.itertuples():
            row = {"run": run, "task_id": t.task_id, "agent_time_s": t.agent_time_s,
                   "tier0_solvable": t.env_broken is None or pd.isna(t.env_broken),
                   "tier1_resolved": bool(t.resolved)}
            patch_len = diff_size(exp.results.set_index("id").at[t.task_id, "prediction"])
            row["tier2_patch"] = bool(t.patch_has_source and not t.edited_tests
                                      and t.gold_hit != "none"
                                      and patch_len <= 3 * max(gold_len[t.task_id], 1))
            trace = exp.traces_dir / f"trace_{t.task_id}.json"
            if not trace.is_file():
                rows.append({**row, "stop": "no_trace"})
                continue
            steps = json.loads(trace.read_text())["steps"]
            calls, stop = window0(steps)
            row.update(stop=stop, n_calls_total=sum(1 for s in steps if s.get("tool_calls")),
                       n_calls_w0=len(calls))
            # Window 0 already ends before any leaked thought or rejected call.
            row["tier4_format"] = not repeated_calls(calls)
            row["tier5_verified"] = bool(t.verified_after_edit)
            row["w0_has_edit"] = any(c["tool_calls"][0]["function_name"] in ("edit_file", "write_file")
                                     for c in calls)
            row["w0_has_submit"] = stop == "submitted"

            # Calibration: rendered vs recorded context at the last window call (no tools term).
            if run == "0.17_run1" and len(calls) >= 2:
                orig = messages(steps[0]["message"], steps[1]["message"], calls[:-1])
                first = messages(steps[0]["message"], steps[1]["message"], [])
                n_last = len(tok(tmpl.render(messages=orig, tools=tools, bos_token="<bos>",
                                             add_generation_prompt=True, enable_thinking=True),
                                 add_special_tokens=False)["input_ids"])
                n_first = len(tok(tmpl.render(messages=first, tools=tools, bos_token="<bos>",
                                              add_generation_prompt=True, enable_thinking=True),
                                  add_special_tokens=False)["input_ids"])
                calib.append({"task_id": t.task_id,
                              "first_call_gap": calls[0]["metrics"]["prompt_tokens"] - n_first,
                              "growth_error": (calls[-1]["metrics"]["prompt_tokens"] - n_last)
                                              - (calls[0]["metrics"]["prompt_tokens"] - n_first)})

            # Render with the shipped prompts, dropping trailing calls past max_len.
            task_prompt = rebudget(steps[1]["message"], ev)
            keep = len(calls)
            while keep > 0:
                text = render(messages(system, task_prompt, calls[:keep]))
                ids, mask = tokenize(tok, text, loss_spans(text, keep))
                if len(ids) <= args.max_len:
                    break
                keep -= 1
            row["n_calls_kept"] = keep
            row["n_tokens"] = len(ids) if keep else 0
            row["n_loss_tokens"] = sum(mask) if keep else 0
            rows.append(row)
            if keep >= 3:
                samples.append({"trace_id": f"{run}/{t.task_id}", "task_id": t.task_id,
                                "agent_time_s": t.agent_time_s, "input_ids": ids,
                                "loss_mask": mask, "weight": 1.0})

    cur = pd.DataFrame(rows)
    tiers = ["tier0_solvable", "tier1_resolved", "tier2_patch", "tier4_format", "tier5_verified"]
    keep_mask = pd.Series(True, index=cur.index)
    print(f"traces: {len(cur)}")
    for tier in tiers:
        keep_mask &= cur[tier].fillna(False).astype(bool)
        print(f"  after {tier:<16} {int(keep_mask.sum()):>4}  "
              f"tasks {cur[keep_mask].task_id.nunique()}")
    keep_mask &= cur["n_calls_kept"].fillna(0) >= 3
    print(f"  after w0 ≥ 3 calls     {int(keep_mask.sum()):>4}  tasks {cur[keep_mask].task_id.nunique()}")
    passed = cur[keep_mask].sort_values("agent_time_s")
    chosen = passed.groupby("task_id").head(args.per_task)
    cur["selected"] = cur.index.isin(chosen.index)
    print(f"  after cap {args.per_task}/task        {len(chosen):>4}  tasks {chosen.task_id.nunique()}")

    picked = {f"{r.run}/{r.task_id}" for r in chosen.itertuples()}
    data = [s for s in samples if s["trace_id"] in picked]
    rng = random.Random(0)
    multi = [s for s in data if Counter(x["task_id"] for x in data)[s["task_id"]] >= 2]
    held = {s["trace_id"] for s in rng.sample(multi, min(args.heldout, len(multi)))}
    for s in data:
        s["split"] = "heldout" if s["trace_id"] in held else "train"

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "lora1_sft.jsonl", "w") as f:
        for s in data:
            f.write(json.dumps(s) + "\n")
    cur.to_parquet(out / "curation_v1.parquet")

    train = [s for s in data if s["split"] == "train"]
    n_tok = sum(len(s["input_ids"]) for s in train)
    n_loss = sum(sum(s["loss_mask"]) for s in train)
    lens = sorted(len(s["input_ids"]) for s in train)
    sel = cur[cur.selected]
    print(f"\nsamples: {len(train)} train + {len(data) - len(train)} held-out")
    print(f"train tokens/epoch: {n_tok:,}  loss tokens: {n_loss:,}  "
          f"len p50 {lens[len(lens) // 2]:,} max {lens[-1]:,}")
    print(f"window 0 keeps {sel.n_calls_kept.sum() / sel.n_calls_total.sum():.0%} of calls; "
          f"has an edit in {sel.w0_has_edit.mean():.0%}, reaches submit in {sel.w0_has_submit.mean():.0%}")
    print("window stop reasons:", dict(Counter(sel.stop)))
    if calib:
        c = pd.DataFrame(calib)
        print(f"calibration (0.17_run1, {len(c)} traces): growth error "
              f"median {c.growth_error.median():.0f}, |max| {c.growth_error.abs().max():.0f}; "
              f"tool-declaration gap median {c.first_call_gap.median():.0f} tokens "
              f"(0 once --tools is exact)")
    print(f"wrote {out / 'lora1_sft.jsonl'}")


if __name__ == "__main__":
    main()
