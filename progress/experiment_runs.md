# Experiment Runs
This document irons out high-level parameter and changes that were made to each of the experiments.


## V1 Experiment Runs (No Sub-Agents, No Adapters, No Skills):
| Experiment Name | No of Tasks | Changes Made | LB Submission | Local Score |
| --- | --- | --- | --- | --- |
| traces_0.15_run1 | 75 | <ul><li>Novel Prompt (baseline + Claude Mod)</li><li>Thinking: 4096</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | 0.15 | 0.267 (20/75) |
| traces_0.17_run1 | 75 | <ul><li>Novel Prompt (baseline + Gemini Mod)</li><li>Thinking: 2048</li><li>Max Output: 8192</li><li>Max Time: 7 on the LB zip; the local traces ran 8 (config edited after the local run)</li></ul> | 0.17 | 0.2933 (22/75) |
| traces_0.17_run2 | 129 | <ul><li>Same Prompt as Run1</li><li>Thinking: 1024</li><li>Max Output: 16384</li><li>Max Time: 7</li></ul> | Na | 0.264 (34/129); 0.391 solvable |
| traces_0.17_run3 | 129 | <ul><li>Novel Prompt (Run1 + Claude Mod)</li> <li>Thinking: 1024</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | 0.13 | 0.279 (36/129); 0.414 solvable |
| traces_0.17_run4 | 129 | <ul><li>Run C prompt from the Run3 debrief (the only change vs Run3)</li><li>Thinking: 1024</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | 0.13 | 0.271 (35/129); 0.402 solvable |
| V1_run5 | LB only | <ul><li>Identical re-submission of the `0.17_run1` zip (noise check)</li></ul> | 0.12 | Na (LB only): same zip scored 0.17 before, so LB noise on an identical bundle is ≥ 0.05 |

## V2 Experiment Runs inc. Sub-Agents (No Adapters, No Skills):
| Experiment Name | No of Tasks | Changes Made | LB Submission | Local Score |
| --- | --- | --- | --- | --- |
| trace_vanilla_run1 | 75 | <ul><li>Novel Prompt (baseline from V1_0.17_run1) for System and Analyzer</li><li>Thinking: 2048</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | Na | 0.293 (22/75); 0.524 solvable |
| trace_vanilla_run2 | 75 | <ul><li>Novel Prompt (mod of V1 with full re-write for System and Analyzer with Pydantic, FastAPI and grep primer)</li><li>Thinking: 2048</li><li>Max Output: 12288</li><li>Max Time: 7</li></ul> | 0.12 | 0.240 (18/75); 0.429 solvable |
| trace_vanilla_run3 | 129 | <ul><li>Parent: V1 `0.17_run4` (Run C prompt + config); analyzer dropped</li><li>Adds `code_verifier_agent` (`run_command` only, temperature 0.1 for more deterministic verdicts vs 0.2 on the main agent, thinking 1024, max output 4096), called once after the patch; it gets the problem statement and judges the whole patch (repro, imports, existing tests, intent comments read for their meaning, not matched line by line); PASS → submit, FAIL → one ≤ 4-call revision → submit</li><li>Main agent writes a one-line intent comment above every changed block (second variable)</li><li>Thinking: 1024</li><li>Max Output: 8192</li><li>Max Time: 7 (60 calls / 80 turns)</li></ul> | Na (not submitted: ~12.2 h projected for 129) | 0.270 (34/126); 0.405 solvable; **eval hit the 12 h cap at 126/129 (11.90 h)** |

---

## V3 Experiment Runs inc. LoRA Adapters (No Sub-Agents, No Skills):
| Experiment Name | No of Tasks | Changes Made | LB Submission | Local Score |
| --- | --- | --- | --- | --- |
| trace_v3_run1_lora16 | 87 (solvable only) | <ul><li>Parent: V1 `0.17_run4` (Run C prompt + config); the only change is `adapter: main_lora`</li><li>Lora_1: rejection-sampling SFT, r16, QAT-base QLoRA, epoch 2 (held-out loss 0.0995)</li><li>Thinking: 1024</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | Na (projected ~12.7 h for 129 tasks: over the cap) | 0.379 (33/87) vs Run4 0.402 (35/87) on the same tasks; +4 / −6, p = 0.75; 13% slower |

---

## Endgame Run Plan (29 Nov – 3 Dec)

Updated 2 Dec. Every local variant of the `0.17_run4` bundle tested in the endgame (stall rule,
temperature 0.7, temperature 1.0 + thinking 2048) tied or lost to it within noise and cost time. The LB
then showed that time, not prompt, is the binding constraint: Run4 at 8 min errored (V1_run6) and the
exact Run4 7-minute bundle, which scored 0.13 before, hit the notebook timeout (V1_run9). LB wall time
therefore varies by at least ~8% between submissions, and 7 min (11.29 h local, ~6% headroom) is no
longer safe. The last submission cuts the cap to 6 min.

Tested and dropped:
- **Stall rule** (`0.17_run5`): never fired (0 `get_status` calls before a first edit), +25.8% solve
  time, 14/30 vs Run4 14/30. Projects 13.4 h at 8 min: over the cap.
- **Temperature 0.7** (`0.17_run7`, V1_run7): 21/30 vs Run4 22/30, behaviour flat, flips are noise.
- **Temperature 1.0 + thinking 2048** (`0.17_run8`, V1_run8): 21/30 vs Run4 22/30, +7–10% time.
- **Longer caps** (8, 9, 10 min): 8 min errored on the LB; 9 and 10 min dropped untested.
- Earlier: intent comments (no measured benefit, costs tokens), thinking 2048 (same resolved set as
  1024 on 42 shared tasks, costs time on L4), LoRA (13% slower, no behaviour gain).

### Local runs (Kaggle, ~25 quota-h ≈ 12.5 wall-h)
| Experiment Name | No of Tasks | Changes Made | Question it answers | Status |
| --- | --- | --- | --- | --- |
| trace_0.17_run5 | 30 (stratified solvable set, `analysis_logs/stall10_task_ids.txt`: 16 sometimes solved, 9 never solved but clock-bound, 5 always solved; partial-files failures 1% of their history) | <ul><li>Parent: `0.17_run4`; bundle `submission_logs/submission_0.17_run5`</li><li>Max Time: 10 (budget line: "10-minute", "about 50 calls")</li><li>Stall rule: until the first source edit, `get_status()` every 5 calls and at most one reproduction script; under 300 s left with no edit, best-guess fix within 2 calls, one check, submit; repeated reads or searches count as stalling</li><li>Late milestones scaled to the longer clock: verify Calls 15–29, submit Call 30+, stop exploring at Call 40 (was 23 / 24 / 30); edit-by-Call-14 unchanged</li><li>Thinking: 1024; Max Output: 8192</li></ul> | Does stall rule + 10 min beat `0.17_run4` on the same 30 tasks (Run4: 14/30; history expects 12.6)? Gains on the never-solved group come only from the change; losses on the always-solved group mean the stall rule cuts working tasks. Two variables at once by design: it measures the combination headed for the LB | Done: 14/30 (Run4 14/30; +3 / −3, p = 1.0); stall rule never fired (0 `get_status` calls before a first edit); +25.8% solve time. Notes: `research_notes/Run5 stall rule trace review/` |
| trace_0.17_run7 (V1_run7, local only) | 30 (`analysis_logs/temp07_task_ids.txt`: 19 sometimes solved = all of them except fastapi_14851, which resolves with an empty patch, and rich_4070, which is mostly partial files; 11 always solved, the slowest, incl. the 5 from Run5; rich 15, fastapi 14, requests 1; no never-solved) | <ul><li>Parent: `V1_run6` bundle (`0.17_run4` prompt at Max Time 8); bundle `submission_logs/submission_0.17_run7`</li><li>Only change: temperature 0.2 → 0.7 (top_k 64, top_p 0.95 unchanged)</li><li>No stall rule</li><li>Thinking: 1024; Max Output: 8192</li></ul> | Does temperature 0.7 help or add chaos? Reject if it loses an always-solved task, raises the tool misuse rate above 2.1%, or raises mean solve time (8 min has no wall-time headroom). Adopt only at +3 net or better at the same time cost. Baseline `0.17_run4` mixes 7 min with 0.2: Run4 22/30 on this set (2.63 h), history expects 21.1 | **Rejected.** 21/30 vs Run4 22/30 (+3 / −4, net −1, p = 1.0; history expects 21.1). Always-solved 11/11 and tool misuse 1.66% (pass); mean solve time +8 s and net −1 vs +3 needed (fail). Agent time, tokens, turns, compactions flat; 6 of 7 flips are first-hypothesis variation on thin rich issues, i.e. noise. Report: `reports/Run7 temperature trace review.md` |
| trace_0.17_run8 (V1_run8, local only) | 30 (same set as Run7, `analysis_logs/temp07_task_ids.txt`) | <ul><li>Parent: `0.17_run4` (Max Time 7); bundle `submission_logs/submission_0.17_run8`</li><li>Temperature 0.2 → 1.0 **and** thinking 1024 → 2048 (two changes; the traces confirm 2048 was in force)</li><li>Max Output: 8192; 60 calls / 80 turns</li></ul> | Does a high temperature (with a larger thinking budget) beat Run4? | **Rejected.** 21/30 vs Run4 22/30 (+3 / −4, p = 1.0; ties Run7 21/30, +3 / −3). Solve time +7%, agent time +10%, output tokens +10%, clock cut-offs 11 vs 8; projects 12.1–12.4 h at 7 min (over the cap). Tool misuse 1.72%; malformed `edit_file` 9/30. Report: `reports/Run8 debrief and final bundle.md` |

### LB submissions
| Experiment Name | Date | Bundle | Purpose | Status |
| --- | --- | --- | --- | --- |
| V1_run6 | Sun 29 Nov | `0.17_run4` + Max Time 8 (budget line "8-minute", "about 40 calls"); `submission_logs/submission_V1_run6` | Does 8 min finish under the cap? | **Error** (projected 12.0–12.2 h: no headroom) |
| V1_run9 | After V1_run6 | Exact re-submission of the `0.17_run4` bundle (Max Time 7) | A second 7-minute finish | **Notebook timeout** (earlier 0.13 with the same zip; 11.29 h local) |
| V1_run10 | Wed 2 Dec (submit immediately) | `0.17_run4` at Max Time 7 with the call plan cut from 35 to 30: budget line "about 30 calls"; edit by Call 12 (was 14); `get_status` after Calls 12 and 22 (was 15 / 25); locate 1–7, edit 8–12, verify 13–20, submit 21+ (was 1–8 / 9–14 / 15–23 / 24+); stop exploring at Call 26 (was 30); TIME STOP < 120 s unchanged. Temperature 0.2, thinking 1024, 60 calls / 80 turns / 300 s. `submission_logs/submission_V1_run10`, zip `submission_zips/V1_run10.zip` | Last submission. Keeps 7 min (a 6-minute cap was rejected as too costly in resolves) and shortens tasks through the call plan instead: Run5 showed the call plan moves time (35 → 50 calls gave +25.8% solve time). Untested locally; the same 7-minute cap timed out once (V1_run9) | Bundle built; audit clean |

Rejected alternative: the Run4 prompt at Max Time 6 (projects 10.71 h, survives a 1.12× LB slowdown, costs
up to 2 of 35 local resolves).

### Final picks (select both by hand)
1. `0.17_run1`: the submission that scored **0.17** (not its 0.12 re-submission V1_run5).
2. `0.15_run1` (0.15). When V1_run10 finishes, swap it in only if its public score is **≥ 0.16**.

Do not leave pick 2 empty: auto-filling one empty slot is unconfirmed, and a second pick is worth
about +0.01 to +0.02 in expected final score. A submission still running at the deadline may not be
selectable, so V1_run10 goes in as early as possible (up to ~11.3 h plus server start). Every V1 bundle is
worth about 0.14 on the private board (five public scores average 0.140, SD 0.020; the same zip scored
0.17 and 0.12), so pick by "finished", not by small LB gaps.

### Final result (finalized private LB)
- Picks actually selected: `0.17_run1` (public 0.17) and `0.15_run1` (public 0.15). V1_run10 had not finished
  by the deadline, and an incomplete run cannot be selected, so it never reached the private LB.
- `0.17_run1` scored **0.17 private** (10/58), the same as its public score. `0.15_run1` scored **0.13 private**
  (0.15 public). The 0.17 pick set the final rank.
- **Final: 698th of 7,142 teams, Competition Bronze Medalist** (Kaggle certificate, awarded 2 Dec 2026).
  Verification removed 96 teams and moved us up 15 places.
- Provisional board before verification: 713th of 7,238; the bronze cutoff was rank 723 (top 10%), inside the
  979-team tie at 0.17 (ranks 306–1,284, ordered by submission time).
- See `reports/Gemma 4 agent winner analysis.md` for context (1st place used a grader exploit; ranks 2–1,284 span 3 tasks).
