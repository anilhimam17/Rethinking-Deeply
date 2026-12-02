"""Builds Lora_0: a PEFT LoRA adapter for gemma-4-31b-it-qat-w4a16-ct whose B matrices are zero.

A LoRA layer computes  y = W x + (alpha / r) * B (A x).  With B = 0 the second term is exactly
zero, so a bundle with this adapter must behave like the same bundle without it. What it does
exercise is the whole adapter path on the real server: file format, key names, target modules,
rank limit, vLLM's LoRA kernels and their speed cost.

No model weights are needed. Only the shapes matter, and they come from config.json. The model
is built on the `meta` device (shapes without memory), PEFT attaches LoRA layers to it, and the
resulting key names and shapes are filled with real tensors and saved.

Keep LORA_KWARGS identical to what Lora_1 will train with: Lora_0 is only a valid smoke test if
the trained adapter has the same format.

Usage:
    uv run --no-project --with torch --with "transformers>=5.5" --with peft --with safetensors \
        python tuning/build_zero_adapter.py <config.json> <out_dir>
"""

import json
import math
import sys
from pathlib import Path

import torch
from peft import LoraConfig, TaskType, get_peft_model, get_peft_model_state_dict
from safetensors.torch import save_file
from transformers import AutoConfig, AutoModelForImageTextToText

# Same settings Lora_1 trains with (plan O5): rank 16, alpha 32, the 7 language-model linears.
# The regex keeps LoRA off the vision tower, whose q_proj/k_proj/... are wrapper modules that
# PEFT cannot adapt (the real Linear sits one level down, at `q_proj.linear`).
TARGET_REGEX = r".*\.language_model\..*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"
LORA_KWARGS = dict(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,      # training-only; vLLM ignores it
    use_rslora=False,       # plain alpha / r scaling: one less thing for vLLM to get right
    bias="none",
    target_modules=TARGET_REGEX,
    task_type=TaskType.CAUSAL_LM,
)


def main(config_path: str, out_dir: str) -> None:
    config_file = Path(config_path)
    config = AutoConfig.from_pretrained(config_file.parent)
    # The checkpoint's quantization only changes how base weights are stored. LoRA shapes depend
    # on the logical (in_features, out_features) of each Linear, which the plain config gives.
    if hasattr(config, "quantization_config"):
        del config.quantization_config

    with torch.device("meta"):
        model = AutoModelForImageTextToText.from_config(config)
    peft_model = get_peft_model(model, LoraConfig(**LORA_KWARGS))

    shapes = {k: tuple(v.shape) for k, v in get_peft_model_state_dict(peft_model).items()}

    torch.manual_seed(0)
    tensors = {}
    for key, shape in shapes.items():
        if "lora_A" in key:
            a = torch.empty(shape, dtype=torch.float32)
            torch.nn.init.kaiming_uniform_(a, a=math.sqrt(5))     # PEFT's default A init
            tensors[key] = a
        elif "lora_B" in key:
            tensors[key] = torch.zeros(shape, dtype=torch.float32)  # the zero-effect part
        else:
            raise ValueError(f"unexpected adapter key: {key}")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    save_file(tensors, out / "adapter_model.safetensors", metadata={"format": "pt"})
    peft_config = peft_model.peft_config["default"]
    peft_config.base_model_name_or_path = "gemma-4-31b-it-qat-w4a16-ct"  # not the local path
    peft_config.inference_mode = True                                    # as PEFT writes on save
    peft_config.save_pretrained(out)

    # Report what was built.
    n_params = sum(t.numel() for t in tensors.values())
    size_mb = (out / "adapter_model.safetensors").stat().st_size / 1e6
    adapted = sorted({k.split(".lora_")[0] for k in tensors})
    per_kind: dict[str, int] = {}
    for name in adapted:
        kind = name.rsplit(".", 1)[-1]
        per_kind[kind] = per_kind.get(kind, 0) + 1
    print(f"adapted modules: {len(adapted)}  by kind: {per_kind}")
    print(f"LoRA params: {n_params / 1e6:.1f} M   file: {size_mb:.0f} MB")
    print("example keys:")
    for k in list(tensors)[:4] + [k for k in tensors if ".layers.5.self_attn" in k]:
        print(f"  {k}  {tuple(tensors[k].shape)}")   # layer 5 = first full-attention layer
    assert all(t.abs().sum() == 0 for k, t in tensors.items() if "lora_B" in k)
    print("config:", json.dumps(json.loads((out / "adapter_config.json").read_text()), indent=1)[:600])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
