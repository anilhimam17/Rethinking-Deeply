# V3 Endgame Plan: LoRA Tuning on Recorded Trajectories (23 Nov → 3 Dec 2026)

The plan from V1_run5 to the end of the competition: what to run, in which order, by when, on
which credits, and the ideas behind each tuning step, with the paper that explains each one best.

Written 2026-11-23 (Mon), updated the same day with the compute budget. Competition ends in ~10
days: **assumed Thu 3 Dec 2026, check the exact UTC time on the Kaggle page on Day 0 and shift the
dates if it differs.** Final analysis runs Tue 1 – Wed 2 Dec, and the two final bundles for the
private LB are picked by Wed 2 Dec.

Rule for this file: everything in sections 1–3 feeds the final submission. Anything that doesn't
lives in **section 6 (Offloaded)** and is only picked up if time and credits are left.

---

## 0. Where we stand (numbers from `experiment_logs/`, 2026-11-23)

| Fact | Value | Why it matters for V3 |
|---|---|---|
| Recorded runs | 8 (5 V1, 3 V2), 813 task traces, 221 resolved | The training pool |
| Solvable tasks (dev set minus 42 `env_broken`) | 87 | Failures on the 42 are not the model's fault: never use them as negatives |
| pass@1 on solvable (one run) | ~35 / 87 ≈ 0.40 | Today's level |
| Solved at least once across 8 runs | 44 / 87 ≈ 0.51 | The ceiling for tuning on our own traces |
| V1 traces only: tasks always / sometimes / never solved | 26 / 17 / 44 | The three bands each objective targets |
| V1+V2 traces: always / sometimes / never | 23 / 21 / 43 | V2 adds pairs but needs sub-agent turns stripped |
| Success × failure pairs on sometimes-solved tasks | 48 (V1) / 114 (V1+V2) | Contrastive data, the good kind |
| Fast × slow success pairs on always-solved tasks | 204 (V1) / 468 (V1+V2), heavily skewed to a few tasks | Speed preference data, must be capped per task |
| Failure traces on never-solved tasks | 168 (V1) / 242 (V1+V2) | Unpaired negatives, weak signal |
| Median failed task time | 388 s against a 420 s cap; 48% of failures end ≥ 400 s | Failures mostly run out the clock |
| Median successful task time / tool calls | 219 s / 21 calls (failures: 30 calls) | The "fast" behaviour we want to copy |
| Mean task time | 315 s (`0.17_run4`), 340 s (`vanilla_run3`) | The 12 h cap is a pool of ~335 s per task for 129 tasks |
| Wall time per evaluated task, all overheads included | ~5.5 min (`vanilla_run3`: 11.90 h / 126 tasks) | Drives the Kaggle budget (section 1) |
| V1 trace size | median 31 agent turns, ~9k prompt tokens per turn (p90 13.5k), ~9.6k completion tokens per trace | Drives the Colab budget (section 1) |
| LB spread so far | 0.12 – 0.17 | Any V3 gain must beat this noise; V1_run5 measures it |

Baseline for everything in V3: **the `0.17_run1` bundle** (`submission_logs/submission_0.17_run1/`):
V1 single agent, its `prompts/system.md`, temperature 0.2, top_k 64, top_p 0.95, thinking
budget 2048, max output 8192, 7 min / 50 calls / 75 turns. V1_run5 is its LB re-submission.

---

## 1. Compute budget

Two pools, two jobs:

- **Kaggle 4 × L4** for evaluation and validation (the same hardware as the LB).
- **Colab** for fine-tuning and data generation.

LB submissions run on Kaggle's scoring machines and should not draw on the notebook quota
(confirm on Day 0). That makes them the **free** validation channel. The daily submission limit
is what rations them.

### 1.1 Kaggle (evaluation)

| Item | Value |
|---|---|
| Quota left | 18 h this week + 45 h next week, in quota hours |
| Drain | 2× on 4 × L4 → **9 wall-hours this week + 22.5 next week = 31.5 wall-hours total** |
| Assumed weekly reset | Sat 28 Nov (check Settings → quota; if it differs, move the week-2 rows) |
| One eval run of the 55-task eval set | 55 × ~5.5 min + ~20 min vLLM start ≈ **5.3 wall-h = ~10.6 quota-h** |
| One run of the 129-task dev set | ~12 wall-h = ~24 quota-h: **not affordable**, so never run the dev set locally again |
| CPU-only work (task mining, gold validation, data rebuild) | Kaggle CPU sessions or the Mac: **0 GPU quota** |

| Week | Use | Wall-h | Quota-h |
|---|---|---|---|
| 1 (to reset) | O2 parity test on the served vLLM stack | 0.75 | 1.5 |
| 1 | O3 eval-set baseline (`ood_baseline_run1`) | 5.3 | 10.6 |
| 1 | Reserve: harness fixes on the new tasks, partial reruns | 2.95 | 5.9 |
| **Week 1 total** | | **9.0** | **18** |
| 2 | O5 `ood_lora_run1` | 5.3 | 10.6 |
| 2 | O6 `ood_lora_run2` | 5.3 | 10.6 |
| 2 | O8 final candidate: either the 10-min-cap variant (~6 wall-h) or a repeat of the best adapter for noise | 6.0 | 12.0 |
| 2 | Reserve: a second baseline run (local noise) or a rerun after a failure | 5.9 | 11.8 |
| **Week 2 total** | | **22.5** | **45** |

### 1.2 Colab (fine-tuning)

| Item | Value |
|---|---|
| Units | 100 in November (usable before the Mon 30 Nov training freeze) + 100 from Tue 1 Dec |
| Rate (assumed, **check the runtime menu**) | A100 ≈ 12 units/h → ~8 A100-hours in November. An H100, if offered, costs more per hour but trains faster |
| What fits | One 80 GB card at most, so: no bf16 training of the 31B model (62 GB of weights alone). Training is LoRA over a 4-bit base (QLoRA-style, section 3.5) |
| Throughput | Unknown until measured. Assume ~600–1,000 training tokens/s for 31B QLoRA on an A100 and **replace with the O2 measurement** |
| Session risks | Disconnects and per-session limits: checkpoint the adapter to Drive every ~100 steps; cache the base checkpoint (via `kagglehub` or Drive) so each session doesn't re-download ~20 GB |

| Item | GPU-h (A100) | Units |
|---|---|---|
| O1 zero-effect adapter (needs only the model config, CPU runtime) | 0 | ~0 |
| O4 data rebuild and curation (CPU runtime or the Mac) | 0 | ~1 |
| O2 training spike: load the base, choose the weight path, measure tokens/s, 20 training steps | 1.0 | 12 |
| O5 `lora_run1` SFT (≈ 4–5 M tokens, 1 epoch) | 2.0–2.5 | 25–30 |
| O6 `lora_run2` DPO + NLL (≈ 60 pairs, truncated, reference log-probs precomputed) | 2.5–3.0 | 30–35 |
| Reserve: one corrective retrain if O5 or O6 has a data or format bug | 1.5–2.0 | 20 |
| **November total** | | **~100** |
| December 100 units (arrive after the freeze) | — | Reserved for the offloaded late slot only (section 6) |

**Token-budget rule (set after the O2 spike):** max SFT tokens = measured tokens/s × 8,000 s
(~2.2 h). If the budget is smaller than the curated set, cut in this order:

1. fewer traces per task (2 → 1);
2. truncate contexts to 12k tokens;
3. keep the first ~8 turns (exploration) and the last ~4 turns (edit, test, submit) of each trace.

---

## 2. Timeline and deadlines

| Date | Objective | Deliverable by end of day | Credits | Gate |
|---|---|---|---|---|
| **Mon 23 Nov** | O0 Setup and rules | V1_run5 LB result logged; rules checked; Kaggle reset time and Colab rate confirmed; zero adapter built | CPU | — |
| **Tue 24 Nov** | O1 Zero-effect adapter · O3 mining · O2 spike | Zero adapter submitted to the LB; ~80 candidate tasks mined; Colab spike done (weight path + tokens/s) | Colab 12 | Spike can't fit 31B LoRA on one card → section 4 fallback |
| **Wed 25 Nov** | O2 parity · O3 gold validation · O4 curation | Parity test passes; ≥ 50 tasks gold-validated (CPU); curated set written; **eval-set baseline runs overnight** | Kaggle 12.1 q | Parity off → fix before training. Zero adapter failed on the LB → stop adapters |
| **Thu 26 Nov** | O5 `lora_run1` | Adapter trained; **submitted to the LB** (free first validation) | Colab 25–30 | — |
| **Fri 27 Nov** | O6 `lora_run2` | Adapter trained; submitted to the LB. Optional: `lora_run1` on 25 eval tasks from the week-1 reserve | Colab 30–35 (+ Kaggle ≤ 5.9 q) | — |
| **Sat 28 Nov** | Quota reset · eval O5 and O6 | `ood_lora_run1` (day) and `ood_lora_run2` (night) | Kaggle 21.2 q | — |
| **Sun 29 Nov** | Read results · corrective retrain if needed · O8 maths | Paired flips for both adapters; best adapter chosen; cap-10 decision | Colab ≤ 20 | Neither adapter ahead → final picks lean on V1 |
| **Mon 30 Nov** | O8 final candidate · **training freeze** | Cap-10 variant or repeat run on the eval set; best candidate submitted to the LB | Kaggle 12 q | No training after today |
| **Tue 1 Dec** | O9 Final analysis (part 1) | LB repeat of the top candidate submitted; candidate table drafted | Kaggle reserve 11.8 q (optional) | — |
| **Wed 2 Dec** | O9 Final analysis (part 2) | **Two final bundles chosen and selected on Kaggle** | — | — |
| **Thu 3 Dec** | Buffer | Nothing new: only fixes if a selected bundle errors | — | Deadline |

Planned LB slots (all free in quota terms; adjust to the real daily limit):

| LB slot | Bundle | Purpose |
|---|---|---|
| Mon 23 (in flight) | V1_run5 = `0.17_run1` re-submit | Noise floor of an identical zip |
| Tue 24 | Zero-effect adapter on `0.17_run1` | Adapter loads on the real server + speed cost + a **third** noise sample (outputs identical to the baseline) |
| Thu 26 | `lora_run1` | First validation while the Kaggle quota waits for the reset |
| Fri 27 | `lora_run2` | Same |
| Mon 30 | Best adapter (or its cap-10 variant) | Candidate for the final pick; also tests whether a longer cap fits the 12 h limit, at no quota cost |
| Tue 1 | Repeat of the top candidate | Its own noise check before the final pick |

---

## 3. Objectives in detail

### O0 — Setup and rules (Mon 23 Nov)

- [ ] Log the V1_run5 LB score in `experiment_runs.md`. Compare with `0.17_run1`'s 0.17: this
      gap is the LB noise for an identical zip.
- [ ] Check the competition rules on:
  - external data and pre-trained models,
  - teacher-generated training data,
  - training on the provided dev set,
  - the daily submission limit, the exact deadline time, and how the two final submissions are selected.
- [ ] Confirm that LB submissions don't use the notebook GPU quota, check the Kaggle weekly reset
      time, and check the Colab A100 (and H100) unit rate. Update section 1 if any differ.
- [ ] Set up Colab: a Drive folder for checkpoints, a base-checkpoint cache, and pinned
      `transformers`, `peft`, `trl` and `compressed-tensors` versions that support Gemma 4.
- [ ] Naming: dev-set runs keep the pattern (`lora_run1`, `lora_run2`, ...); eval-set runs are
      `ood_<name>` (`ood_baseline_run1`, `ood_lora_run1`, ...).

### O1 — Zero-effect adapter (Tue 24 Nov, CPU + 1 LB slot)

A LoRA adapter computes `W x + B A x`. With `B = 0` it changes nothing, so the bundle behaves
exactly like the baseline while exercising the whole adapter path.

- [ ] Build a rank-8 adapter for the language-model linear layers (q, k, v, o, gate, up, down)
      with `B = 0`. Only the model config is needed for the shapes, so a CPU runtime is enough.
      Save it as `adapters/main_lora/` (`adapter_config.json` + `adapter_model.safetensors`) and
      set `adapter: main_lora` in the `0.17_run1` bundle.
- [ ] Submit to the LB. Result: does it load on the real server, how much slower is it (mean task
      time from the run log, if shown), and one more noise sample.

### O2 — Training spike and serving parity (Tue 24 – Wed 25 Nov)

Training only helps if the token sequences used in training match what the server shows the
model. This is the step most likely to silently ruin the whole effort.

**Colab spike (Tue, ~12 units):**
- [ ] Load the served checkpoint (`w4a16` compressed-tensors) and test whether PEFT LoRA trains
      on top of it directly.
  - **If it does:** best case, the trained weights match what is served.
  - **If it doesn't:** fallback is QLoRA (NF4) over bf16 `gemma-4-31b-it`, accepting a small
    mismatch that the parity test and the O1 adapter will expose.
- [ ] Run 20 training steps at 12k–16k context, then record peak memory and tokens/s. Fill in
      section 1.2 and the token-budget rule.

**Data rebuild (CPU):**
- [ ] Rebuild what the server received each turn: the Gemma 4 chat template, with the harness's
      tool declarations (`competition_harness.md` section 6) and thinking enabled.
- [ ] Find out how earlier turns' thoughts appear in the history the server receives (kept or
      dropped). This decides how samples are cut (section 4.2).
- [ ] Replay the compaction: from step 5 on, the model saw a compacted context, not the full
      history. The trace steps plus the harness settings (`compaction_interval 5`,
      `overlap_size 2`, `token_threshold 14336`) are what you rebuild it from.
- [ ] Fix the `<|channel>thought` leakage seen in `0.17_run4` traces (thought markers inside
      message text) in the rebuilt data. Never train on malformed turns.

**Parity test (Wed, Kaggle ~1.5 quota-h, on the served stack):**
- [ ] For 5 recorded turns, compare per-token log-probs of the assistant output from the training
      stack with vLLM's `prompt_logprobs` on the same text. Close agreement means the rebuild is
      right.

### O3 — Out-of-distribution eval set (Tue 24 – Wed 25 Nov)

There is no hold-out from the dev set, so the dev score is contaminated once we train on it.
Judge adapters on new tasks instead. The size is set by the Kaggle budget: **55 tasks**.

- [ ] Mine ~80 candidate tasks from the **same repos** (fastapi, rich, requests, httpx) that are
      not among the 129 dev tasks. Source them from merged PRs that fix an issue and add tests,
      or from SWE-smith / SWE-rebench / SWE-Gym filtered to these repos. Prefer PRs merged after
      Gemma 4's training cutoff.
- [ ] Prefer commits close to the dev tasks' commits. Their cached environments (offline wheels)
      then mostly fit, which is much cheaper than building new environments.
- [ ] **Gold-validate every task on CPU:** in the sandbox, the gold patch plus the test patch must
      give `pytest` exit 0 with all FAIL_TO_PASS and PASS_TO_PASS tests passing. Keep 55. This
      avoids rebuilding a set of tasks that can never pass.
- [ ] Run the `0.17_run1` bundle on it overnight Wed → `ood_baseline_run1` (~10.6 quota-h). This
      is the reference for every adapter.

Statistics: at ~40% success, the standard error on 55 tasks is about ±0.066. Compare adapters
with **paired flips** (gained / lost on the same tasks, McNemar), never with the totals alone.
Watch the malformed-tool-call rate in these runs too: it replaces a separate dev regression
check.

### O4 — Curation (by Wed 25 Nov, CPU)

Hidden-test resolution is the only gate. Everything else filters or ranks traces that passed.
Output `analysis_logs/curation_v1.parquet` with one row per trace and one column per check, and
report how many traces survive each tier.

| Tier | Check | Drops |
|---|---|---|
| 0 | Not an `env_broken` task | 42 tasks whose tests cannot pass whatever the patch |
| 1 | Resolved | Failures (kept separately as contrastive negatives) |
| 2 | Patch quality vs `gold_fix`: touches a gold file, size within ~3× gold, no test/config edits, no debug prints or scratch files, compiles and imports | Lucky or messy passes |
| 3 | Faithful reasoning: no "tests pass" after failing output, no reasoning about unread files, no misreported repro results | Traces that teach confabulation |
| 4 | Format: no malformed tool calls, no thought leakage, no identical calls repeated in a loop | Format damage |
| 5 | Process: a reproduction before the first edit, a test after the last edit | Traces that pass without checking |

- [ ] Cap at **2 traces per task** for SFT (the fastest that survive), so the 26 always-solved
      tasks don't dominate. Then apply the token-budget rule (section 1.2).
- [ ] Prefer traces from runs with thinking 1024–2048 (`0.17_run1`–`run4`). Re-render every
      sample with the `0.17_run1` system prompt you will ship.
- [ ] Use V1 traces. Add `vanilla_run3` main-agent turns, cut before the verifier call, only if
      O6 has fewer than ~40 pairs.
- [ ] Build the pair tables for O6 (section 4.3): ~60 pairs in total.

### O5 — `lora_run1`: rejection-sampling SFT (Thu 26 Nov · Colab 25–30 units · Kaggle 10.6 quota-h)

Parent: `0.17_run1`. One change: the adapter. Section 4.1 explains the method.

- [ ] Train on curated successes (tiers 0–5, ≤ 2 per task, within the token budget), loss on the
      assistant tokens only (thoughts + tool calls).
- [ ] Starting hyperparameters: rank 16, alpha 32, dropout 0.05, the 7 language-model linear
      layers, learning rate 1e-4 with cosine decay, **1 epoch**, effective batch ~16 turns.
- [ ] Track loss on a few held-out *traces* (not tasks) to catch memorisation.
- [ ] Objective 1a (speed) comes from choosing the fastest traces.
- [ ] Objective 1b, reframed as **fast iteration**: give extra weight to successes whose first
      reproduce → edit → test cycle finishes within ~120 s. Do not train on traces that give up:
      they teach the model to submit half-finished patches.
- [ ] Submit to the LB Thu night (free). Eval on the eval set Sat → `ood_lora_run1`.
- [ ] Metrics: paired flips vs `ood_baseline_run1`, mean task time, time to first edit, timeout
      rate, malformed-call rate. Log them in `experiment_runs.md` (V3 table).

### O6 — `lora_run2`: SFT + contrastive (Fri 27 Nov · Colab 30–35 units · Kaggle 10.6 quota-h)

Parent: `lora_run1`. One change: the added contrastive (preference) loss. Section 4.3 has the
method and my view of it.

- [ ] Loss: DPO + NLL on the chosen trajectory (the RPO recipe), with `lora_run1` as the reference
      model. Start with β = 0.1, NLL weight 1.0, learning rate 5e-6 to 2e-5, 1 epoch.
- [ ] Precompute the reference log-probs once (forward only), then train with the turn-by-turn
      gradient trick (section 4.2) so memory stays at one turn.
- [ ] Pairs (~60 in total, truncated per the token-budget rule):
  1. success vs failure on the same sometimes-solved task (48 V1 pairs);
  2. fast vs slow success on the same task, capped at 3 pairs per task, to fill up to ~60.
- [ ] Watch the chosen-trajectory log-prob during training. If it falls, raise the NLL weight
      (likelihood displacement, section 4.3).
- [ ] Submit to the LB Fri night (free). Eval on the eval set Sat night → `ood_lora_run2`.

### O8 — Final candidate: longer time cap or repeat (Mon 30 Nov · Kaggle 12 quota-h · training freeze)

The 12 h cap is a pool of time shared by all tasks (they run one after another), not a per-task
limit. Expected mean time per task ≈ `p × cap + (1 − p) × t_success`, where `p` is the share of
tasks that hit the cap.

- [ ] Using the best adapter's measured `p` and `t_success` on the eval set, compute the mean
      at a 600 s cap. Keep it under ~300 s per task (a 10% margin, and the LB task count is
      unknown).
- [ ] Example: `t_success` = 150 s allows `p` ≤ ~33%; today's p ≈ 40% does not fit.
- [ ] **If it fits:** run the cap-10 variant on the eval set (~6 wall-h) and use the Mon 30 LB
      slot. The LB run is the real check of the 12 h limit, at no quota cost.
- [ ] **If it doesn't fit:** spend the slot on a repeat run of the best adapter on the eval set,
      so the final pick sees its run-to-run noise.

### O9 — Final analysis and selection (Tue 1 – Wed 2 Dec)

- [ ] One table per candidate:
  - eval-set paired flips vs baseline (with McNemar p),
  - LB score(s), repeats included,
  - mean task time and margin to the 12 h cap,
  - malformed-call rate.
- [ ] Pick **two bundles that are different from each other**:
  - **Safe:** the bundle with the most consistent LB scores, likely `0.17_run1` (or the zero
    adapter if it scored identically);
  - **Upside:** the best adapter, provided it gains on the eval set *and* does not drop on the LB.
  - If an adapter beats the baseline clearly on both, use two adapter variants.
- [ ] Do not choose on public-LB differences within the noise measured by V1_run5 and the O1
      submission. The public LB is a subset; overfitting to it is the classic private-LB drop.

---

## 4. Concepts explained

### 4.1 Rejection-sampling fine-tuning (RFT)

**The idea.** Let the model try a task several times, keep only the attempts a checker accepts,
and fine-tune the model on the kept attempts with ordinary supervised learning. Repeat with the
improved model if you have time. That's all: no reward model, no RL machinery. Here:

- the "checker" is the hidden tests (a task is resolved or not);
- the "samples" are the 813 traces already recorded.

**Why it works.** It is reinforcement learning with a 0/1 reward done the cheap way. ReST-EM
shows that "sample, filter by reward, fine-tune on the survivors" is an EM algorithm for
maximising expected reward:

- the E-step is the filtering (it estimates which behaviour earns reward);
- the M-step is the fine-tuning (it moves the model towards that behaviour).

When the model already solves a task sometimes, RFT moves probability towards the successful
paths, so "sometimes" becomes "usually".

**What it cannot do.** It only reinforces behaviour the model already produces. If a task is
never solved, there is nothing to keep, and RFT can't teach a new skill. Yue et al. (2025) show
the same holds for RL with verifiable rewards in general: it raises pass@1 towards pass@k but
barely raises pass@k. That is why our ceiling is ~0.51 (solved at least once), and why the
offloaded O7 exists.

**Practical lessons from the papers that apply here:**

- Many *different* successful paths matter more than many copies of one; Yuan et al. found that
  distinct reasoning paths drive the gains, hence the per-task cap and deduplication.
- Iterating more than 1–3 rounds starts to overfit (ReST-EM).
- SWE-Gym shows that SFT on successful agent trajectories works for this exact kind of task:
  repo-level issue fixing with tools.

**Our version is "offline, one round":** we reuse recorded samples instead of sampling fresh
ones. The cost is that the samples come from older prompts and settings. Re-rendering them with
the shipped prompt (O4) reduces that mismatch.

> **Read first:** Singh et al., *Beyond Human Data: Scaling Self-Training for Problem-Solving
> with Language Models* (ReST-EM), 2023, arXiv:2312.06585.
> **Then:** Pan et al., *Training Software Engineering Agents and Verifiers with SWE-Gym*, 2024,
> arXiv:2412.21139 (the same method on SWE agents).
> **Background:** Zelikman et al., *STaR*, 2022, arXiv:2203.14465 · Yuan et al., *Scaling
> Relationship on Learning Mathematical Reasoning with LLMs* (coins "RFT"), 2023,
> arXiv:2308.01825 · Yue et al., *Does Reinforcement Learning Really Incentivize Reasoning
> Capacity in LLMs Beyond the Base Model?*, 2025, arXiv:2504.13837.

### 4.2 Formulating tuning at the trajectory level

LoRA training is always token-level: the loss is the log-probability of target tokens. The
question is how a whole multi-turn trajectory becomes token-level training data. The standard
answer treats the agent as a policy in an environment.

**The formulation.**

- **State** `s_t` = everything the model sees at turn `t`: system prompt, task, and the
  (compacted) history of earlier turns and tool outputs.
- **Action** `a_t` = what the model writes at turn `t`: its thought plus one tool call. An action
  is itself a sequence of tokens.
- **Environment** = the sandbox: it turns a tool call into an observation. The model does not
  write observations.
- **Reward** = 1 if the final patch resolves the task, else 0. It arrives only at the end
  (outcome supervision).

Because the environment, not the model, produces the observations, the probability the model
assigns to a whole trajectory `τ` is just the product over its own turns:

```
log π(τ) = Σ_t log π(a_t | s_t) = Σ_t Σ_(tokens k in a_t) log π(token_k | s_t, earlier tokens of a_t)
```

That one line is the bridge between trajectories and tokens. Every trajectory-level objective
becomes a sum of ordinary token log-probs over the assistant turns, with tool outputs and
prompts masked out of the loss.

**What that means in practice:**

1. **SFT / RFT on a trajectory** = maximise `log π(τ)` for winning trajectories. You build one
   training sample per turn: the input is `s_t` exactly as the server saw it (O2), and the loss
   applies only to `a_t`.
2. **Trajectory-level preference (DPO)** compares `log π(τ_win)` with `log π(τ_lose)`, each a sum
   over its own turns (section 4.3). The two trajectories do not need the same length or the same
   intermediate states; they only need the same start (same task and prompt).
3. **Cost.** A V1 trace has ~31 turns × ~9k context tokens.
   - **Earlier thoughts kept verbatim in the history:** turns between two compactions share one
     prefix. One forward pass over the longest context, with loss on every assistant span in it,
     covers ~5 turns, so a trace costs roughly 6–7 passes of ≤ 16k tokens (~80k tokens).
   - **Earlier thoughts dropped:** each turn is its own sample. Budget ~3× more compute and
     subsample turns (token-budget rule, section 1.2).

   O2 decides which case applies.
4. **Memory trick for preference losses.** The DPO loss is a function of one scalar, the margin
   `Δ`, so its gradient is `−β·σ(−βΔ)·(∇log π(τ_win) − ∇log π(τ_lose))`.
   1. Compute `Δ` turn by turn without gradients.
   2. Backpropagate each turn separately, weighted by that one coefficient.

   This keeps memory at one turn at a time instead of two whole trajectories, which is what makes
   DPO fit on one Colab card. Precompute the reference model's log-probs once (with LoRA, the
   reference is just the base model with the adapter disabled, or `lora_run1` for O6).

> **Read first:** Song et al., *Trial and Error: Exploration-Based Trajectory Optimization for LLM
> Agents* (ETO), ACL 2024, arXiv:2403.02502. It is closest to what we are doing: SFT on expert
> trajectories, then collect the agent's failures and train with trajectory-level DPO on
> success/failure pairs.
> **Background:** Zeng et al., *AgentTuning*, 2023, arXiv:2310.12823 · Chen et al., *FireAct*,
> 2023, arXiv:2310.05915 (multi-turn agent SFT formats and loss masking).

### 4.3 Contrastive learning with our negatives: my view

**Name check.** "Contrastive learning" in the classic sense (InfoNCE, pulling embeddings
together and apart) doesn't fit a generative policy. The member of that family that does is
**preference optimisation**. DPO raises the probability of a chosen sequence *relative to* a
rejected one, measured against a frozen reference model:

```
L_DPO = −log σ( β · [ (log π(τ_w) − log π_ref(τ_w)) − (log π(τ_l) − log π_ref(τ_l)) ] )
```

It is contrastive at the sequence level, and with section 4.2 it works on whole trajectories.

**Combining it with RFT, as you proposed, is a known and good recipe.** Pang et al.'s Iterative
RPO is exactly "DPO + NLL on the chosen sequence":

- the NLL term "solidifies" the rejection-sampled behaviour;
- the DPO term pushes away from the failure patterns.

The NLL term also fixes DPO's best-known failure: on its own, DPO often lowers the probability
of *both* sequences, just the loser faster ("likelihood displacement"). The model then drifts
somewhere neither trace went. Hence O6: SFT first, then DPO + NLL.

**Where I'd temper it: having many negatives is less useful than it looks.**

1. **Same-task pairs are the signal.** A failure only says "avoid this" clearly when compared
   with a success from the same start. That gives 48 V1 pairs (114 with V2) on the sometimes-solved
   tasks. This is the data that matches "make the plausible solvables reliable".
2. **The never-solved failures (168 V1) are unpaired.** There is no positive to compare against,
   so the gradient says "be less like this 31-turn trace" without saying which step was wrong.
   That penalises the good steps too (reading the right file, running the repro). KTO handles
   unpaired labels, but expect a weak, noisy effect: offloaded (section 6).
3. **Credit assignment is the real limit.** Two trajectories diverge from their first thought,
   so a trajectory-level pair cannot point at *the* bad decision. Step-level pairs fix that:
   branch alternative continuations from a shared prefix and score each by rollouts (IPR). But it
   needs replaying the sandbox state mid-trajectory. Offloaded.
4. **Length bias.** Winners are shorter (219 s vs 388 s median), so DPO will learn "shorter is
   better". That is partly what objective 1a wants, but it can turn into "submit early". The
   fast-vs-slow *success* pairs teach "shorter" without "giving up". Also include success/failure
   pairs where the failure is short, so length alone doesn't predict the label.
5. **Never use `env_broken` failures** as negatives: those tasks fail whatever the patch.

So: yes to RPO on same-task pairs plus capped fast/slow pairs. KTO and step-level contrast are
offloaded.

> **Read first:** Pang et al., *Iterative Reasoning Preference Optimization*, 2024,
> arXiv:2404.19733 (DPO + NLL, the combined objective).
> **Core:** Rafailov et al., *Direct Preference Optimization*, 2023, arXiv:2305.18290 ·
> Song et al., ETO (section 4.2).
> **Unpaired negatives:** Ethayarajh et al., *KTO: Model Alignment as Prospect Theoretic
> Optimization*, 2024, arXiv:2402.01306.
> **Failure mode:** Razin et al., *Unintentional Unalignment: Likelihood Displacement in Direct
> Preference Optimization*, 2024, arXiv:2410.08847 · Pal et al., *Smaug / DPO-Positive*, 2024,
> arXiv:2402.13228.
> **Step-level (later):** Xiong et al., *Watch Every Step! LLM Agent Learning via Iterative
> Step-Level Process Refinement* (IPR), 2024, arXiv:2406.11176.

### 4.4 Reaching never-solved tasks without an outside model

RFT and DPO can only sharpen what the model already does (section 4.1). To add new successes:

- **Rationalisation (from STaR).** When the model fails, give it a hint of the answer, let it
  produce a successful solution, then train on that solution *without* the hint. Our tasks have
  `gold_fix`, and the harness has a `{hints}` slot. A file-level hint is enough to unlock
  localisation, which the debriefs show is a common failure.
  - Risk: the model learns to "teleport" to the right file without the exploration that would
    justify it. Keep hints coarse (file, not diff) and drop traces whose thinking refers to the hint.
- **Expert iteration ("thinking slow → fast").** Training-time compute isn't limited by the
  7-minute cap. Run the same model slowly (20 min, more thinking, several attempts) to solve
  more, then train the fast policy to reproduce those solutions directly. This is the AlphaZero-
  style loop where a slow search teaches a fast network, and the cleanest framing of "explore
  efficiently and confidently".

Both need generation runs that don't fit the November Colab units before the freeze, so the
objective using them (O7) is offloaded.

> **Read:** Zelikman et al., *STaR*, 2022, arXiv:2203.14465 (section on rationalisation) ·
> Anthony et al., *Thinking Fast and Slow with Deep Learning and Tree Search* (Expert
> Iteration), 2017, arXiv:1705.08439.

### 4.5 LoRA on a quantised base, and serving parity

The served model is an int4 QAT checkpoint. A LoRA adapter trained on slightly different base
weights still applies, but its effect shifts with the mismatch. QLoRA showed that LoRA trained
over a quantised, frozen base works well, and it is also the only option that fits one Colab
card. The important part for us is:

- *training against the weights that are served* where possible (O2 spike);
- *checking that the served behaviour matches* (O1 zero adapter + parity test).

A mismatch in the chat template or thought handling is the more likely and more damaging error:
it trains the model on a format it never sees at inference.

> **Read:** Dettmers et al., *QLoRA*, 2023, arXiv:2305.14314 · Hu et al., *LoRA*, 2021,
> arXiv:2106.09685.

### 4.6 Building and trusting a new eval set

> **Read:** Yang et al., *SWE-smith: Scaling Data for Software Engineering Agents*, 2025,
> arXiv:2504.21798 (generating SWE tasks for a given repo) · Jain et al., *R2E-Gym*, 2025,
> arXiv:2504.07164 (mining executable tasks from commits) · *SWE-rebench* (Nebius, 2025; fresh,
> decontaminated tasks).

---

## 5. Risks and fallbacks

| Risk | Sign | Fallback |
|---|---|---|
| 31B LoRA doesn't fit or is too slow on one Colab card | O2 spike: out of memory at 12k context, or < 300 tokens/s | Cut contexts to 8k and keep only the first ~8 + last ~4 turns; if still too slow, SFT only (skip O6) |
| Colab units run out mid-run | Units below the next run's estimate | Checkpoints on Drive; resume from the last one; O6 shrinks to the 48 same-task pairs |
| Adapter doesn't load or is too slow on the LB | O1 LB submission errors or runs > 10% slower | Drop adapters; final picks from V1 (`0.17_run1` + V1_run5 evidence) |
| Template / thought mismatch | Parity test off; malformed tool calls rise in eval-set runs | Fix the rebuild; never ship an adapter with a higher malformed-call rate than the baseline |
| Memorising the dev tasks | LB / eval set flat while training loss collapses | Lower rank or learning rate; keep the per-task cap; trust only the eval set and the LB |
| Kaggle quota runs short | Week-2 reserve used up before Mon 30 | Validate the last candidate on the LB only (free) |
| Eval set too small or noisy | Few flips either way | Use the O8 repeat run; prefer the safe bundle in the final pick |
| 12 h cap exceeded | Mean task time above ~300 s | Keep the 7-minute cap; cap-10 only if the maths fits |
| Schedule slips | Any objective a day late | O8 becomes a repeat run; O5 and O9 are the must-haves, then O6 |

---

## 6. Offloaded: only if time and credits are left

None of these feeds the final submission inside the budget above. Pick from the top if a gate
frees up credits (for example, O6 is skipped and its ~35 Colab units are left).

| Item | Why offloaded | Cost if picked up | When it could run |
|---|---|---|---|
| **O7: positives for never-solved tasks** (hinted generation or big-budget self runs, section 4.4), then `lora_run3` | Generation for ~43 tasks costs ~4–5 A100-h (~55 units) plus a retrain and an eval-set run: doesn't fit November's units before the freeze | ~55 units generation + ~30 units retrain + 10.6 Kaggle quota-h | **Late slot:** December units arrive Tue 1 Dec; train Tue, LB-only validation Tue night → Wed. Only if O5/O6 showed eval-set gains, and only as the "upside" pick |
| KTO on unpaired never-solved failures | Weak, noisy signal (section 4.3) | ~25 units + one eval run | After O6, if O6 gained |
| Local 20-task smoke run of the zero adapter | The LB submission answers the same question for free | ~2.5 quota-h | Only if the LB submission errors without a useful message |
| 20-task dev-set regression check per adapter | Contaminated as evidence; malformed calls are already visible in eval-set runs | ~2.5 quota-h per adapter | Only if eval-set runs show format breakage that needs isolating |
| Full dev-set (129-task) runs | ~24 quota-h each: unaffordable, and contaminated after training | 24 quota-h | Never, this competition |
| Teacher-model trajectories (open-weight or Claude) | Rules and provider terms unchecked; generation credits not budgeted | Rules + ~50+ units | Only if O0 clears the rules and O7 is running anyway |
| Step-level contrast (IPR) | Needs mid-trajectory sandbox replay | Days of engineering | After the competition |
| Online RL (GRPO / SWE-RL) | Thousands of 7-minute rollouts, hundreds of GPU-hours; would mostly sharpen the same tasks RFT targets (section 4.1) | Far beyond budget | After the competition. Read: Shao et al., *DeepSeekMath* (GRPO), 2024, arXiv:2402.03300 · Wei et al., *SWE-RL*, 2025, arXiv:2502.18449 |
| Full debriefs for each `lora_run` | Doesn't change the submission; numbers are logged in `experiment_runs.md` as runs finish | Writing time | Thu 3 Dec onward |

## 7. Reading order if time is short

1. ReST-EM (arXiv:2312.06585): the sampling idea, section 4.1.
2. ETO (arXiv:2403.02502): trajectories as training data plus contrastive pairs, sections 4.2–4.3.
3. Iterative RPO (arXiv:2404.19733): the combined loss used in O6.
4. SWE-Gym (arXiv:2412.21139): all of it applied to SWE agents.
5. Yue et al. (arXiv:2504.13837): why the ceiling is pass@k, and why O7 exists.
