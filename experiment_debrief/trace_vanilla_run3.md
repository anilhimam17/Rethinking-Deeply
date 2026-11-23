# Trace Vanilla Run-3 (V2_run3)

| Experiment | Parent | Tasks | Bundle | LB | Local score |
| --- | --- | --- | --- | --- | --- |
| `vanilla_run3` (the debriefs' planned "Run V") | `0.17_run4` | **126 of 129** (84 solvable); the eval hit the 12-hour cap before `rich_3061`, `rich_3063`, `rich_3064` | <ul><li>Run4 prompt + verifier workflow, 8,108 → 12,461 chars</li><li>Adds `code_verifier_agent` (`run_command` only, temperature 0.1, thinking 1024, max output 4096, prompt 8,354 chars, "at most 6 calls"), called once after a repro; PASS → submit, FAIL → ≤ 4-call revision → submit</li><li>Main agent writes a REQUIREMENTS list and `/tmp/repro.py` before verifying</li><li>Second variable: one-line intent comment above every changed block</li><li>Thinking: 1024 (both agents)</li><li>**Enforced:** 60 calls / 80 turns / 7 min / 300 s, shared by both agents</li></ul> | not submitted | 0.270 (34/126); **0.405 solvable (34/84)** |

Numbers come from `notebooks/experiment_analyzer.ipynb` run on `EXPERIMENT = "vanilla_run3"`,
plus trace queries on `Experiment("vanilla_run3")` and `Experiment("0.17_run4")` noted inline.
The notebook's `PARENT` was left at `0.17_run3`. **Every comparison here is against the real
parent, `0.17_run4`, restricted to the same 126 tasks** (Run4 on those tasks: 35/126, 35/84
solvable, 10.99 h).
"Solvable" excludes the 42 env-broken tasks: 34 fastapi missing `inline_snapshot`/`dirty_equals`,
and 8 requests with mass collection errors.

---

## 0. Integrity

- **The run did not finish: 126 of 129 tasks, 11.90 h.** The missing three are all rich tasks that
  Run4 did not resolve (`rich_3061` and `rich_3064` wrong fixes, `rich_3063` no patch). They took
  426 s, 424 s and 230 s in Run4. Adding them projects **~12.2 h for 129 tasks: over the cap.**
  On the LB this bundle would most likely error, depending on the LB task count.
  The missing tasks do not bias the score comparison: Run4 resolved none of them.
- **`audit()`:** enforced limits match the archive (60 / 80 / 7 min / 300 s). The derived tool
  count is one short of the harness on 3 tasks (`fastapi_14986`, `rich_4006`, `fastapi_11194`).
  All three ended on the clock, and `fastapi_11194` was cut off mid-verification. This is
  probably a call that the harness counted but that never got an observation (added to the
  backlog).
- **More than one variable changed.** Against Run4 the bundle adds:
  - the verifier sub-agent and its sampling file;
  - the REQUIREMENTS list + `/tmp/repro.py` step that feeds it;
  - intent comments (declared as a second variable in `progress/experiment_runs.md`).

  The verifier effect is separated below by comparing tasks that called it with tasks that did
  not. The comment effect cannot be separated from the rest.
- **Naming:** the V2_run1 / V2_run2 debriefs planned this as `vanilla_run4` and advised against
  running the old `vanilla_run3` analyzer bundle. That bundle was never run. The folder
  `submission_vanilla_run3` now holds the Run V verifier bundle described here.
- The verifier prompt uses `{problem_description?}`, the optional form of the ADK state key. It is
  one of the two allowed keys, so this is not the stray-brace gotcha.

## 1. Headlines

| Metric | V2_run3 (126) | Run4, same 126 |
| --- | --- | --- |
| Resolved | 34/126 (0.270); 34/84 solvable (0.405) | 35/126 (0.278); 35/84 (0.417) |
| Patch rate / gold-hit rate | 0.87 / 0.78 | 0.85 / 0.77 |
| Submitted | 84 | 82 |
| Session timeouts (+ ended without submit) | 37 (+5); **20 (+5) solvable** | 40 (+4); 21 (+4) solvable |
| Median tool calls / median agent time | 29 / 359 s | 26 / 341 s |
| Summed solve time | **11.90 h** | 10.99 h |
| Misuse rate | 1.5% | 2.2% |
| Starting prompt (main agent, median) | **5,420 tokens** | 4,265 |
| Continuation nudges | **63** | 6 |
| Verifier delegations | 65 tasks, once each | none |

- Same score, same number of clock-outs, **+0.91 h** of eval time on the same tasks.

## 2. Solve funnel (84 solvable tasks)

| Stage | V2_run3 | Share | Run4, same 84 |
| --- | --- | --- | --- |
| Gold file surfaced | 80 | 95% | 79 |
| Gold file read | 78 | 93% | 77 |
| Source edit made | 75 | 89% | 72 |
| Patch touches a gold file | 67 | 80% | |
| Resolved | 34 | **40%** | 35 |

### Failure mode × termination (126)

| failure_mode | ended_no_submit | session_timeout | submitted | total |
| --- | --- | --- | --- | --- |
| env_broken | 0 | 17 | 25 | 42 |
| no_patch | 0 | 9 | 0 | 9 |
| partial_files | 0 | 5 | 9 | 14 |
| resolved | 5 | 0 | 29 | 34 |
| right_file_import_error | 0 | 0 | 2 | 2 |
| right_file_wrong_fix | 0 | 6 | 13 | 19 |
| wrong_file | 0 | 0 | 6 | 6 |

- Mode shift against Run4 (same 126): no_patch −3, right_file_wrong_fix +2, partial +1,
  import error +1. Failures moved between buckets; none turned into a resolve.
- **Wrong fixes are still too small:** median 6 changed lines, **4 excluding comments**, against 12
  in the gold patch. The REQUIREMENTS list did not make fixes more complete.
- The two import errors were not caused by the verifier:
  - `fastapi_14851` explored for 59 calls, then made one Python-fallback edit at call 60 that
    broke `class APIRouter(routing.Router` into a syntax error. No verifier call, budget exhausted.
  - `fastapi_15661` was missing a name the hidden test imports (`RELEASE_NOTES_HEADER`).

## 3. The verifier: cost, reach and signal

### Cost

| | Value |
| --- | --- |
| Delegations | 65 (in 65 tasks; never twice) |
| Called at (median) | call 18, **178 s** elapsed; first edit in those tasks at 104 s |
| Duration median / p90 / max | 56 s / 93 s / 174 s |
| Inner tool calls per delegation, median / max | **8 / 15** (prompt says 6); > 6 in 41 of 60 |
| Inner calls, all tasks | 520 budgeted calls, 13% of the run's budgeted calls |
| Inner command mix | 173 searches, 142 python, 107 pytest, 77 git |
| Started with < 180 s left (against the rule) | 16 of 65; 9 with < 120 s |
| Cut off by the clock, no report | 5 (`fastapi_11194`, `httpx_3672` and 3 env-broken) |
| Empty or unparseable report | 1 empty (`rich_3052`), 1 without a `<VERDICT>` tag |
| Total verifier time | ~1.0 h (3,643 s with a report + ~440 s cut off) |

### Reach: it only sees the tasks that were already going well

| Solvable tasks | n | Resolved | Run4 resolved, same tasks | Clock-outs |
| --- | --- | --- | --- | --- |
| Called the verifier | 43 | 26 (60%) | **26** | 4 |
| Never called it | 41 | 8 (20%) | 9 | 21 |

- **The tasks that called the verifier resolve exactly as often as they did in Run4: 26 and 26.**
  On the tasks it touched, the verifier changed nothing.
- **21 of 25 solvable clock-outs never reached it.** They were still exploring when the clock ran
  out: median first edit at call 23, and 9 never edited. Those are the tasks that need help, and a
  step placed after the fix never sees them.

### Signal: verdicts barely track the hidden tests

| Verdict (solvable) | Tasks | Resolved | P(resolved) |
| --- | --- | --- | --- |
| PASS | 32 | 21 | 66% |
| FAIL | 8 | 4 | 50% |
| No verdict | 3 | 1 | |
| *Base rate of tasks that reached the verifier* | 43 | 26 | 60% |

- **PASS is 6 points above the base rate, and FAIL is a coin flip.** Of the 15 unresolved
  solvable tasks that got a verdict, 11 got PASS.
- **The repro cannot fail.** The verifier reported `repro_patched: pass` on **59 of 59** reports,
  and `repro_original: fail` on 58. The agent's own repro confirms the agent's own reading of the
  issue. When that reading is wrong, the repro is wrong in the same way.
- **Existing-test failures are not a regression signal in this benchmark.**
  - 7 of the 8 FAILs came from an existing test failing on the patch. 4 of those 8 tasks
    resolved anyway (`fastapi_14492`, `rich_3043`, `rich_3278`, `rich_3454`).
  - The hidden `test_patch` often rewrites the very tests that pin the old behaviour, so a test
    breaking is as likely to mean "you changed what the issue asked you to change" as "you broke
    something".
  - `rich_3454` was FAILed for modifying `tests/test_highlighter.py`; test edits are reset before
    scoring, and it resolved.
- **The one clear catch made no difference.** In `rich_3944` an intent comment had been inserted
  into a CSS template string in `rich/_export_format.py`, which broke `test_export_svg`. The
  verifier quoted it, and the agent removed the comment. The task still failed: wrong file.

### What the main agent did with the verdict

| Verdict | n | Work calls after | Made an edit | Submitted | Resolved |
| --- | --- | --- | --- | --- | --- |
| PASS | 51 | 0.18 | 0% | 96% | 41% |
| FAIL | 8 | 6.0 | 25% | 75% | 50% |
| None (cut off) | 5 | 0 | 0% | 0% | 20% |

- **PASS → submit was followed almost perfectly** (48 of 51 submitted with no further calls).
  - That ended at least one winning session early. In `rich_3676` the verifier said PASS at 178 s,
    and the agent submitted a partial patch at 237 s. Run4 resolved the same task by working until
    the clock ran out.
- **FAIL → revision is weak.** Only 2 of 8 edited. `requests_7315` made 28 calls after a FAIL
  against a 4-call limit. No patch was reverted to empty (the rule held).

## 4. Early vs late sub-agent

| | V2_run1 analyzer (early) | V2_run3 verifier (late) |
| --- | --- | --- |
| Called in | 71/75 tasks (95%) | 65/126 (52%) |
| Called at (median) | call 0, 11 s | call 18, 178 s |
| Median duration | 109 s | 56 s |
| Who it reaches | every task, before anything is known | only tasks that already have a patch and a repro: the easy half (60% resolve vs 20%) |
| Where its time comes from | the start, when there is slack | the end, when the clock is scarcest: 16/65 started with < 180 s left, 5 cut off |
| Effect | ±0 against `0.17_run3` (22 = 22 on 75) | ±0 on the tasks it touched (26 = 26); −1 overall |

**The eye-opener: a late sub-agent cannot help the tasks that fail, and it costs every task.**
- **Selection.** A late step only reaches sessions that got through localisation, an edit and a
  repro by ~180 s. Those sessions were already resolving at 60%. The failures (clock-outs, no
  patch, long explorers) never get there.
- **Overlap.** Its evidence (the agent's repro, the agent's REQUIREMENTS) comes from the same
  model and the same reading of the issue. It is a second opinion that shares the first opinion's
  blind spots, so it cannot find the wrong fix in the right file (19 tasks), which is the largest
  failure mode.
- **Fixed costs land on every task, including the 61 that never call it:**
  - starting prompt +1,155 tokens (12.5k chars vs 8.1k);
  - 63 continuation nudges, about one per returned report;
  - the REQUIREMENTS list and repro step.

  Tasks that never called the verifier made the same number of calls as in Run4 (35.4 vs 35.7) but
  took **29 s longer each** (383 s vs 354 s agent time).
- **The 12-hour cap turns this into a hard failure.** Run4 used 11.29 h for 129 tasks. +0.9 h on
  126 tasks pushes the run past 12 h, which is exactly what happened.
- An early sub-agent has the opposite problem. It reaches everything but has nothing to verify,
  and V2_run1/V2_run2 showed that its localisation adds nothing, since the main agent already reads
  the gold file in 92–95% of tasks.

## 5. Budget use (solvable, mean)

| | Resolved | Not resolved |
| --- | --- | --- |
| Agent time (time util) | 280 s (0.67) | 353 s (0.84) |
| Tool calls, both agents (tool util) | 28.2 (0.47) | 33.9 (0.57) |
| Main-agent LLM turns | 26.0 | 34.0 |
| First source edit | call 12.4, 122 s | call 22.0, 199 s |
| Verified after edit | 88% | 66% |
| Compactions | 0.8 | 1.3 |
| Max prompt tokens | 15,073 | 16,549 |
| Harness overhead | 5 s | 26 s |

- Resolved tasks now take 280 s against 230 s in Run4: the verifier and the repro step run before
  every PASS submission.

### Resolve rate by first-edit call (solvable)

| First edit at call | 1–10 | 11–15 | 16–20 | 21–30 | 31–60 | never |
| --- | --- | --- | --- | --- | --- | --- |
| V2_run3 tasks / rate | 27 / 70% | 12 / 42% | 11 / 45% | 14 / 21% | 11 / 18% | 9 / 0% |
| Run4, same 84 | 31 / 65% | 13 / 46% | 10 / 40% | 7 / 57% | 11 / 9% | 12 / 0% |

## 6. Context and time

- Compactions fell from 1.39 to 1.16 per task. The verifier's work happens in its own context,
  and only its report (≤ 4,096 output tokens) comes back. The p90 of the largest prompt rose from
  15.7k to 17.6k tokens because those reports land late in the session.

| Compactions (solvable) | 0 | 1 | 2 | 3+ |
| --- | --- | --- | --- | --- |
| V2_run3 | 12/16 | 16/45 | 6/21 | 0/2 |
| Run4, same 84 | 11/19 | 17/29 | 7/26 | 0/10 |

- **Time:** hours in non-submitted sessions went *down* (5.14 h vs 5.32 h). All of the +0.91 h is
  in sessions that submitted or ran with the verifier:
  - verifier tasks +21 s each (279 s vs 258 s);
  - non-verifier tasks +32 s each (405 s vs 373 s).

## 7. Tool use and errors

- 4,047 tool calls (520 by the verifier). Misuse fell to 1.5%.

| Main agent | V2_run3 | Run4 |
| --- | --- | --- |
| `edit_file` calls per solvable task | 1.02 | 1.47 |
| `edit_file` rejected share (solvable) | 19.8% | 15.6% |
| Python-fallback edits (tasks) / failures | 168 (62) / 15 | 141 (62) / 14 |
| `read_file` failures (path merge) | 20 | 28 |
| `write_blocked` | 2 | 3 |
| Tasks calling `get_status` (solvable) | **62/84** | 32/87 |

- **Intent comments:**
  - They were written: 66 of 75 solvable patches carry them, and they are 20.5% of all added
    lines (Run4: 1.4%).
  - 4 comments contain a colon despite the rule. The `edit_file` rejected share rose from 15.6% to
    19.8% (the notebook example is a `"""` docstring split inside `old_string`).
  - One comment landed inside a string template (`rich_3944`, section 3).
  - Patches with comments resolve 50% and patches without resolve 11%. That is selection: the
    tasks without comments are the rushed late edits.
  - **No measurable benefit, and one measured harm.**
- **`get_status` finally got used: 62/84 solvable tasks** (Run4 32/87). The difference is that the
  prompt tied it to an *action* ("before the verifier", "before the repro") rather than a call
  number ("after Call 15 and Call 25"). This is the most transferable finding of the run.

### Calls by phase (budgeted calls, both agents)

| Phase | Resolved | Not resolved |
| --- | --- | --- |
| explore | 60.0% | 68.9% |
| verify | 27.7% | 20.7% |
| edit | 7.8% | 7.3% |
| review | 4.3% | 2.9% |

## 8. Against the parent

### Against `0.17_run4` (126 shared tasks)

| Group | n | Run4 | V2_run3 | Both | Gained | Lost | Net | p (McNemar) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | 126 | 0.278 | 0.270 | 31 | 3 | 4 | −1 | 1.000 |
| fastapi | 67 | 0.269 | 0.254 | 17 | 0 | 1 | −1 | 1.000 |
| rich | 45 | 0.356 | 0.356 | 13 | 3 | 3 | 0 | 1.000 |

| Task | Run4 | V2_run3 | Verifier | Mechanism |
| --- | --- | --- | --- | --- |
| `rich_4079` gained | no_patch, hit the 60-call cap | resolved (38 calls) | PASS at 270 s | Edited at call 22 instead of exploring to the cap |
| `rich_3777` gained | partial, 60 calls | resolved | not called | |
| `rich_3521` gained | no_patch, timeout | resolved, ended without submit | not called | Working tree scored |
| `fastapi_14851` lost | resolved (ended without submit) | import error | not called | 59 explore calls, a broken edit at call 60 |
| `rich_3772` lost | resolved | wrong fix, timeout | not called | |
| `rich_3676` lost | resolved (ended without submit, 420 s) | partial, submitted at 237 s | **PASS at 178 s** | PASS → immediate submit of an incomplete patch |
| `rich_3506` lost | resolved | no_patch, timeout | not called | |

- **5 of 7 flips never touched the verifier:** run-to-run noise. Of the two that did, one gain
  (`rich_4079`) came from an earlier edit and one loss (`rich_3676`) came from trusting a PASS.
- Net −1 is inside the ±4 noise band (Run2 → Run3 → Run4 flipped 8–9 tasks per pair).

## 9. Did Run V work? (targets from the V2_run1 and V2_run2 debriefs)

| Metric | Target | Run4, same 126 | V2_run3 | Met |
| --- | --- | --- | --- | --- |
| Wrong fixes that also break an existing test | ≤ 3 | 5 | 6 | No |
| `right_file_import_error` | 0 | 1 | 2 | No |
| Verifier calls per task | ≤ 1 | | 1 (65 tasks) | Yes |
| Verifier tool calls per delegation, median / max | ≤ 6 / ≤ 10 | | 8 / 15 | No |
| Verifier duration, median | ≤ 90 s | | 56 s | Yes |
| Solvable timeouts + ended without submit | ≤ Run4 + 3 | 25 | 25 | Yes |
| Summed solve time | ≤ Run4 + 0.3 h and < 11.5 h | 10.99 h | 11.90 h (+0.91) | **No; the run broke the 12 h cap** |
| Patches reverted to empty after FAIL | 0 | | 0 | Yes |

"Wrong fixes that break an existing test" counts failing tests whose names do not appear in the
`test_patch`; measured the same way on both runs.

**Kill rule (V2_run2 debrief):**
- Median > 10 calls or > 120 s: no (8 calls, 56 s).
- More than 25% of delegations > 10 calls: no (14%).
- p90 > 180 s: no (93 s).
- More than 2 empty or overflowing delegations: 1 empty and 1 untagged; **6 if the 5 clock
  cut-offs count**.

The verifier was *bounded*; the rule built to catch a wandering sub-agent mostly did not fire.

**Adopt rule:** the regression and import targets were missed, time was missed, net −1.
**Not adopted.**

| V2_run3 change | Observed | Verdict |
| --- | --- | --- |
| `code_verifier_agent` after the patch | 26 = 26 resolves on the tasks it touched; PASS 66% vs 60% base, FAIL 50%; ~1 h per run | **Remove.** No signal, real cost |
| REQUIREMENTS list + `/tmp/repro.py` | Repro passes on the patch 59/59; wrong fixes still 4 vs 12 lines | Remove; it only feeds the verifier |
| Intent comments | 20% of added lines; one broke a string template; edit rejections up | Remove |
| PASS → submit immediately | Followed 48/51; cost `rich_3676` | Gone with the verifier |
| `get_status` tied to an action | 62/84 tasks (Run4: 32/87) | **Keep the idea.** Carry it to V1 |
| `/tmp/repro.py` through `run_command` | `write_blocked` 3 → 2 | Neutral |

## Bottom line

1. **The verifier did not change a single outcome it touched.** The 43 solvable tasks that called
   it resolve 26 times, exactly as in Run4. Overall: 34 vs 35 on 126 tasks, net −1, p = 1.0.
2. **Its verdicts carry almost no information.**
   - PASS resolves 66% against a 60% base rate, and FAIL resolves 50%.
   - The agent's repro passed on 59 of 59 patches.
   - Existing-test failures flag tasks that the hidden tests accept.
   - A second pass by the same model, fed by the first pass's own reading, cannot see the wrong
     fix in the right file.
3. **A late sub-agent only reaches the easy half.** 21 of 25 solvable clock-outs never got to
   verification. The failures are upstream of it: exploring too long, editing too late.
4. **It cost ~0.9 h on 126 tasks and broke the 12-hour cap** (~12.2 h projected for 129). Tasks that
   never called it still paid ~29 s each for the bigger prompt, nudges and repro step.
5. **Both sub-agent placements have now been tested: early (analyzer) and late (verifier).**
   Neither moved the score, and both cost time the 7-minute / 12-hour budget does not have.
6. **One finding transfers:** tying `get_status` to an action doubled its use (32 → 62 tasks).

---

## Next steps

### 1. Decisions this run settles

| Decision | Evidence | Applies to |
| --- | --- | --- |
| **Do not submit `vanilla_run3` to the LB.** | Did not finish locally; ~12.2 h projected for 129 tasks | Now |
| **Close the V2 sub-agent line under the current budget.** | Early analyzer ±0 (V2_run1), −4 (V2_run2); late verifier ±0 on touched tasks, +0.9 h | All runs until the time budget changes |
| **`0.17_run4` stays the base**, at 11.29 h for 129 tasks | Every V1 and V2 variant since Run3 sits within ±4 of it | All runs |
| **Any new change must be time-neutral against Run4** (≤ 11.3 h, ≤ 5.3 min per task) | Run3 11.74 h, V2_run3 projected 12.2 h; the cap is ~0.7 h above Run4 | All runs |
| **No more verification process in the prompt** (repro templates, requirements lists, verdicts) | The agent's repro confirms its own reading 59/59 | V1 prompts |
| **Drop intent comments** | No benefit; one string-template break | V1 prompts |

### 2. Experiment queue (129 tasks, 7 minutes, 60 / 80 / 300 s, parent `0.17_run4`)

| Order | Run | Single change | Why | Target |
| --- | --- | --- | --- | --- |
| 1 | **LB replicate** | none: resubmit `submission_0.17.zip` (sha256 `a647907b…51bc0d7`) | Still open from the Run4 debrief: measures LB noise | Scores ≤ 0.14 → the 0.17 was luck |
| 2 | **`0.17_run5`: action-anchored clock** | `prompts/system.md`: call `get_status` right after the first edit and before every repro or test run; keep the < 120 s stop rule | The one V2_run3 finding that transfers (32 → 62 tasks). In Run4 all 9 sub-120 s readings submitted, but 26 of 27 clock-outs never looked | Solvable clock-outs ≤ 20 (Run4 27); eval ≤ 11.3 h; net flips ≥ −4 |
| 3 | `0.17_run6`: fallback-only edits | `agent.yaml`: drop `edit_file` from `tools` | `edit_file` rejections are 16–20% of its calls in both runs; the fallback fails safely | `edit_file`-type rejections → 0; no rise in import errors |
| 4 | Thinking 2048 | `configs/sampling.yaml` | Only if the LB replicate keeps 0.17; otherwise skip | Time first: must stay ≤ 11.3 h |

- **Exploration is the target, not verification.** Clock-outs and never-edit tasks are upstream
  of any verifier:
  - 25 of 84 solvable here, 27 of 87 in Run4;
  - clock-outs spend 72% of calls exploring, with a median first edit at call 23–28.
  - Run 2 attacks this with the one mechanism shown to change behaviour.
- **The wrong fix in the right file (17–19 tasks) is still untouched** by any prompt or sub-agent.
  As the Run3 debrief said, the next lever is outside the prompt text: a skill or a LoRA adapter.
  It needs its own experiment family and its own time budget.
- **If a sub-agent is ever revisited,** it must *replace* main-agent work, not add a step, and
  pass a pre-registered time gate (≤ +0.2 h per 129 tasks) before any score is read. It must also
  get evidence the main agent does not already have, for example an independent reading of the
  issue that never sees the agent's REQUIREMENTS or repro.
- **Analysis housekeeping:** set the notebook's `PARENT` to the real parent before saving outputs
  (this run's notebook compares against `0.17_run3`). Record the eval end state (tasks finished,
  hours) in the run table whenever a run hits the cap.
