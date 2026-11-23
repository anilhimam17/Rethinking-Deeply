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

## V2 Experiment Runs inc. Sub-Agents (No Adapters, No Skills):
| Experiment Name | No of Tasks | Changes Made | LB Submission | Local Score |
| --- | --- | --- | --- | --- |
| trace_vanilla_run1 | 75 | <ul><li>Novel Prompt (baseline from V1_0.17_run1) for System and Analyzer</li><li>Thinking: 2048</li><li>Max Output: 8192</li><li>Max Time: 7</li></ul> | Na | 0.293 (22/75); 0.524 solvable |
| trace_vanilla_run2 | 75 | <ul><li>Novel Prompt (mod of V1 with full re-write for System and Analyzer with Pydantic, FastAPI and grep primer)</li><li>Thinking: 2048</li><li>Max Output: 12288</li><li>Max Time: 7</li></ul> | 0.12 | 0.240 (18/75); 0.429 solvable |
| trace_vanilla_run3 | 129 | <ul><li>Parent: V1 `0.17_run4` (Run C prompt + config); analyzer dropped</li><li>Adds `code_verifier_agent` (`run_command` only, temperature 0.1 for more deterministic verdicts vs 0.2 on the main agent, thinking 1024, max output 4096), called once after the patch; it gets the problem statement and judges the whole patch (repro, imports, existing tests, intent comments read for their meaning, not matched line by line); PASS → submit, FAIL → one ≤ 4-call revision → submit</li><li>Main agent writes a one-line intent comment above every changed block (second variable)</li><li>Thinking: 1024</li><li>Max Output: 8192</li><li>Max Time: 7 (60 calls / 80 turns)</li></ul> | Na (not submitted: ~12.2 h projected for 129) | 0.270 (34/126); 0.405 solvable; **eval hit the 12 h cap at 126/129 (11.90 h)** |

---
