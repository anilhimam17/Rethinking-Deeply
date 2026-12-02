# Submit Run4 at six minutes, pick by hand

**Decision for the last leaderboard (LB) submission today, Wed 2 Dec 2026:** submit the `0.17_run4` bundle cut to a **6-minute cap**. Keep everything else the same: Run4 prompt, temperature 0.2, thinking 1024, 60 calls, 80 turns, 300 s per command. Change only the prompt's budget line to say "6-minute" and "about 30 calls". **Final picks: select `0.17_run1` (the 0.17-scoring submission, not its 0.12 resubmission V1_run5) and `0.15_run1` by hand now.** Swap the new run in for `0.15_run1` only if it finishes before the deadline with a public score of **0.16 or more**. Reason for the bundle: it has the most time margin of any candidate on full 129-task evidence. It projects **10.71 local hours** and survives an LB slowdown of **1.12×** (about 1.10× once startup is counted). The cost is at most **2 of 35 local resolves**, far below LB noise. Reason for the picks: every finished V1 bundle is worth about **0.14 expected private**, the 0.17 is mostly luck, and the real gain (**+0.01 to +0.02**) comes from having pick 2 filled at all. The last submission itself moves expected score by about ±0.002 whichever bundle it is. Run8 (temperature 1.0, thinking 2048) is rejected: **21/30 vs Run4 22/30**, 7–10% slower, and it projects **12.1–12.4 h** at 7 minutes, over the 12 h cap. The two LB failures came from too little time margin, not from bundle bugs. Run4 at 8 minutes had none. Run4 at 7 minutes had 6%, and LB wall time swings by at least 8% between submissions.

| Setting | Last submission (recommended) | Alternative |
|---|---|---|
| Base | `submission_logs/submission_0.17_run4` | `submission_logs/submission_0.17_run1` |
| `max_time_minutes` | **6** | 6 |
| Budget line | "60 tool calls and a strict **6-minute** wall clock … plan for about **30 calls**" (line 5 of `prompts/system.md`) | Change "stops at 8 minutes" to "stops at 6 minutes" (line 4) |
| Temperature / thinking | 0.2 / 1024 | 0.2 / 2048 |
| Calls / turns / per-command | 60 / 80 / 300 s | 50 / 75 / 300 s |
| Projected local-129 time; tolerated slowdown | 10.71 h; 1.12× | 10.89 h; 1.10× |
| Why not the other | — | Timing rests on 75 tasks, not 129, and the prompt edit has never been run |

## Run8 tied history and cost 10% more time

Run8 changed **two variables against Run4, not one**: temperature 0.2 → 1.0 **and** thinking budget 1024 → 2048 ([sampling.yaml](../submission_logs/submission_0.17_run8/configs/sampling.yaml)). The traces show the 2048 cap was enforced. Max thought reached 2,096 tokens, 16 calls cut off in the 1900–2200 band, and thoughts that are cut off cluster at the new cap ([run8 debrief](../research_notes/Run8%20debrief%20and%20final%20bundle/run8_debrief.md)). So the effects of temperature and thinking budget cannot be separated. Against Run7 it differs on three knobs, since Run7 also ran at 8 minutes.

On the 30-task set, Run8 resolved **21/30**. That is exactly the history expectation (21.09 ± 1.82), a tie with Run7, and **−1 net vs Run4 (+3/−4, McNemar p = 1.0)**. All 11 always-solved tasks held. Two independent runs of one config are expected to disagree on 6.65 tasks, and Run8 vs Run4 disagree on 7. Run8 vs Run7 is +3/−3, and Run8's three losses there are exactly Run7's three gains. Both higher-temperature runs lost the same four Run4 rich resolves. That suggests Run4's 22 was a slightly lucky draw, not that temperature hurts ([run8 debrief](../research_notes/Run8%20debrief%20and%20final%20bundle/run8_debrief.md)).

| 30 tasks | Run4 (0.2, 1024, 7 min) | Run7 (0.7, 1024, 8 min) | Run8 (1.0, 2048, 7 min) |
|---|---|---|---|
| Resolved | 22 | 21 | **21** |
| Flips vs Run4 (gained/lost) | — | +3/−4 | +3/−4 (vs Run7: +3/−3) |
| Total solve / agent time | 2.628 / 2.476 h | 2.695 / 2.471 h | **2.812 / 2.735 h** |
| Clock cut-offs (session timeout + cut off with no submit) | 8 (5+3) | 6 (4+2) | **11 (6+5)** |
| Output tokens, sum (mean per task) | 261,586 (8,720) | 264,072 (8,802) | **288,325 (9,611)** |
| Calls with thought at the cap | 5.3% | 6.9% | 1.7% (16/937, at 2048) |
| Tool misuse, per-task mean | 2.12% | 1.66% | 1.72% |
| Misused `edit_file` calls (malformed args) | 5/27 (3) | 6/27 (6) | **9/30 (7)** |

The time cost is consistent across views. Solve time is **+7%** (ratio 1.070), agent time **+10%** (1.104), and output tokens **+10.2%**, all at an unchanged ~33 s per 1k output tokens. Extra thought tokens above 1024 explain about 14 s of the +31 s per task. All 5 of Run8's cut-offs with no submit were resolves scored from the working tree. The agent kept working after a correct edit until the clock killed it: time spent on tasks already won. Format health held up at temperature 1.0. Misuse was 1.72%, under the 2.1% gate, and there were no degenerate 8k-token outputs and no language drift. Malformed `edit_file` calls rose to 30%, and chat-template marker leaks doubled to 8. Neither cost a task ([run8 debrief](../research_notes/Run8%20debrief%20and%20final%20bundle/run8_debrief.md)).

The flips do not point to a cause. The gains (fastapi_14419, rich_3480, rich_4075; history rates 0.20–0.60) are early, minimal edits made at 126–289 s. That is consistent with sampling luck. The four losses vs Run4 split two ways. Two were over-broad or partial edits that broke hidden tests: rich_3278 deleted a needed skip branch, and rich_3676 stored notes as a string and missed gold's second file. Two were clock losses: rich_3506 never edited, with 4 of its 17 calls capped at ~2048 hand-tracing `split_cells`, and rich_3772 rewrote a good edit at 337 s. Of the losses vs Run7, rich_3521 repeats the long-think, no-edit pattern, fastapi_14616 ran out of time mid-verify, and rich_4079 edited the wrong file. The extra thinking budget turned into time, not resolves. Against the Run7 decision rule, Run8 passes on always-solved tasks and misuse, but fails on mean solve time (+22 s) and net flips (−1 vs ≥ +3 needed).

### The analyzer agrees with the raw data, but five cells mislead

The notebook ran with `EXPERIMENT = "0.17_run8"` and `PARENT = "0.17_run4"`. Its headline numbers match the parquet exactly: 21/30, 2.81 h, median agent time 386.9 s, 6 session timeouts, and +3/−4 at p = 1.000 ([run8 debrief](../research_notes/Run8%20debrief%20and%20final%20bundle/run8_debrief.md)). Five items for the analyzer fix backlog:

| Cell | Problem | Fix |
|---|---|---|
| 2 | The comment says the parent "changed a single variable", but cell 32 shows two knobs changed | Assert or warn when `config_diff` has more than one knob |
| 5, 9 | `submitted_rate` 0.633 and the termination crosstab count 5 resolved working-tree cut-offs as `ended_no_submit` | Split cut-offs into resolved and unresolved |
| 34 | Run4's rich_3480 shows `submitted` while its hidden-test run hit exit 124 | Label exit-124 hangs |
| 37 | Says "the 75 tasks they all share", but the intersection is **n = 9**, where Run8 8/9 vs Run4 7/9 looks flattering | Print n and refuse below a threshold |
| 38, 40 | `env` is computed from Run8's 30-task frame. That gives "env-broken: 0", counts the 42 env-broken tasks as "never solved", and leaves "never solved" empty | Compute `env` on the 129-task set |

Two cells are minor: cell 36 mixes 30-, 75- and 129-task runs in one table, and cell 42's `read_file: nan` is cosmetic.

## Both LB failures were margin failures

The 12 h cap covers the whole submission. Local `solve_time` already includes container setup and the hidden-test run. It does not include vLLM start or model load, which the repo has never measured ([margins note](../research_notes/Run8%20debrief%20and%20final%20bundle/lb_timeout_and_margins.md)). **V1_run6** was Run4 at 8 minutes, projected at 12.0–12.2 local hours. It had no headroom at all, and its "error" fits a timeout, though the error type was never recorded. **V1_run9** was the exact Run4 7-minute zip at 11.29 local hours, with 0.71 h (6%) of nominal margin. It timed out, even though the identical zip had finished once before at 0.13.

The LB record only adds up if the ratio of LB to local wall time varies by **at least ~8%** between submissions. Call that ratio f. `0.15_run1` finished despite projecting 12.20 local hours, which needs f ≤ 0.98. V1_run9 timed out at 11.29 h, which needs f ≥ 1.063. Agent randomness explains only about 0.2 h (≈2%) of run-to-run spread on 129 tasks. The rest is LB-side: node speed, container I/O, or contention near the deadline. That cause is inferred, not observed. This also means `0.17_run1`'s two 7-minute finishes say little about its speed. Its 7-minute projection, 11.68 h, is slower than the Run4 bundle that timed out. It got favourable runs. The selection note treats those finishes as the best finishing record. The margin data is the more conservative evidence, so this report goes with it. The hidden task count is unknown, so every projection below is in "local-129 equivalents". The more conservative of the ratio-scaled and naive figures is used throughout.

| Candidate | Local-129 projection | Tolerated slowdown, no startup / startup 0.25 h | Survives 1.063× (V1_run9)? | Local resolve cost vs its own 7-min run |
|---|---|---|---|---|
| Run4 prompt @ 5 min | 9.60 h | 1.25× / 1.22× | Yes | up to −9/129 (−7.0 pp) |
| **Run4 prompt @ 6 min** | **10.71 h** | **1.12× / 1.10×** | Yes | up to −2/129 (−1.6 pp) |
| `0.17_run1` @ 6 min | 10.89 h (75-task basis) | 1.10× / 1.08× | Yes | 0/22 |
| Run8 config @ 6 min | 11.10 h (±~0.8 h, 30 tasks) | 1.08× / 1.06× | Barely | 20/30, same as Run4@6 |
| Run4 @ 7 (V1_run9 zip) | 11.29 h (actual) | 1.06× / 1.04× | **Timed out** | — |
| `0.17_run1` as-is, 7 min | 11.68 h | 1.03× / 1.01× | No | — |
| `0.15_run1` as-is, 7 min | 12.20 h | 0.98× / 0.96× | No | — |

(pp = percentage points.) Sources: the [margins note](../research_notes/Run8%20debrief%20and%20final%20bundle/lb_timeout_and_margins.md). The startup column is my arithmetic: 11.75 h divided by the projection. Shorter-cap numbers are truncations of real runs, and no 5- or 6-minute run exists. Truncation is an upper bound on time once the budget line is updated, because an agent told "6 minutes" should submit earlier. The 6-minute resolve loss is far inside LB noise (≥ 0.05). The 5-minute loss is not.

## Every V1 bundle is worth about 0.14

Locally the candidates are indistinguishable. `0.17_run1` and `0.17_run4` resolve **the same 22 of 42 solvable tasks with 0 flips**. Every McNemar test between finished V1 bundles has p ≥ 0.6 ([selection note](../research_notes/Run8%20debrief%20and%20final%20bundle/selection_and_expected_score.md)). On the LB, the five V1 public scores (0.17, 0.12, 0.15, 0.13, 0.13) average **0.140 with SD 0.020** (SD = standard deviation). The identical `0.17_run1` zip scored 0.17 and then 0.12, which implies a per-submission noise SD of about 0.044. The spread between configs is smaller than that noise, so shrinkage puts every bundle at the pooled **≈0.14 expected private**. The 0.17 is mostly luck. A Monte Carlo of max(pick 1, pick 2) with all bundles at 0.14 shows that filling the second pick adds **+0.011 to +0.023** when public and private scores are independent. If a shared run effect links them (ρ = 0.3), it adds +0.007 to +0.012. Which finished bundle fills pick 2 changes that by under 0.005.

The two notes agree on the stakes and disagree on the bundle. The selection note ranks a `0.17_run1`-style config at a shorter cap first. The timing note ranks Run4 at 6 minutes first. Both agree the last submission moves expected score by at most about ±0.002. So the tiebreaker is the chance it finishes and can be swapped in, and that favours Run4@6. It has the higher tolerated slowdown (1.12× vs 1.10×) on 129 real tasks rather than 75, and it does not depend on `0.17_run1`'s favourable LB draws. Its downside, a mean resolve rate at most ~0.015 lower, is the more conservative of the two notes' figures (the selection note assumed ~0.01). It is still invisible against 0.044 noise. Pick `0.17_run1`@6 instead if you would rather keep its zero local resolve loss and accept thinner timing evidence.

## Leaving pick 2 open is an untested bet

Kaggle's auto-fill behaviour could not be confirmed from a primary source. Rules snippets say Kaggle picks the best public submissions when a team selects *none*. One practitioner reports that any empty slot is filled per slot with the best unselected submission ([Encinas](https://alanscottencinas.com/kaggle-final-submission-selection/)). Whether a single empty slot gets filled when one is selected is unverified ([selection note](../research_notes/Run8%20debrief%20and%20final%20bundle/selection_and_expected_score.md)). If it does not, the team is scored on pick 1 alone and gives up the +0.01–0.02. Selecting both picks by hand matches the best case of auto-fill and removes the risk. Errored or timed-out submissions have no score and presumably cannot be selected. A submission still running at the deadline may not be selectable either. So a 6-minute run, about 10.7 h plus startup and up to ~11.8 h at a 1.10× slowdown, must be **submitted as early as possible today**. One more unknown: if the private score comes from a rerun of the selected bundles rather than the same run as the public score, the two 7-minute picks carry their own timeout risk. In that case a finished Run4@6 is the safest pick 2 even at a public score of 0.15.

## Conclusion

The endgame now turns on wall time, not skill. Ten local runs could not separate any V1 configs, and two of the last three LB submissions died on the clock. The lesson for the analyzer is that one-replicate runs need n and resolved cut-offs printed next to every headline. The lesson for the bundle is that a cap tuned to 94% of the limit is not a margin when the platform itself varies by 8%.

| When | Action |
|---|---|
| Wed 2 Dec, now | Confirm the exact deadline (UTC) on the competition page. Select `0.17_run1` (0.17) and `0.15_run1` (0.15) and confirm both show as selected. |
| Wed 2 Dec, within the hour | Copy `submission_0.17_run4`. Set `max_time_minutes: 6`. Edit line 5 to "6-minute … about 30 calls". Leave temperature 0.2, thinking 1024 and 60/80/300 unchanged. Validate, zip and submit as V1_run10. Skip it if fewer than ~12 h remain before the deadline. Log it in `progress/experiment_runs.md`. |
| Thu 3 Dec, when V1_run10 finishes | If public ≥ 0.16, swap it in for `0.15_run1`. If it is lower, errored or still pending, leave the picks. |
| Thu 3 Dec, before deadline | Re-check both selections on the Submissions page. Submit nothing else. |
