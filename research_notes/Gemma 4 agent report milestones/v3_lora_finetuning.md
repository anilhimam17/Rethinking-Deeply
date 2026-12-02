# V3: LoRA fine-tuning (rejection-sampling SFT), endgame and limitations

Scope: the V3 / LoRA phase of the Gemma 4 Developer Agent hackathon project (base model
`gemma-4-31b-it-qat-w4a16-ct`, served by vLLM on 4 x L4). All sources are files in the local
repository `/Users/taikiinomata/Development/Rethinking-Deeply` (paths below are repo-relative) plus
the user's Claude memory notes. Numbers marked "computed" were recomputed on 2026-12-02 with
`uv run python` from the named files; scratch scripts are not part of the repo. Nothing was trained
or run on a GPU for these notes; `.safetensors` files were not loaded (sizes come from `ls`, the
parameter count from `tuning/lora0_manifest.json` shapes).

Two dates matter: the plan was written 2026-11-23 and assumed a deadline of **Thu 3 Dec 2026**
(not confirmed in any repo file); the V3 run finished ~29 Nov (analysis parquet timestamp Nov 29
18:26); training was frozen 30 Nov per the plan.

## Q1. What was the V3 plan (goals, timeline, deadline, final-pick strategy)?

### Takeaway
V3 planned two LoRA adapters trained offline on the project's own recorded agent traces
(rejection-sampling SFT, then DPO+NLL on success/failure pairs), validated on a new 55-task
out-of-distribution eval set and on free LB submissions, inside a 10-day window ending with two
final bundles picked on 2 Dec. Only a reduced version of the first step was executed: one SFT
adapter, evaluated on the contaminated dev set, not on an OOD set.

### Cited Findings
- Plan written Mon 2026-11-23; "Competition ends in ~10 days: assumed Thu 3 Dec 2026, check the
  exact UTC time on the Kaggle page on Day 0"; final analysis Tue 1 – Wed 2 Dec; two final bundles
  picked by Wed 2 Dec. — [progress/v3_endgame_plan.md (header)](progress/v3_endgame_plan.md);
  same deadline assumption in memory note `v3-endgame-plan.md`.
- Starting point quoted by the plan (2026-11-23): 8 recorded runs (5 V1, 3 V2), 813 task traces,
  221 resolved; 87 solvable dev tasks (129 minus 42 `env_broken`); pass@1 on solvable ~35/87 ≈ 0.40;
  solved at least once across 8 runs 44/87 ≈ 0.51 ("the ceiling for tuning on our own traces");
  V1 tasks always/sometimes/never solved 26/17/44; 48 V1 success×failure pairs on sometimes-solved
  tasks (114 with V2); median success 219 s / 21 calls vs failures 388 s / 30 calls; LB spread so
  far 0.12–0.17. — [progress/v3_endgame_plan.md §0](progress/v3_endgame_plan.md)
- Planned baseline for V3 was the `0.17_run1` bundle (V1 single agent, temperature 0.2, top_k 64,
  top_p 0.95, thinking 2048, max output 8192, 7 min / 50 calls / 75 turns). — [progress/v3_endgame_plan.md §0](progress/v3_endgame_plan.md)
- Objectives: O0 setup/rules; O1 zero-effect adapter (rank-8 in the plan text, B = 0) submitted to
  the LB; O2 training spike + serving-parity test (compare training-stack log-probs with vLLM
  `prompt_logprobs` on 5 turns); O3 mine ~80 tasks from the same 4 repos, gold-validate, keep 55 as
  an OOD eval set (`ood_baseline_run1`); O4 curation tiers 0–5; O5 `lora_run1` rejection-sampling
  SFT; O6 `lora_run2` DPO + NLL (RPO) on ~60 pairs; O7 (offloaded) positives for never-solved tasks
  via hinted / slow generation; O8 10-min-cap variant or repeat; O9 final analysis. — [progress/v3_endgame_plan.md §3, §6](progress/v3_endgame_plan.md)
- Planned O5 hyperparameters: rank 16, alpha 32, dropout 0.05, the 7 language-model linear layers,
  LR 1e-4 cosine, 1 epoch, effective batch ~16 turns, loss on assistant tokens only, held-out
  *traces* to catch memorisation, ≤ 2 traces per task (fastest). — [progress/v3_endgame_plan.md §3 O4–O5](progress/v3_endgame_plan.md)
- Planned timeline: Tue 24 Nov zero adapter on LB + Colab spike; Wed 25 parity + gold validation +
  OOD baseline overnight; Thu 26 `lora_run1` trained and LB-submitted; Fri 27 `lora_run2`; Sat 28
  Kaggle quota reset and OOD evals; Sun 29 read flips; **Mon 30 Nov training freeze**; Tue 1 – Wed 2
  Dec final analysis; Thu 3 Dec buffer. — [progress/v3_endgame_plan.md §2](progress/v3_endgame_plan.md)
- Final-pick strategy: two bundles different from each other — "Safe" (most consistent LB, likely
  `0.17_run1` or the zero adapter) and "Upside" (best adapter only if it gains on the eval set *and*
  does not drop on the LB); never choose on public-LB differences within the measured noise. —
  [progress/v3_endgame_plan.md §3 O9](progress/v3_endgame_plan.md)
- Method grounding cited by the plan: ReST-EM (arXiv:2312.06585), SWE-Gym (arXiv:2412.21139), STaR
  (arXiv:2203.14465), RFT/Yuan et al. (arXiv:2308.01825), Yue et al. 2025 (arXiv:2504.13837: RL/RFT
  raises pass@1 toward pass@k but barely raises pass@k), ETO (arXiv:2403.02502), Iterative RPO
  (arXiv:2404.19733), DPO (arXiv:2305.18290), KTO (arXiv:2402.01306), likelihood displacement
  (arXiv:2410.08847), QLoRA (arXiv:2305.14314), LoRA (arXiv:2106.09685). — [progress/v3_endgame_plan.md §4, §7](progress/v3_endgame_plan.md)
- Trajectory formulation used: log π(τ) = Σ_t log π(a_t | s_t), tool outputs and prompts masked,
  so trajectory SFT is token-level NLL on assistant spans. — [progress/v3_endgame_plan.md §4.2](progress/v3_endgame_plan.md)
- What actually happened (as of 30 Nov): the final bundle plan became "the `0.17_run4` prompt
  (Run C prompt, temperature 0.2, thinking 1024, max output 8192, 60 calls / 80 turns / 300 s, **no
  adapter**, no sub-agents)"; LoRA listed under "Tested and dropped: ... LoRA (13% slower, no
  behaviour gain)". Final picks: Run4 prompt at 8 min if `V1_run6` finished on the LB, else 7 min;
  plus the same bundle one minute shorter as a hedge. — [progress/experiment_runs.md "Endgame Run Plan"](progress/experiment_runs.md)

### Inferences
- Plan vs execution: O5 ran (as `v3_run1_lora16`), but its parent changed from `0.17_run1` to
  `0.17_run4`; O3 (OOD eval set) left no artefact (no `ood_*` parquet in `experiment_logs/`, no
  `ood_*` bundle in `submission_logs/`), so the adapter was judged on the 87 solvable dev tasks; O6
  (DPO), O7 and O8-with-adapter left no artefacts. The 29 Nov gate ("Neither adapter ahead → final
  picks lean on V1") was the branch taken.
- The ~0.51 "solved at least once" ceiling quoted in the plan is the theoretical upper bound for
  any method that only reinforces existing successes (the plan's own reasoning from Yue et al.).

### Gaps
- The real competition deadline/UTC time is not recorded anywhere in the repo (only "assumed").
- The O0 rules check (external data, teacher data, training on the dev set, daily submission
  limit) has unticked checkboxes; no record of its outcome.
- No record of whether the OOD task mining (O3) was attempted and abandoned, or skipped.

## Q2. How was the SFT data built?

### Takeaway
`tuning/build_sft_data.py` turns resolved V1 traces from 5 runs into token-exact Gemma 4
chat-template sequences of the **pre-compaction window** (all calls before the first ADK
compaction), masks everything except the model's own thought + tool call + stop token, filters by
curation tiers 0/1/2/4/5, and keeps the 2 fastest traces per task: 65 sequences (61 train + 4
held-out) from 37 tasks, 733,737 train tokens per epoch, ≤ 15,581 tokens each. Successful own
trajectories only; no gold patches and no V2 traces were used. Two train/serve mismatches exist:
the samples carry the `0.17_run1` system prompt and placeholder tool declarations, while the
evaluated bundle served the `0.17_run4` prompt and the harness's real tool declarations.

### Cited Findings
- Sources: `RUNS = ["0.15_run1", "0.17_run1", "0.17_run2", "0.17_run3", "0.17_run4"]` (V1 only,
  no sub-agent runs). — [tuning/build_sft_data.py](tuning/build_sft_data.py)
- Sample construction: "A V1 trace is one long model turn. Each LLM call sees the system prompt,
  the task prompt and every earlier call, thoughts included" — verified by the author against
  recorded `prompt_tokens` (context grows by exactly the recorded amount each call). After the first
  compaction ADK replaces old events with an LLM-written summary the traces do not record, so only
  the pre-compaction window can be rebuilt. Loss is on `<|channel>thought ... <channel|><|tool_call>
  call:NAME{...}<tool_call|><|tool_response>`, the final `<|tool_response>` being the stop token
  (eos id 50); prompts, tool declarations and tool results are masked. — [tuning/build_sft_data.py docstring](tuning/build_sft_data.py)
- Window ends at the first of: compaction (prompt tokens drop), a non-agent / multi-call / text
  step ("stop_event"), a leaked thought marker in message text ("leak"), a call ADK rejected for
  malformed args ("bad_call"), or `submit_patch` ("submitted"). Samples with < 3 calls are dropped;
  trailing calls are dropped until the sequence fits `--max-len` (default 16384). — [tuning/build_sft_data.py `window0`, `main`](tuning/build_sft_data.py)
- Curation tiers implemented: 0 not env_broken · 1 resolved · 2 source patch, no test edits,
  touches a gold file, diff ≤ 3× gold · 4 no 3 identical calls in a row · 5 verified after the last
  edit · cap 2 fastest per task. "Tier 3 (faithful reasoning) needs a reader, not a script, and is
  not applied." — [tuning/build_sft_data.py docstring](tuning/build_sft_data.py)
- Gold patches are used only as a filter (gold-file hit and the 3× size bound), not as training
  targets. — [tuning/build_sft_data.py `main`](tuning/build_sft_data.py)
- Re-rendering: system and task prompts "re-rendered as the V3 bundle will send them"; the code
  hard-codes `BUNDLE = submission_logs/submission_0.17_run1` and rewrites the task prompt's budget
  lines from that bundle's `eval_config.yaml` (50 calls / 75 turns / 7 min). — [tuning/build_sft_data.py](tuning/build_sft_data.py); [submission_logs/submission_0.17_run1/eval_config.yaml](submission_logs/submission_0.17_run1/eval_config.yaml)
- Tool declarations: `DEFAULT_TOOLS` are placeholders; "the recorded first-call prompt is ~430
  tokens longer than these render to"; a `--tools tuning/tool_declarations.json` option exists but
  no such file is in `tuning/`. — [tuning/build_sft_data.py](tuning/build_sft_data.py); directory listing of `tuning/`
- Chat template: `tuning/gemma4_chat_template.jinja` (390 lines, header "Google Gemma 4 Canonical
  Chat Template ... Published: 2026-07-09"); rendered with `enable_thinking=True`; assistant
  `reasoning_content` is emitted as `<|channel>thought\n...\n<channel|>`. — [tuning/gemma4_chat_template.jinja](tuning/gemma4_chat_template.jinja) (lines 1–5, 238–242)
- Curation funnel (computed from `analysis_logs/lora1/curation_v1.parquet`, 537 trace rows:
  75 + 75 + 129 + 129 + 129): tier0 solvable 345 traces / 87 tasks → tier1 resolved 147 / 43 →
  tier2 patch quality 130 / 40 → tier4 format 126 / 40 → tier5 verified 116 / 37 → window ≥ 3
  calls 112 / 37 → cap 2 per task **65 / 37**. — analysis_logs/lora1/curation_v1.parquet (gitignored)
- Selected 65 by run (computed): 0.15_run1 6, 0.17_run1 4, 0.17_run2 22, 0.17_run3 17,
  0.17_run4 16; by repo: rich 36, fastapi 29 (no requests/httpx); 28 tasks contribute 2 traces,
  9 tasks 1. — curation_v1.parquet
- Window stop reasons of the 65 (computed): compaction 27, submitted 21, bad_call 10,
  stop_event 4, leak 3. The windows keep 58% of the traces' calls; 54% of windows contain an edit;
  32% reach `submit_patch`. Mean 14.1 calls kept per window (min 3, max 28) vs mean 24.2 calls in
  the full trace; 2 of 65 windows lost trailing calls to the 16k length limit. — curation_v1.parquet
- Dataset file `analysis_logs/lora1/lora1_sft.jsonl` (computed): 65 rows, all `weight` 1.0 (the
  plan's "fast iteration" up-weighting was not applied). Train 61 sequences, 733,737 tokens, 223,415
  loss tokens (30.4%), length p50 13,198, min 4,794, max 15,581. Held-out 4 sequences, 51,441 tokens,
  17,032 loss tokens: `0.17_run2/rich_2943`, `0.17_run2/rich_3043`, `0.17_run4/fastapi_5624`,
  `0.17_run4/rich_2943`. Train covers 36 tasks; all 37 including held-out-only `rich_2943`. —
  analysis_logs/lora1/lora1_sft.jsonl (gitignored)
- Token-length handling: windows end at the first compaction (harness `token_threshold 14336`),
  so sequences are under 16k by construction; training `MAX_LEN = 16384`, far below the 32,768
  serving context. — [tuning/build_sft_data.py](tuning/build_sft_data.py); [notebooks/gemma4_unsloth_lora1.ipynb cell 2](notebooks/gemma4_unsloth_lora1.ipynb); [AGENTS.md](AGENTS.md)
- **Prompt mismatch, verified (computed):** for every sample, recorded first-call `prompt_tokens`
  minus the rendered position of the model turn is 409 tokens for traces from `0.17_run1`/`run2`
  (which ran the `0.17_run1` prompt) but 1,013 for `0.17_run3` and 967 for `0.17_run4` traces; the
  span from system turn to user turn is a constant 1,931 tokens in all 65 samples. So all samples
  were rendered with the `0.17_run1` system prompt (6,030 chars) plus placeholder tools (~409 tokens
  short), whereas `submission_v3_run1_lora16/prompts/system.md` is byte-identical to the
  `0.17_run4` Run C prompt (8,108 chars; budget "60 tool calls ... about 35 calls", "edit_file() on
  or before Call 14" vs run1's "50 ... 8 minutes", "edit_file() before turn 16"). — computed from
  lora1_sft.jsonl + `traces/traces_<run>/trace_<task>.json`; `diff` of the two `system.md` files
- `eval_solvable_task_ids.txt` (87) = the 129 dev tasks minus the 42 env_broken; 37 of the 87 are
  in `trained_task_ids.txt`. — analysis_logs/lora1/*.txt (computed)

### Inferences
- The data is "offline, one round" RFT exactly as the plan framed it: on-policy samples from the
  same base model at temperature 0.2, filtered by hidden-test success. Because they are the model's
  own outputs, base-model loss on them is already low (see Q4: 0.1226), so SFT has little signal.
- The pre-compaction window over-represents exploration: 46% of the 65 windows contain no edit at
  all and 68% stop before submission. This is a plausible contributor to the adapter's later first
  edit (Q5), though it was not tested.
- The training prompt said "edit before turn 16" while the served prompt said "on or before Call
  14"; the adapter's median first edit moved from call 12.5 to 16.0. This coincidence is suggestive
  but untested; it is an inference, not a finding.
- Held-out loss is a memorisation check at the trace level only: 2 of the 4 held-out traces have a
  sibling trace from the same task in train.

### Gaps
- The calibration printout of the builder (growth error, tool-declaration gap) and the per-tier
  printout were not saved; numbers above were recomputed from the saved parquet/jsonl.
- The exact `--tokenizer-dir` used and the builder's run command are not recorded.

## Q3. Training recipe (Unsloth / Colab, hyperparameters, losses)

### Takeaway
Lora_1 was trained with Unsloth QLoRA on Colab (H100 or A100 80 GB): r 16, alpha 32, 7
language-model projections (410 modules, 122.4 M params), LR 1e-4 cosine, AdamW-8bit, batch 1 ×
grad-accum 4 (~16 steps/epoch), bf16, epochs chosen by held-out loss; epoch 2 was shipped (held-out
loss 0.0995). The repo's notebooks have **no saved outputs**, so no loss curve is available, and the
committed notebook disagrees with the logs on the base checkpoint and epoch count.

### Cited Findings
- `notebooks/gemma4_unsloth_lora1.ipynb` (committed 2026-11-29, `3fd8471 feat: added unsloth lora
  recipe`): "Base used for training: Unsloth's 4-bit (bitsandbytes NF4) `gemma-4-31B-it`, i.e.
  QLoRA. The served model is the QAT `w4a16` checkpoint, so the adapter is trained on a close
  relative of the served weights, not the same ones (plan O2 fallback)"; `BASE =
  "unsloth/gemma-4-31B-it"`; runtime "H100 80 GB, or A100 80 GB". — [notebooks/gemma4_unsloth_lora1.ipynb cells 0, 2](notebooks/gemma4_unsloth_lora1.ipynb); `git log`
- Contradiction on base: debrief says "QLoRA over `unsloth/gemma-4-31B-it-qat-q4_0-unquantized`,
  epoch 2 of 3"; experiment_runs says "QAT-base QLoRA, epoch 2 (held-out loss 0.0995)"; memory note
  says "Lora_1 (QAT base, epoch 2)". — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md); [progress/experiment_runs.md](progress/experiment_runs.md); memory `adapter-applied-check.md`
- Contradiction on epochs: notebook sets `EPOCHS = 5` ("revisit after the smoke cell"); debrief
  says epoch 2 of 3. — [notebooks/gemma4_unsloth_lora1.ipynb cell 2](notebooks/gemma4_unsloth_lora1.ipynb); [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Hyperparameters in the notebook: `FastModel.from_pretrained(load_in_4bit=True, max_seq_length
  =16384)`; `get_peft_model(finetune_vision_layers=False, language/attention/mlp=True, r=16,
  lora_alpha=32, lora_dropout=0, bias="none", use_rslora=False, random_state=3407)`;
  `TrainingArguments(per_device_train_batch_size=1, gradient_accumulation_steps=4, LR 1e-4,
  lr_scheduler_type="cosine", warmup_steps=5, weight_decay=0.0, max_grad_norm=1.0,
  optim="adamw_8bit", bf16=True, eval_strategy/save_strategy="epoch")`; collator: batch size 1, no
  padding, labels = input_ids with non-loss positions set to -100. "61 train samples -> ~16
  optimizer steps per epoch". Pins: `transformers==5.5.0`, `unsloth_zoo>=2026.4.6`,
  `torch>=2.8.0`. — [notebooks/gemma4_unsloth_lora1.ipynb cells 1, 2, 6, 8, 12](notebooks/gemma4_unsloth_lora1.ipynb)
- Epoch selection: export every epoch in Lora_0's format and "Pick the epoch with the lowest
  held-out loss; if held-out loss rises while train loss keeps falling, the later epochs are
  memorising the 61 traces." — [notebooks/gemma4_unsloth_lora1.ipynb cell 13](notebooks/gemma4_unsloth_lora1.ipynb)
- Export: Unsloth state renamed to Lora_0's 820 key names, cast to fp32, shapes asserted; the
  `adapter_config.json` written is Lora_0's (so it says `lora_dropout: 0.05` though training used
  0). — [notebooks/gemma4_unsloth_lora1.ipynb cell 6](notebooks/gemma4_unsloth_lora1.ipynb); [tuning/lora0_manifest.json](tuning/lora0_manifest.json)
- Adapter size: 820 tensors (410 modules: q/k/o/gate/up/down 60 each, v_proj 50), 122,429,440
  parameters (computed from manifest shapes), file 489,840,816 bytes (fp32) in both bundles.
  Harness guidance estimated ~110–220 MB for r = 16 in bf16. — [tuning/lora0_manifest.json](tuning/lora0_manifest.json); `ls -l submission_logs/*/adapters/main_lora`; [progress/competition_harness.md §3.4](progress/competition_harness.md)
- Earlier spike notebook `notebooks/gemma4_tuning.ipynb` (untracked) targeted training PEFT LoRA
  directly on the served `w4a16` compressed-tensors checkpoint (`run_compressed=True`, ~19 GiB of
  weights; "model.safetensors ~20 GB: 29.3B int4 linear weights (14.6 GB) + bf16 group scales
  (1.8 GB) + bf16 embedding / tied lm_head (2.8 GB) + bf16 vision tower (1.1 GB)"), avoided trl and
  `prepare_model_for_kbit_training`, computed logits only at loss positions (full logits "17 GB at
  16k tokens", vocab 262,144, final logit softcap 30), expected "~122.4M trainable" and "410 =
  60 layers x 7 - 10 missing v_proj"; its Part C (accum 16, max_len 12,288, 1 epoch) assumed
  per-turn samples. No outputs saved. — [notebooks/gemma4_tuning.ipynb cells 0–16](notebooks/gemma4_tuning.ipynb)
- Plan's hardware reasoning: one 80 GB card at most, "no bf16 training of the 31B model (62 GB of
  weights alone)", so LoRA over a 4-bit base. — [progress/v3_endgame_plan.md §1.2](progress/v3_endgame_plan.md)
- Held-out loss of the shipped epoch: 0.0995. — [progress/experiment_runs.md V3 table](progress/experiment_runs.md); [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)

### Inferences
- The direct "train on the served w4a16 weights" path (plan O2 best case) appears to have been
  abandoned in favour of Unsloth over a 4-bit relative of the base (the Unsloth notebook calls it
  the "plan O2 fallback"); whether PEFT trained on compressed-tensors at all is not recorded.
- Effective batch was 4 *sequences*, each holding ~14 assistant calls, i.e. ~56 assistant turns
  per optimizer step, not the plan's ~16 turns; 2 epochs ≈ 32 optimizer steps, ~1.47 M tokens seen.
- The committed notebook is probably not the exact final configuration (base name and epoch count
  disagree with the logs); the report should cite the logs (QAT-base, epoch 2 of 3) and flag this.

### Gaps
- No training/eval loss curve, smoke-test tokens/s, peak memory, wall time, GPU type actually used
  or Colab units spent are stored in the repo (notebook outputs absent; Drive checkpoints not in
  repo). A loss-curve figure cannot be produced from repo data.
- Train loss per epoch and the held-out losses of epochs 1 and 3 are not recorded.

## Q4. Adapter plumbing and validation (Lora_0 zero adapter, applied-adapter check)

### Takeaway
A zero-effect adapter (Lora_0, B = 0) was built on CPU from the model config with exactly the
format Lora_1 would use, frozen into a manifest, and a checker enforces that any trained adapter
matches it. Serving parity via vLLM `prompt_logprobs` crashed the Kaggle server, so adapter
application was verified by 1-token teacher forcing (base 0.1226 vs adapter 0.0589 loss, both 98%
greedy match). No LB or local result for Lora_0 is recorded.

### Cited Findings
- Lora_0 rationale: "With B = 0 the second term is exactly zero, so a bundle with this adapter must
  behave like the same bundle without it. What it does exercise is the whole adapter path on the
  real server: file format, key names, target modules, rank limit, vLLM's LoRA kernels and their
  speed cost." Built on the `meta` device from `config.json` only; A initialised with PEFT's
  kaiming-uniform, B zeros, fp32; `base_model_name_or_path` set to `gemma-4-31b-it-qat-w4a16-ct`;
  target regex `.*\.language_model\..*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)`
  (keeps LoRA off the vision tower, whose `q_proj` etc. are wrapper modules). — [tuning/build_zero_adapter.py](tuning/build_zero_adapter.py)
- Plan text said rank-8 for O1; the script and manifest use r = 16 / alpha 32 to match Lora_1. —
  [progress/v3_endgame_plan.md O1](progress/v3_endgame_plan.md) vs [tuning/build_zero_adapter.py](tuning/build_zero_adapter.py)
- `tuning/lora0_manifest.json`: `adapter_config` (PEFT 0.22.0, r 16, alpha 32, dropout 0.05,
  use_rslora false, use_dora false, task CAUSAL_LM) + 820 tensor shapes (e.g. layer-0 down_proj
  A [16, 21504], B [5376, 16]). — [tuning/lora0_manifest.json](tuning/lora0_manifest.json)
- `tuning/check_adapter.py` passes only if the adapter's config equals Lora_0's, tensor names and
  shapes match exactly, and no B matrix is all-zero; then runs the bundle audit. Its usage string
  names `submission_v3_lora1_run1`, not the archived `submission_v3_run1_lora16`. — [tuning/check_adapter.py](tuning/check_adapter.py)
- Lora_0 bundle `submission_logs/submission_lora0_run1` = `0.17_run1` bundle + `adapter:
  main_lora` (only diff), i.e. thinking 2048, 50 calls / 75 turns / 7 min; adapter files dated
  Nov 25; bundle 467 MB on disk. — `diff -r` vs [submission_logs/submission_0.17_run1](submission_logs/submission_0.17_run1)
- No experiment log, trace folder, debrief or `experiment_runs.md` row exists for Lora_0; no LB
  score for it is recorded. — `experiment_logs/` listing; grep over repo `.md/.py/.ipynb/.yaml`
- Server-side check (memory note dated 2026-11-28): a `/v1/completions` request with
  `prompt_logprobs` (even a 3.8k-token prompt) "crashed EngineCore and killed the server";
  "Memory and latency say nothing about whether an adapter is applied." Working method:
  `max_tokens: 1`, `logprobs: 20`, `return_tokens_as_token_ids: true`, prompt = held-out SFT
  tokens[:i] at ~100 loss-mask positions, base id vs `main_lora`. "Lora_1 (QAT base, epoch 2) gave
  base 0.1226 vs adapter 0.0589, both 98% greedy match: applied correctly." — memory `adapter-applied-check.md`
- Debrief repeats: "Adapter applied on the server: verified before the run (held-out
  teacher-forced loss 0.1226 base vs 0.0589 `main_lora`)". — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- vLLM serving config in the harness: `enable_lora=True`, `max_loras=8`, `max_lora_rank=128`,
  TP 4, `gpu_memory_utilization=0.80`, `max_model_len=32768`; adapters registered via
  `--lora-modules`. — [progress/competition_harness.md §3.1, §3.4](progress/competition_harness.md)
- Unsloth notebook's spike-free check (gemma4_tuning.ipynb cell 11): "B = 0 changes nothing" (max
  |Δlogit| must be 0), loss path equals model logits, gradients flow to B; cell 16 checks the
  bf16-rounding cost of the adapter. No outputs saved. — [notebooks/gemma4_tuning.ipynb](notebooks/gemma4_tuning.ipynb)

### Inferences
- Two held-out numbers exist and measure different things: 0.0995 = Trainer eval loss at epoch 2
  (full held-out sequences, training stack); 0.0589 = server-side 1-token teacher-forced loss at
  ~100 positions (vs 0.1226 base). The report should not mix them.
- A 98% greedy match for both base and adapter means the adapter barely changes the argmax token
  on its own data distribution; the loss halving reflects sharper confidence, not different
  choices, which is consistent with the null behaviour result in Q5.
- The planned O2 parity test (training-stack vs vLLM per-token log-probs) was replaced by the
  adapter-applied check; true training/serving numerical parity (NF4/QAT-q4_0 training base vs
  w4a16 serving base, template/prompt) was therefore never measured.

### Gaps
- Whether Lora_0 was ever submitted to the LB, whether it loaded, and its speed cost: not recorded.
- vLLM LoRA settings used locally (`max_lora_rank`, `max_loras`, `gpu_memory_utilization`) are
  explicitly "Not archived" per the debrief.

## Q5. Results: v3_run1_lora16 vs parent, mechanisms

### Takeaway
On the 87 solvable dev tasks, Lora_1 resolved 33/87 (0.379) vs parent `0.17_run4` 35/87 (0.402):
+4 / −6 flips, McNemar p = 0.754 (noise), but 13% slower per task, with 11 more session timeouts
and a later first edit. It even lost on its own training tasks (31 → 27). It was not LB-submitted
because +13% projects ~12.7–12.8 h for 129 tasks, over the 12 h cap.

### Cited Findings
- Bundle `submission_v3_run1_lora16` = `0.17_run4` bundle + `adapter: main_lora` (the only diff in
  `agent.yaml`, prompt identical, eval config 60 calls / 80 turns / 7 min / 300 s, thinking 1024,
  temperature 0.2, top_k 64, top_p 0.95, max output 8192); it also carries leftover
  `sub_agents/code_analyzer.yaml` and `prompts/analyzer.md` not in the run4 bundle. — `diff -r` vs [submission_logs/submission_0.17_run4](submission_logs/submission_0.17_run4); [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Parent: "V1 `0.17_run4` (Run C prompt + config); the only change is `adapter: main_lora`". —
  [progress/experiment_runs.md V3 table](progress/experiment_runs.md)
- Raw run (computed, `experiment_logs/experiment_v3_run1_lora16.parquet`): 87 rows (rich 48,
  fastapi 33, requests 5, httpx 1), resolved 33 → 0.379; this run contains only the solvable tasks,
  so raw = solvable-only. 34 rows have error "Agent exceeded session timeout (7.0 min)".
  Mean solve_time 344.5 s (median 419.6 s), total 8.33 h; mean tool calls 31.0; 16 empty patches.
- Parent on same 87 (computed, `experiment_0.17_run4.parquet`): 35 resolved (0.402), mean
  solve_time 304.9 s (median 346.5), 7.37 h, 30.3 tool calls, 13 empty patches, 23 timeouts.
  Parent on all 129: 35 resolved (0.271), 11.29 h. Ratio of mean solve time 1.13; 11.29 h × 1.13 =
  12.76 h projected for 129 tasks.
- env_broken definition in the analyzer: pooled over all `experiment_logs/*.parquet`, a task is
  env_broken if some run's `test_output_tail` shows a missing third-party module (`No module named
  'X'`, X not a repo package) or ≥ 100 errors (`ENV_BROKEN_ERRORS = 100`, "mass_errors"), **and no
  run ever resolved it**. Computed: 42 tasks = 34 `missing_module` (all fastapi) + 8 `mass_errors`
  (all requests); none of the 87 eval tasks is env_broken. — [src/rethinking_deeply/trace_analysis.py L50, L60–98](src/rethinking_deeply/trace_analysis.py)
- `uv run rethinking-deeply compare 0.17_run4 v3_run1_lora16` (computed): all 87: parent 0.402,
  child 0.379, both 29, gained 4, lost 6, neither 48, net −2, p_mcnemar 0.754; fastapi (33) 0.545 →
  0.515 (+2/−3); rich (48) 0.333 → 0.312 (+2/−3); requests (5) 0.2 → 0.2; httpx (1) 0 → 0.
  Failure-mode shift: resolved 35 → 33, right_file_wrong_fix 19 → 21, no_patch 13 → 17,
  partial_files 13 → 10, wrong_file 6 → 6, right_file_import_error 1 → 0. The tool's "config diff"
  printed an empty frame (it does not surface the `adapter` field).
- Flips: gained `fastapi_14419`, `fastapi_14616` (both no_patch/timeout in run4), `rich_3777`
  (partial_files), `rich_3480` (right_file_wrong_fix); lost `fastapi_15589`, `fastapi_14851`,
  `fastapi_9425`, `rich_3506` (all → no_patch, session_timeout), `rich_3772` (→ right_file_wrong_fix,
  timeout), `rich_3278` (→ right_file_wrong_fix, submitted). — compare output; [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Trained vs untrained (computed; debrief agrees): 37 trained tasks run4 31 → V3 27 (+2/−6);
  50 untrained 4 → 6 (+2/−0). All 6 losses are trained tasks. Debrief: both untrained gains are
  tasks resolved in only 2 of 9 runs, "luck-level". — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Mechanism table (debrief, same 87 tasks, Run4 → V3): session timeouts 23 → 34 (+11); never
  edited 13 → 17; median call of first source edit 12.5 → 16.0; median time of first edit 143 s →
  159 s; LLM calls per task 32.5 → 32.6; output tokens per task 8,355 → 8,709 (+4%); model time per
  1k output tokens 34.2 s → 37.3 s (+9%); agent time per task 291 s → 329 s (+13%); tool misuse
  2.1% → 2.1%. Re-checked: timeouts 23/34, first-edit-call median 12.5/16.0, agent time mean
  290.8/328.6 s (computed from `analysis_logs/tasks_*.parquet`); compactions per task 1.3 in both.
  — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Debrief mechanisms: (1) "LoRA serving overhead, about +9% per output token ... it applies to
  every call whatever the adapter learned"; (2) "The adapter explores longer before editing ... 5
  of the 6 lost tasks never edited (4 of them ended on the clock with no patch). In this run, a first
  edit by call 10 resolves 68% of tasks; after call 15 it resolves 27–30%"; (3) it did not keep its
  own training tasks. "So the SFT moved the loss (held-out 0.12 → 0.06) without moving behaviour in
  a useful direction, and the serving cost converted directly into timeouts." Verdict: "Lora_1 is
  not ahead: −2 net ... and it is 13% slower." — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- LB: "Do not submit this bundle to the LB" (projected ~12.7 h > 12 h cap). — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md); [progress/experiment_runs.md](progress/experiment_runs.md)
- Context from other parents (on a 30-task subset, `analysis_logs/solvable_history.parquet`):
  run2 → lora16 +4/−3, run3 → lora16 +2/−4, run4 → lora16 +4/−5; expected discordant pairs between
  two independent runs 6.6. On the Run5 30-task set V3 scored 11/30 vs run4 14/30. — [research_notes/Run7 temperature trace review/outcomes_and_timing.md](research_notes/Run7%20temperature%20trace%20review/outcomes_and_timing.md); [research_notes/Run5 stall rule trace review/outcomes_and_timing.md](research_notes/Run5%20stall%20rule%20trace%20review/outcomes_and_timing.md)

### Inferences
- The eval is contaminated: 37/87 eval tasks are training tasks (dev set reused because no OOD
  set was built). Contamination should have favoured the adapter; it lost there instead (−4 net on
  trained tasks), which strengthens the "no useful behaviour change" conclusion.
- The resolution change is within noise (p = 0.75; 10 discordant pairs vs ~6.6 expected between
  any two independent runs), but the timing change is systematic (+9% per output token is a
  serving-path cost that any LoRA would pay on L4 with this harness), so under a fixed wall clock
  the adapter starts with a handicap it must out-learn.
- Inconsistency to flag: debrief "Never edited" 13 → 17 vs computed empty-patch counts 13 → 16
  (the analyzer's `no_patch` mode includes one task whose patch was non-empty but non-source,
  presumably); debrief "61 train traces from 37 tasks" vs jsonl train set covering 36 tasks
  (`rich_2943` is held-out only), though `trained_task_ids.txt` lists 37.

### Gaps
- No LB score for any adapter bundle exists. No Lora_0 experiment log exists.
- No per-epoch comparison (e.g. epoch 1 or 3 served) was run, so the epoch choice is untested.

## Q6. Compute budget and how it shaped decisions

### Takeaway
Kaggle 4×L4 quota (18 + 45 quota-h, drained 2×, ≈ 31.5 wall-h) was reserved for evaluation and
Colab (100 + 100 units) for training. The budget ruled out full-dev-set evals in the plan (~24
quota-h each), forced QLoRA on one 80 GB card, and set the per-task clock; in practice the single
V3 eval used the 87-task solvable subset (~8.3 h of solve time).

### Cited Findings
- As of 2026-11-23: Kaggle 4×L4 quota 18 h (week 1) + 45 h (week 2), 2× drain → ~31.5 wall-hours;
  Colab 100 units for November + 100 from 1 Dec. "Never plan local 129-task dev runs (~24 quota-h
  each); use the 55-task eval set (~10.6 quota-h per run) and free LB submissions". — memory
  `compute-budget.md`; [progress/v3_endgame_plan.md §1.1](progress/v3_endgame_plan.md)
- One 55-task eval run ≈ 55 × ~5.5 min + ~20 min vLLM start ≈ 5.3 wall-h ≈ 10.6 quota-h; wall time
  per evaluated task ~5.5 min (`vanilla_run3`: 11.90 h / 126 tasks). — [progress/v3_endgame_plan.md §0, §1.1](progress/v3_endgame_plan.md)
- Colab plan: A100 ≈ 12 units/h assumed ("check the runtime menu") → ~8 A100-h in November;
  budget lines: spike 12 units, `lora_run1` SFT 25–30, `lora_run2` DPO 30–35, reserve 20 (total
  ~100); token-budget rule max SFT tokens = measured tokens/s × 8,000 s, with throughput assumed
  ~600–1,000 tokens/s "and replace with the O2 measurement". December units reserved for the
  offloaded O7 slot. — [progress/v3_endgame_plan.md §1.2](progress/v3_endgame_plan.md)
- LB submissions assumed free in quota terms ("confirm on Day 0"); the daily submission limit
  rations them. — [progress/v3_endgame_plan.md §1](progress/v3_endgame_plan.md)
- 12 h total evaluation cap: "Run4 took 11.29 h for 129 tasks at 7 min"; this cap is why a 13%
  slowdown disqualified the adapter bundle from the LB. — [progress/experiment_runs.md](progress/experiment_runs.md); [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Endgame local runs (Run5, Run7 on 30-task subsets) budgeted "~25 quota-h ≈ 12.5 wall-h". —
  [progress/experiment_runs.md](progress/experiment_runs.md)

### Inferences
- The V3 eval's 8.33 h of summed solve time plus server start is roughly 8.7 wall-h ≈ 17 quota-h at
  2× drain (estimate, not logged) — more than one planned OOD run, and it replaced the planned OOD
  baseline + adapter pair.
- The SFT set (0.73 M tokens/epoch) is far below the plan's ~4–5 M-token SFT budget, so training
  compute was not the binding constraint; data volume (37 tasks with usable successes) was.

### Gaps
- Actual Colab units/GPU-hours spent, GPU type, and remaining Kaggle quota after the V3 run are not
  recorded. Whether LB submissions really consume no notebook quota is not confirmed in any file.

## Q7. Open issues and unfinished work relevant to V3

### Takeaway
The adapter line was dropped after one SFT adapter; DPO, the OOD eval set, the parity test, the
Lora_0 LB check record, the training logs, and several bundle-hygiene items remain open.

### Cited Findings
- Not archived for the V3 run: vLLM LoRA settings and compaction settings; the archived bundle still
  holds `sub_agents/code_analyzer.yaml` and `prompts/analyzer.md` ("Delete them in any future
  bundle"). — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Fix backlog items that bear on V3 data/eval: "42 of 129 dev tasks cannot pass locally ... Check
  whether the Kaggle evaluator has these packages before treating the LB and local rates as
  comparable" (open); "No replicate run exists ... run one bundle twice to measure the noise floor"
  (open); "edit_file argument corruption ... 108/404 `edit_file` calls (27%) are rejected by ADK" in
  `0.17_run3` (open; the SFT window stops at the first such rejected call, `bad_call`); "Fixed
  stratified tuning / validation split" (open); `config_diff` "still returns an empty frame silently
  when a bundle is missing" (open). — [progress/fix_backlog.md](progress/fix_backlog.md)
- Plan objectives with no artefact: O2 parity test (replaced by the adapter-applied check), O3 OOD
  eval set, O6 `lora_run2` DPO+NLL, O7 hinted/slow-generation positives, O8 adapter cap-10 variant;
  O4 tier 3 (faithful reasoning) "not applied"; objective 1b up-weighting not applied (all weights
  1.0). — [progress/v3_endgame_plan.md](progress/v3_endgame_plan.md); [tuning/build_sft_data.py](tuning/build_sft_data.py); lora1_sft.jsonl
- Offloaded list (beyond budget): KTO on unpaired never-solved failures, step-level contrast (IPR),
  online RL (GRPO / SWE-RL, "thousands of 7-minute rollouts, hundreds of GPU-hours"), teacher-model
  trajectories (rules unchecked). — [progress/v3_endgame_plan.md §6](progress/v3_endgame_plan.md)
- Repo state: `tuning/` and `notebooks/gemma4_tuning.ipynb` are untracked in git; only the Unsloth
  notebook was committed. — `git status`
- LB endgame (as of 30 Nov): `V1_run6` (Run4 prompt at 8 min) "Submitted; result pending";
  `V1_run7`–`V1_run9` planned. — [progress/experiment_runs.md](progress/experiment_runs.md)

### Inferences
- Limitations to state in the report: (a) on-policy, single-round RFT from 37 tasks cannot exceed
  the ~0.51 solved-at-least-once ceiling and here did not even move pass@1; (b) only the
  pre-compaction window could be rebuilt, so the edit/verify/submit phase of long traces is
  under-represented; (c) train/serve mismatch in prompt (run1 vs run4), tool declarations
  (placeholder, ~409 tokens short) and base weights (4-bit Unsloth/QAT-q4_0 vs w4a16 CT); (d) eval
  contaminated with training tasks and no OOD set; (e) single run, no repeat, no LB number; (f) LoRA
  serving overhead (+9% per output token) under a hard 12 h cap is a structural tax.
- Future work implied by the sources: OOD eval set from the same repos; exact tool declarations
  and the shipped prompt in rendering; compaction-aware sample reconstruction (needs the summary
  text logged); DPO/RPO on same-task pairs; hinted generation for never-solved tasks; testing
  whether the overhead shrinks with a smaller rank or fewer target modules (not measured).

### Gaps
- Final submissions actually selected on Kaggle and their LB/private scores are not in the repo as
  of the last commit (2026-11-30).

## Q8. Figures and tables that best represent this phase

### Takeaway
Data exists in the repo for a curation funnel, a data-composition table, a plan-vs-actual
hyperparameter table, a Run4-vs-V3 mechanism table, a flip table with trained/untrained split, and
a wall-time projection vs the 12 h cap. A training loss curve cannot be drawn from repo data.

### Cited Findings
- Curation funnel 537 → 345 → 147 → 130 → 126 → 116 → 112 → 65 traces (87 → 87 → 43 → 40 → 40 →
  37 → 37 → 37 tasks). — analysis_logs/lora1/curation_v1.parquet (computed)
- Data composition: by run (6/4/22/17/16), by repo (rich 36 / fastapi 29), stop reasons, tokens
  and loss tokens, length distribution (p50 13,198, max 15,581). — curation_v1.parquet,
  lora1_sft.jsonl (computed)
- Hyperparameters plan vs actual: rank 16 / alpha 32 both; dropout 0.05 planned vs 0 trained
  (0.05 in config); 1 epoch planned vs epoch 2 (of 3, notebook says 5) shipped; batch ~16 turns
  planned vs 1 × 4 sequences; LR 1e-4 cosine both; base w4a16 planned vs 4-bit Unsloth relative. —
  [progress/v3_endgame_plan.md O5](progress/v3_endgame_plan.md); [notebooks/gemma4_unsloth_lora1.ipynb](notebooks/gemma4_unsloth_lora1.ipynb); [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md)
- Mechanism table and flip table — [experiment_debrief/trace_v3_run1_lora16.md](experiment_debrief/trace_v3_run1_lora16.md); `rethinking-deeply compare` output (computed)
- Per-task first-edit call vs resolved (debrief: ≤ call 10 → 68% resolved; > 15 → 27–30%) can be
  plotted from `analysis_logs/tasks_v3_run1_lora16.parquet` (`first_edit_call`, `resolved`).

### Inferences
- Suggested set: (1) funnel bar chart; (2) 2×2 paired-flip matrix (both 29 / gained 4 / lost 6 /
  neither 48) split by trained/untrained; (3) side-by-side mechanism bars (timeouts, first-edit
  call, s per 1k output tokens, agent time); (4) wall-time bar: Run4 11.29 h vs V3 projected
  12.76 h against the 12 h line; (5) small table of the adapter-applied check (base 0.1226 vs
  adapter 0.0589, 98% greedy match both).

### Gaps
- Training/held-out loss curves and per-epoch losses: not available in the repo (notebook outputs
  absent); would need the Colab Drive `trainer_state.json`.
