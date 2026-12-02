# Final submission selection and expected private score (2 Dec 2026)

Scope: which submissions to put in the two final-pick slots, what each is expected to score on the
private LB, and what the one remaining LB submission is worth. Local numbers come from
`experiment_logs/experiment_<name>.parquet` with the analyzer's `env_broken_tasks()` (42 tasks)
excluded. Scripts: `/tmp/selres/a.py` (rates, paired flips, McNemar), `/tmp/selres/b.py` (paired
solve time), `/tmp/selres/c.py` (Monte Carlo of the max-of-two final score).

## Kaggle mechanics: auto-fill of an empty pick, no picks, best-of-two ranking, errored submissions

### Takeaway
I could not retrieve Kaggle's own help pages (kaggle.com pages render empty to the fetcher), so the
auto-fill rule is not confirmed from an official source. Secondary sources agree that Kaggle fills
an empty slot with the best-public-score unselected submission and that the final rank is the best
private score among the final submissions. **Recommendation: explicitly select both picks today**
(0.17_run1 as pick 1, 0.15_run1 as pick 2) and confirm on the Submissions page that both show as
selected. This costs nothing and removes the dependence on an unverified auto-fill rule.

### Cited Findings
- Kaggle's standard competition rules allow up to two Final Submissions, and the Private
  Leaderboard alone decides the final standing ("You may select up to two (2) Final Submissions for
  judging") — [Kaggle rules page, The New Era of Competition, via search snippet](https://www.kaggle.com/competitions/the-new-era-of-competition/rules). The page body did not render when fetched, so this rests on the search snippet.
- If a team selects nothing, the default Kaggle rules wording is that the platform "will
  automatically select those which performed the highest on the public leaderboard, unless otherwise
  communicated in the competition". This was seen in a search snippet of a Kaggle competition rules page, the same source as above, and the page itself did not render.
- One competition's rules define a Final Submission as one "selected by the user, or automatically
  selected by Kaggle in the event not selected by the user" — [ARC Prize 2026 rules, via search snippet](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-3/rules).
- Per-slot auto-fill: a practitioner blog says "any final slot you leave empty gets filled with your
  best-scoring unselected submission" and that this "happens per slot". It adds that the UI still reads
  "2 of 2" while it does so. This is one person's account, and the blog does not say whether the score used is public or private — [Alan Scott Encinas, "Kaggle Final Submission Selection: The Hedge That Failed"](https://alanscottencinas.com/kaggle-final-submission-selection/).
- A Kaggle forum answer (seen only as a search summary) says the auto-picked submission is the best
  by public score "that wasn't already selected" — [ICR competition discussion](https://www.kaggle.com/competitions/icr-identify-age-related-conditions/discussion/431722). The page did not render, so I could not verify the quote.
- No API exists to select finals, so they must be clicked in the web UI — [GitHub issue, claude-code-kaggle-grandmaster #54](https://github.com/TranBaDat2607/claude-code-kaggle-grandmaster/issues/54).
- Another team in this competition recorded the rules as "one submission per day and up to two final submissions",
  and wrote that the final slots "do not require two new uploads if suitable scored submissions already exist" — [Acceleratorer/gemma-4-developer-agent PR #116](https://github.com/Acceleratorer/gemma-4-developer-agent/pull/116).
- Other platforms' defaults are different (Zindi: two best public if none selected; DrivenData: best *private*), so
  the "best public" default is not universal — [DrivenData forum](https://community.drivendata.org/t/which-submission-is-picked-for-the-leaderboard/1836); [Zindi discussion](https://zindi.africa/competitions/barbados-traffic-analysis-challenge/discussions/30351).

### Inferences
- If auto-fill works per slot by best public score, leaving pick 2 empty now would put **0.15_run1
  (0.15)** in slot 2. If the last submission then scores ≥ 0.16 public, it would take the slot instead. If auto-fill only happens when *no* pick is
  made, which is the conservative reading of the rules wording, the team would be scored on pick 1 alone. That costs about
  0.01–0.02 of expected final score (next section).
- With no picks at all, the two best public submissions would be used: 0.17_run1 (0.17) and
  0.15_run1 (0.15). In this case that is the same as the recommended manual pair.
- Errored or timed-out submissions have no score. On Kaggle they normally cannot be selected and
  would not be auto-filled. I found no source for this, so it is an assumption.
- Manual selection of both picks is never worse than auto-fill and guards against the unverified
  rule. Re-check the selection after the last submission finishes, because a pending submission can
  shift the auto-fill.

### Gaps
- Kaggle's official docs (kaggle.com/docs/competitions) and this competition's Rules page could not
  be read by the fetcher, so none of the auto-fill wording is confirmed from a primary source.
- Whether this competition computes the private score in the same run as the public score (one
  12-hour run over all tasks, split into public and private), or reruns selected bundles on a
  private set, is not documented in anything I could read. It matters for timeout risk on the picks
  (see the last section).

## Local evidence: are the candidate configs different?

### Takeaway
No. On shared solvable tasks, every finished candidate is within one or two tasks of the others, and all McNemar tests have
p ≥ 0.6. 0.17_run1 and 0.17_run4 resolve exactly the same 22 of 42 solvable tasks, with 0 flips. Locally
the LB differences (0.17 / 0.15 / 0.13) are noise.

### Cited Findings (all from repo files)
Configs (`submission_logs/submission_<name>/`; all use temperature 0.2 unless noted, top_k 64,
top_p 0.95, max_output 8192, no adapter, no sub-agents):

| Bundle | Prompt | Thinking | Calls / turns | Cap (LB zip) | LB public |
|---|---|---|---|---|---|
| 0.15_run1 | baseline + Claude mod (6.1 kB) | 4096 | 50 / 75 | 7 min | 0.15 |
| 0.17_run1 | baseline + Gemini mod (6.0 kB; text says "stops at 8 minutes") | 2048 | 50 / 75 | 7 min | 0.17, resubmit (V1_run5) 0.12 |
| 0.17_run3 | Run1 + Claude mod (8.5 kB) | 1024 | 60 / 80 | 7 min | 0.13 |
| 0.17_run4 | Run C prompt (8.1 kB) | 1024 | 60 / 80 | 7 min | 0.13; exact resubmit V1_run9 timed out |
| 0.17_run7 | Run4 prompt | 1024, temp 0.7 | 60 / 80 | 8 min | local only |
| 0.17_run8 | Run4 prompt (identical file) | 2048, temp 1.0 | 60 / 80 | 7 min | local only |

Resolve rates (env-broken excluded):
- 75-task runs, 42 solvable: 0.17_run1 22/42 (0.524), 0.15_run1 20/42 (0.476), vanilla_run1 22/42,
  vanilla_run2 18/42. Note that the 0.15_run1 and 0.17_run1 local traces ran at 8 min; their LB zips are 7 min.
- 129-task runs, 87 solvable: 0.17_run3 36/87 (0.414), 0.17_run4 35/87 (0.402), 0.17_run2 34/87.
- On 0.17_run1's 42 solvable ids: 0.17_run3 22, 0.17_run4 22, 0.17_run2 21.

Paired flips on shared solvable tasks:

| Pair | n | A only | B only | McNemar p |
|---|---|---|---|---|
| 0.15_run1 vs 0.17_run1 | 42 | 1 | 3 | 0.63 |
| 0.17_run1 vs 0.17_run4 | 42 | 0 | 0 | 1.00 |
| 0.17_run1 vs 0.17_run3 | 42 | 1 | 1 | 1.00 |
| 0.15_run1 vs 0.17_run4 | 42 | 1 | 3 | 0.63 |
| 0.17_run3 vs 0.17_run4 | 87 | 5 | 4 | 1.00 |
| 0.17_run8 vs 0.17_run4 (Run8 30-task set) | 30 | 3 | 4 | 1.00 |
| 0.17_run8 vs 0.17_run7 | 30 | 3 | 3 | 1.00 |
| 0.17_run7 vs 0.17_run4 | 30 | 3 | 4 | 1.00 |
| 0.17_run8 vs 0.17_run3 | 30 | 1 | 3 | 0.63 |

On the Run8 30-task set (all solvable): 0.17_run3 23, 0.17_run4 22, 0.17_run7 21, 0.17_run8 21,
0.17_run2 20. On the 14 of those tasks that the 75-task runs cover: 0.17_run8 13, 0.17_run1 12,
0.15_run1 11.

Paired mean solve time: 0.17_run8 337 s vs 0.17_run4 315 s (+7%, n=30). 0.17_run3 328 s vs 0.17_run4
315 s (n=129). 0.17_run1 333 s and 0.15_run1 335 s vs 0.17_run4 310 s (n=75), but those two local
runs had an 8-minute cap, so the comparison is biased against them.

### Inferences
- No candidate shows a real local advantage. The largest gap is 2 of 42 tasks (0.15_run1 behind),
  p = 0.63. The best estimate is that all finished V1 bundles have the same true resolve rate.
- Run8 (temperature 1.0, thinking 2048) is no better than Run4 (21 vs 22 of 30) and is about 7% slower per
  task. That is the wrong direction when a 7-minute Run4 has already timed out once on the LB.

### Gaps
- No two local runs of an identical config exist, so pure run-to-run noise is estimated from
  near-identical pairs. Run3 vs Run4 has 9 of 129 discordant tasks, and Run7 vs Run4 has 7 of 30.

## Shrinkage, selection bias and the value of a second pick

### Takeaway
Expected private score is about **0.14 for every finished V1 bundle**, 0.17_run1 included. Its 0.17
public is mostly luck: the identical zip scored 0.12, and the five V1 public scores average 0.14 with
SD 0.02, which is less than the noise. What matters is **having two picks filled**: the max of two
draws adds about **+0.01 to +0.02** expected over a single pick. Which finished bundle fills pick 2 changes the
expectation by under 0.005.

### Cited Findings (repo data and my calculation)
- V1-family public scores: 0.17, 0.12 (same zip), 0.15, 0.13, 0.13. The mean is 0.140 and the SD is 0.020. The one
  identical-zip pair differs by 0.05, which implies a per-submission public SD of about 0.044 (one
  pair, very rough). Between-config spread (0.020) is below the noise, so the James-Stein shrinkage factor is about 1:
  every bundle is estimated at the pooled 0.14. 0.17_run1's own two draws average 0.145.
- Run-to-run noise that is independent between the two picks: both picks are scored on the *same* private task set,
  so only agent stochasticity separates them, not task sampling. From local discordance (about 7% of tasks
  between near-identical configs), SD(pick1 − pick2) ≈ sqrt(0.07/N), which is about 0.026 for N = 100 private tasks.
  That gives an independent per-pick SD s ≈ 0.02. I used s = 0.02–0.04 as the range.
- Monte Carlo (`/tmp/selres/c.py`, 200k draws, μ = 0.14 for all bundles):

| s | ρ (public/private shared run effect) | E[pick 1 only] | E[max(pick 1, 0.15_run1)] | gain |
|---|---|---|---|---|
| 0.02 | 0 | 0.140 | 0.151 | +0.011 |
| 0.03 | 0 | 0.140 | 0.157 | +0.017 |
| 0.04 | 0 | 0.140 | 0.163 | +0.023 |
| 0.02 | 0.3 | 0.149 | 0.156 | +0.007 |
| 0.03 | 0.3 | 0.149 | 0.160 | +0.012 |

  ρ = 0 means the private score is independent of the public score in the same run. ρ = 0.3 means some
  run-level effect, such as LB node speed causing timeouts, is shared, so a high public score carries a little
  information about the private score. Then the 0.17 run's expected private is about 0.149 rather than 0.140.

### Inferences
- **Resubmitting 0.17_run1 or 0.15_run1** gives a new, independent draw with the same μ ≈ 0.14. It
  raises the max-of-two only if it *replaces* pick 2 and beats it, and pick 2 is already a draw from
  the same distribution. So a resubmission has about zero expected value, and a resubmission at a shorter cap
  has slightly negative value (lower μ). The "second draw raises the max" effect is already captured by
  filling pick 2 with any existing finished submission.
- Choosing pick 2 by best public among the equivalent bundles (0.15_run1) is weakly positive when ρ > 0 and
  neutral when ρ = 0, so it never hurts. The alternatives 0.17_run3 and 0.17_run4 (0.13) have the most local evidence, but it is
  statistically identical to 0.15_run1, and they rank lower on public. V1_run5 (0.12) is the same config as pick 1.
- If the private score comes from the same run as the public score, these are probably the final numbers. If the
  private set is rerun (unknown), then 0.15_run1 (thinking 4096) and the 7-minute bundles carry rerun
  timeout risk. V1_run9 timing out shows that the 7-minute Run4 config does not always finish. 0.17_run1 at 7
  minutes has finished twice. Under that rerun scenario, pick 2 should be the bundle most likely to
  finish, which another researcher's timing data decides.

### Gaps
- The private set size, the public/private split, and whether ρ > 0 are unknown. The gains above scale with
  1/sqrt(N).

## Ranking of the last submission

### Takeaway
No option for the last submission moves the expected final score by more than about ±0.002. The real gain (+0.01–0.02)
comes from explicitly filling pick 2 with 0.15_run1. If the team submits, use **option (1): the 0.17_run1 bundle
at a shorter cap**. It is the config that has finished twice at 7 minutes, and it resolves exactly the same local tasks as Run4. Swap
it into pick 2 only if it finishes with public ≥ 0.16. Ranking: (1) ≈ (4) > (2) > (3).

### Cited Findings (calculation)
- Monte Carlo with swap-in only if the new run finishes (P = 0.8 assumed) with public > 0.15:
  - New run μ = 0.14 (same as existing): change in E[final] is +0.000 when ρ = 0 and +0.001 to +0.002 when ρ = 0.3.
  - New run μ = 0.13 (shorter cap costs about 1 task in 30 locally, per the endgame plan in
    `progress/experiment_runs.md`): −0.001 when ρ = 0 and about 0 when ρ = 0.3.
- Local: the Run4 prompt (option 2) ties 0.17_run1 on 42 shared tasks (0 flips) and runs faster per task
  (310 s vs 333 s, but the 0.17_run1 local run was capped at 8 minutes). Run8 (option 3) is 21/30 vs Run4 22/30 and 7% slower,
  and temperature 1.0 has not been run on the LB.

### Inferences
- (1) 0.17_run1-style at a shorter cap (6 min, or 7 min since it has already finished twice at 7). It has the best LB finishing
  record and the same local skill. Expected value is about 0 with no downside if picks are selected manually. Fix
  the prompt's "stops at 8 minutes" line to match the cap if the cap changes, or leave the prompt untouched to keep
  the tested text. 0.15_run1-style (thinking 4096) is slower per call, so prefer 0.17_run1 for the shorter cap.
- (4) No submission ties (1) in expectation. Its advantage is zero risk of a pending submission disturbing
  the auto-fill. That risk disappears once both picks are selected manually.
- (2) Run4 prompt at 6 min. Same skill as 0.17_run1, but its 7-minute version timed out (V1_run9). The 6-minute
  cap lowers μ by about 0.01, so its swap-in value is about 0.
- (3) Run8 at 6 min. Untested on the LB, slower per task, no local gain, and temperature 1.0 adds variance in tool use.
  Ranked last.
- An errored last submission scores nothing but does not affect the picks, provided pick 2 is explicitly 0.15_run1. If
  the team relies on auto-fill instead, an errored submission should still be skipped (assumption, unverified).
- Action list: (a) select 0.17_run1 (0.17 submission) and 0.15_run1 now. (b) Optionally submit option (1) early
  today. (c) If it finishes with public ≥ 0.16 before the deadline, swap it in for 0.15_run1; otherwise leave the picks as they are.
  (d) Re-verify both checkmarks on the Submissions page before the deadline.

### Gaps
- Finishing probabilities at 6 versus 7 minutes come from the parallel timing research and are not estimated here.
  P = 0.8 is a placeholder.
- The exact competition deadline and whether a submission still pending at the deadline can be selected are not confirmed.
