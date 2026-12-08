# Temperature 0.7 reshuffles tasks, gains nothing

**Verdict: reject temperature 0.7 and keep 0.2 for both final picks.** Local run 0.17_run7 (the 0.17_run4 prompt at an 8-minute cap with "about 40 calls", temperature (T) 0.2 → 0.7, thinking 1024) resolved **21/30 (0.700)** on the 30 tasks in `analysis_logs/temp07_task_ids.txt`, against **22/30 (0.733)** for 0.17_run4 on the same tasks: **3 gained, 4 lost, net −1**, exact McNemar test (a test on the discordant task pairs only) p = 1.0 ([outcomes][o]). The 0.700 equals the history expectation of **21.1/30** (Poisson-binomial SD, standard deviation, 1.8), and 7 discordant tasks is what two runs of the *same* config produce (expected 6.6; historical pairs 6–9) ([outcomes][o]). The user's facts are right (no always-solved task lost; all 5 no-patches on sometimes-solved tasks) but the conclusion is wrong: **2 of those 5 no-patches (rich_3278, rich_3506) and 2 other failures (rich_3676, rich_3772) were Run4 resolves**, and they outnumber the 3 gains. On the pre-registered rule, T 0.7 passes the always-solved and tool-misuse gates but **fails the solve-time gate (+8.0 s mean) and misses the adoption bar (+3 net) by 4 tasks**. Behaviourally, T 0.7 changed almost nothing in aggregate (agent time, tokens, turns, compactions flat); it changed *which* thin, link-only rich tasks the first hypothesis happens to crack. Every Run4 → Run7 comparison also mixes T with the 7 → 8 minute cap and the prompt's budget line, because the intended one-variable parent (V1_run6 at 8 min, T 0.2) has no local run ([audit][a]). The time risk for the endgame comes from the 8-minute cap (projected **≈12.2 h** for 129 tasks against the 12-hour whole-evaluation cap), not from temperature.

## The claim checks out on facts and fails on arithmetic

The claim has four parts; three are descriptively true and the inference built on them is false. The table puts each part against the data from the notes ([outcomes][o], [audit][a]).

| Part of the claim | Verdict | Numbers |
|---|---|---|
| "The resolve rate was 0.7" | True | 21/30 = 0.700 |
| "…so there was a net gain" | **False** | Run4 scored 22/30 = 0.733 on the identical 30 tasks; paired +3/−4, net **−1**, p = 1.0. History expects 21.09 (0.703), so 0.700 is exactly par |
| "No true (always-solved) solves were lost" | True, but uninformative | 11/11 kept. These 11 tasks are 1.0 in all 9 history runs, so keeping them is the null outcome, not evidence |
| "The no-patches were all on plausible (sometimes-solved) tasks" | True, but those are the only tasks that can move | All 5 no_patch and all 9 failures are sometimes-solved. **Run4 resolved 2 of the 5 no-patches** (rich_3278, rich_3506) **and 2 of the other 4 failures** (rich_3676, rich_3772) |

The sometimes-solved stratum is where every gain and loss is counted, so failing there is not free: Run7 scored **10/19 vs Run4's 11/19** there (history expects 10.09) ([outcomes][o]). By repository, fastapi moved +1/−0 (13/14) and rich −2 net (7/15 vs 9/15, +2/−4); all four losses are rich tasks. Against 0.17_run5 (stall-rule prompt, 10 min, T 0.2) on the 20 shared tasks, all three runs tie at **13/20** (Run7 vs Run5: gained rich_4079, lost fastapi_14419) ([outcomes][o]). The only place 0.700 looks like a gain is notebook cell 36, which prints Run7's 30-task 0.700 beside Run4's 129-task 0.271 — two different task sets ([audit][a]).

## Same effort, different coin flips: Run4 vs Run7 at a glance

Aggregate behaviour barely moved. Run7 spent the same agent time and output tokens per task, used about 2 fewer tool calls, explored slightly longer before its first edit, then edited and verified less. "Clock cut-offs" below counts every session the time cap ended, including resolved tasks the analyzer labels `ended_no_submit`; "tool misuse" uses the pre-registered per-task-mean definition, with the pooled call-weighted rate alongside ([outcomes][o], [mechanism][m], [audit][a]).

| Metric (30 tasks) | Run4 (7 min, T 0.2) | Run7 (8 min, T 0.7) |
|---|---|---|
| Resolved | 22 (0.733) | 21 (0.700) |
| Paired flips | — | +3 / −4, net −1, p = 1.0 |
| Always / sometimes-solved | 11/11, 11/19 | 11/11, 10/19 |
| Clock cut-offs (harness timeout + clock-cut no-submit) | **8** (5 + 3) | **6** (4 + 2) |
| 60-call budget exhausted | 2 | 2 (rich_3777 empty submit, rich_4075) |
| Hidden-test timeouts (exit 124, the `timeout` kill code) | 1 (rich_3480) | 2 (rich_3480, rich_3772) |
| Mean / median solve time | 315.4 s / 361.5 s | 323.4 s / 289.2 s |
| Mean agent time; sum of solve time | 297.2 s; 2.628 h | 296.5 s; 2.695 h |
| Tool misuse, task-mean / pooled | 2.12% / 1.79% | 1.66% / 1.20% |
| Malformed `edit_file` calls | 3 | 6 (3 in rich_3676) |
| Source edits / re-edits | 48 / 19 | 36 / 9 |
| Never edited (shared) | 5 | 5 (only 2 shared) |
| First source edit, median | call 13, 146 s | call 17, 163 s |
| Thinking-cap rate (est. thought ≥ 900 tokens) | 5.4% (failures 7.0%) | 7.3% (failures 11.6%) |
| Output tokens per task | 8,720 | 8,802 |
| Verify calls after first edit; real pytest runs | 105; 3 | 73; 1 |
| Submitted | 22 | 24 |

Three readings matter. First, **the solve-time rise is test-harness overhead, not agent behaviour**: the paired agent-time difference is −0.6 s, and summed harness overhead grew from 547 s to 805 s, mostly rich_3772's ~300 s hidden-test hang ([outcomes][o]). Both exit-124 tasks are task-driven rather than temperature-driven — rich_3772 hangs the tests in 6 of 7 runs and rich_3480 hung in Run4 too ([audit][a]). Second, **the extra thinking at the cap sits entirely on failures** (resolved tasks 4.5% → 4.9%): every capped thought is "Wait…" hand-tracing, a symptom of being lost rather than a cause ([mechanism][m]). Third, **the stall mechanism is unchanged in frequency (5/30 never-edited in each run) but moved to different tasks** — only fastapi_14419 and rich_3063 stall in both — which is the signature of sampling diversity, not of chaos ([mechanism][m]). Tool-call format stayed healthy at 0.7: template leaks (5 vs 6 events), nudges (1 vs 2) and repeated identical calls (46 vs 68) are flat or lower, with malformed `edit_file` the one count pointing the wrong way, on 6 events ([mechanism][m]).

The notes disagree on the pooled misuse denominator: 16/926 = 1.73% and 10/875 = 1.14% when free calls are included, versus 16/892 = 1.79% and 10/836 = 1.20% over billable work calls ([outcomes][o], [mechanism][m]). This report uses the higher (work-call) figures; neither changes the gate result.

## Six of seven flips are first-hypothesis lotteries

Five of the seven flipped tasks are rich tasks with thin, link-only issues, where the first hypothesis decides the outcome. Only one gain provably needed the eighth minute ([mechanism][m], [audit][a]).

| Task | Flip | What changed in the trace | Needed minute 8? |
|---|---|---|---|
| fastapi_14616 | Gained | Run4 probed `field_annotation_is_sequence`, got `False`, and looped (17 python runs, no edit). Run7 printed `field_info.metadata`, found the `Json` marker, and patched `_compat/v2.py` (an equivalent fix one call site from gold) at 155 s | No |
| rich_4079 | Gained | Run7 opened `rich/markdown.py` at step 16; Run4 got there at ~step 37 after losing 5 calls to glued `read_file` arguments. Run7's only edit landed at **454 s** | **Yes** |
| rich_3521 | Gained | Run7's single 8,169-token runaway hand-trace found the `pos` overshoot in `_split_cells`; edit at 324 s, then clock-cut without submit | No |
| rich_3772 | Lost | Run7's first repro (via `install()`) did not hang, so it wrapped `excepthook` in try/except instead of adding Run4's seen-set; hidden tests hung (exit 124). Regression to the mean: this task hangs in 6 of 7 runs | No |
| rich_3506 | Lost | Sibling of rich_3521: 10 capped calls, two false "I think I found it!", no edit, clock-cut. Run4 found the overshoot in its own 8k runaway and edited at 320 s | No |
| rich_3278 | Lost | Scope creep on regex escaping (`cat -A`, ASCII tables, broken scratch regexes), 6 capped calls, no edit. Run4 edited at 300 s; Run7 had more time and still never committed | No |
| rich_3676 | Lost | Run7 never checked that `__notes__` is a list, wrapped it in `safe_str`, put the style in the wrong file, and submitted at 171 s without running tests | No |

The `_split_cells` pair is the clearest picture of what T 0.7 does: each run solved exactly one of the two sibling tasks, each time through an ~8k-token runaway trace ([mechanism][m]). That is useful diversity only when something downstream chooses between branches (multiple attempts or a verifier); in a single-attempt agent it is a coin flip. The two edited losses (rich_3676, rich_3772) submitted with minutes to spare, so the missing step was checking the fix against the issue's stated behaviour, not more time ([mechanism][m]). On always-solved tasks T 0.7 converged to the same patch (8 of 11 diffs identical), so the extra diversity lands mostly where it cannot help ([mechanism][m]).

## The decision rule rejects 0.7 on two of four items

| Pre-registered item | Result | Evidence |
|---|---|---|
| Reject if it loses any always-solved task | Pass | 11/11 kept |
| Reject if tool misuse rises above 2.1% | Pass | 1.66% task-mean (Run4 2.12%); 1.20% pooled |
| Reject if mean solve time rises | **Fail (marginal)** | 315.4 → 323.4 s (+8.0 s, +2.5%); paired SD 139 s, sign test p = 0.36; agent time flat |
| Adopt only at +3 net flips or better at the same time cost | **Fail** | Net −1 (+3/−4) |

Item 3 fails only on one test hang and is within noise, so a lenient reading could wave it through; item 4 cannot be waved through ([outcomes][o]). The confound runs in Run7's favour — it had an extra minute — and it still did not reach parity ([outcomes][o]). This run cannot rule out a small true effect of T 0.7 in either direction; it rules out the large positive effect the adoption bar required.

## The 8-minute cap, not temperature, sets the wall-time risk at ≈12.2 h

Run4's 129 tasks at 7 minutes took **11.29 h** of solve time ([outcomes][o]). Projections for 8 minutes range from **11.57 h** (ratio of solve-time sums on the 30 tasks) through **12.05 h** (mean per-task ratio) and **12.16 h** (cap-based: +60 s for each of the 52 Run4 tasks that ran to ≥ 90% of the 7-minute limit) to **12.59 h** (median per-task ratio); the earlier Run5 review's calibrated figure for the Run4 prompt at 8 minutes was **12.01 h** ([outcomes][o], [Run5 notes][r5]). The 30-task ratio is optimistic because the set is 63% sometimes-solved and excludes the never-solved and env-broken tasks that run to the clock; the cap-based **12.16 h** is the conservative central estimate, i.e. no headroom. Temperature adds nothing measurable (agent-time ratio 0.998), so 8 minutes at T 0.2 and at T 0.7 carry the same risk. For reference, the same Run5 notes project 12.47 h at 9 minutes and 12.86 h at 10 minutes even in their most optimistic calibration ([Run5 notes][r5]). Whether V1_run6 finishes on the leaderboard (LB) is therefore the deciding evidence for 8 minutes; local data cannot settle it.

The value side is thin. Run7's eighth minute converted **one** task (rich_4079) while 6 of 30 sessions still hit the clock, and Run5's 10 minutes went +3/−3 against Run4 on its own 30 tasks ([outcomes][o], [Run5 notes][r5]). On the full task mix that is worth well under 0.01 of resolve rate, five times smaller than the ≥ 0.05 LB noise on an identical bundle, while a cap overrun costs the whole submission.

## Notebook audit: numbers correct, labels and cross-run cells mislead

Every count and mean in `notebooks/experiment_analyzer.ipynb` that was recomputed from the raw parquet and traces matches: resolved 21, patch 25, gold-touching 23, submitted 24, paired flips +3/−4 with p = 1.0, per-repo p = 0.688 for rich, mode shift, error table, compactions and timing ([audit][a]). There are no errors or stale outputs. The problems are definitions and cross-run cells. Analyzer issues found (left unfixed when the project closed):

1. **`_termination` hides clock cut-offs on resolved tasks.** The harness writes the timeout error only on failures, so clock-cut resolves become `ended_no_submit` (Run7: rich_3521, rich_4079; Run4: rich_3676, rich_2725, rich_3067). Headline `session_timeouts 4` should read **6 clock cut-offs** (Run4: 8). Fix: also flag no-submit sessions whose last step is within a few seconds of the cap.
2. **`_termination` checks `submitted` before `budget_exhausted`** and has no turn-budget or test-timeout state: rich_3777 (empty submit after 60/60 calls) and rich_4075 show as plain `submitted`; rich_3480 and rich_3772 (hidden tests exit 124) show as plain `right_file_wrong_fix`. Add `tool_budget` and `test_timeout` states.
3. **`config_diff` misses prompt edits of equal length** because it compares `prompt_chars` only; the 7-minute/35-call → 8-minute/40-call budget line is invisible (cell 32). Diff the prompt text.
4. **Cells 31–34 attribute flips to "temperature"** although the parent differs in cap and budget line; print a warning when `config_diff` has more than one changed key.
5. **Cell 36 (`summary_table`) is not comparable across task sets**: Run7 n = 30 (0.700, 2.69 h) beside Run4 n = 129 (0.271, 11.29 h). Show n and restrict to shared tasks, or mark subsets.
6. **Cell 37's "shared tasks" view is now 9 tasks** (intersection of 11 runs), while markdown cell 35 still says 75; cell 30 says "net change of 2 on 129 tasks" on a 30-task comparison.
7. **Cells 38 and 40 filter by the current run's task list**: cell 38 prints `env-broken: 0` and its "never" column (85) includes the 42 env-broken tasks (only 43 never-solved tasks are solvable); cell 40 is empty by construction on this set. Build masks from the full matrix.
8. **`run_command timeouts 2` are the agent's own `timeout 15` (exit 124)**, not the 300 s harness limit; label them separately.
9. **The `pytest` substring matches repro scripts** (fastapi_9425 in Run4, fastapi_14616 in Run7); count only real test-runner invocations.
10. **Known bug still visible:** `trace()` prints `read_file: nan` (cell 42).
11. **Not reported but needed for the decision rule:** mean solve time, output tokens and seconds per output token; add them to the headline.

## Next steps, 30 Nov – 2 Dec

**Today, Mon 30 Nov.**
1. Mark 0.17_run7 **rejected** in `progress/experiment_runs.md` with the corrected framing: net −1 (+3/−4), 6 clock cut-offs not 4, parent confounded by cap and budget line. Keep T 0.2, thinking 1024, no stall rule.
2. Rewrite the LB rows V1_run7 and V1_run8 and the "Final picks" text, which still name the stall-rule bundle, to the **Run4 prompt at T 0.2**. Every bundle's prompt budget line must match its cap (8 min / about 40 calls; 9 min / about 45; 7 min / about 35; 6 min / about 30).
3. Check V1_run6. **If it is still running, wait** before spending today's slot.
4. **If V1_run6 finished:** submit V1_run7 = Run4 prompt at **9 minutes** as a stress probe only. A 9-minute finish shows the LB set is lighter than the local 129 and de-risks 8 minutes; a 9-minute error tells you little new. Do not treat 9 minutes as a pick candidate (projected ≥ 12.47 h; marginal gain under 0.01).
5. **If V1_run6 errored:** 8 minutes does not fit. Submit the Run4 prompt at 7 minutes in its exact final form if that zip has no LB finish yet; otherwise submit the 6-minute hedge bundle.

**Tue 1 Dec (depends on V1_run6 and V1_run7).**
6. If 8 minutes finished but 9 errored, or 9 was not tried: **resubmit the exact V1_run6 zip** to get a second finish at 8 minutes; a single finish against a 12.16 h projection is thin evidence for the private set. Do not ramp to 10 minutes (12.86 h even in the most optimistic projection).
7. If 9 finished: use the slot to submit the exact 7-minute pick-2 zip if it has not finished on the LB in that exact form.
8. If 8 errored: submit the 6-minute bundle if not done Monday.

**Local compute (≈ 6–7 Kaggle wall-hours left).**
9. **Do not spend them on temperature.** No local result can change a pick: T is settled at 0.2, the cap is settled by LB finishes, a 129-task run (~12 h) does not fit, and a 30-task run detects only effects larger than the 6–9 task noise floor.
10. Spend **about 0.5 h** smoke-testing each newly built bundle (9-minute, 6-minute, any edited budget line) on 2–3 short always-solved tasks, to catch config or prompt errors before they burn a daily LB slot.
11. Optional and lowest priority: the V1_run6 bundle locally on the same 30 tasks (~3 h) would separate T from the eighth minute for the debrief. It is research, not endgame; skip it if the hours have any other use.

**Wed 2 Dec, final picks (submit early).**
12. **Pick 1:** Run4 prompt, T 0.2, thinking 1024, at **8 minutes if V1_run6 finished** (preferably confirmed by a second finish or a 9-minute finish); otherwise 7 minutes.
13. **Pick 2:** the same bundle **one minute shorter** (7 minutes, or 6 if 8 errored). Choose by finish status, not LB score: the gap between our LB scores (0.17 to 0.12) is inside the ≥ 0.05 noise on an identical bundle.
14. Use V1_run9 to resubmit whichever pick has not yet run on the LB in its exact zip.

## Conclusion

Run7 is a clean demonstration of what a single 30-task run can and cannot say: it detects nothing smaller than about ±3 tasks, and on this set any configuration lands near 21 because 11 tasks are fixed and 19 flip on the first hypothesis. Temperature 0.7 does not degrade tool calling or efficiency, but in a single-attempt agent the diversity it adds cancels out; it would only pay off with a selection step (several attempts plus a verifier), which neither the time cap nor the schedule leaves room for before 3 Dec.

The endgame question is therefore no longer "which knob" but "which cap survives the private set". The data says each extra minute is worth less than LB noise while an overrun forfeits the submission, so the asymmetric choice is the Run4 prompt at T 0.2 with the shortest cap that captures most of the value — 8 minutes only if the LB confirms it finishes, with 7 minutes as the hedge.

[o]: ../research_notes/Run7%20temperature%20trace%20review/outcomes_and_timing.md
[m]: ../research_notes/Run7%20temperature%20trace%20review/temperature_mechanism.md
[a]: ../research_notes/Run7%20temperature%20trace%20review/notebook_audit.md
[r5]: ../research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md
