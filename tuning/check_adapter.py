"""Checks a trained adapter before it goes into a bundle.

Passes only if the adapter has exactly Lora_0's tensor names, shapes and adapter_config (so the
server loads it the way it loads Lora_0), and its B matrices are not zero (so it is not Lora_0).
Then audits the bundle that holds it.

Usage:
    uv run python tuning/check_adapter.py submission_logs/submission_v3_lora1_run1
"""

import json
import sys
from pathlib import Path

from safetensors import safe_open

from rethinking_deeply.submission import audit_bundle, load_bundle

MANIFEST = json.loads((Path(__file__).with_name("lora0_manifest.json")).read_text())


def main(bundle_dir: str) -> None:
    adapter = Path(bundle_dir) / "adapters" / "main_lora"
    cfg = json.loads((adapter / "adapter_config.json").read_text())
    assert cfg == MANIFEST["adapter_config"], "adapter_config.json differs from Lora_0's"

    with safe_open(adapter / "adapter_model.safetensors", "pt") as f:
        keys = set(f.keys())
        missing, extra = set(MANIFEST["shapes"]) - keys, keys - set(MANIFEST["shapes"])
        assert not missing and not extra, f"missing {sorted(missing)[:3]}, extra {sorted(extra)[:3]}"
        bad = [k for k in keys if list(f.get_slice(k).get_shape()) != MANIFEST["shapes"][k]]
        assert not bad, f"shape mismatch: {bad[:3]}"
        b_zero = [k for k in keys if "lora_B" in k and f.get_tensor(k).abs().sum() == 0]
        b_norm = sum(f.get_tensor(k).float().norm().item() for k in keys if "lora_B" in k)
    assert not b_zero, f"{len(b_zero)} B matrices are all zero (e.g. {b_zero[0]})"

    size_mb = (adapter / "adapter_model.safetensors").stat().st_size / 1e6
    print(f"adapter OK: {len(keys)} tensors match Lora_0, sum of |B| norms {b_norm:.2f}, {size_mb:.0f} MB")
    warnings = audit_bundle(load_bundle(Path(bundle_dir)))
    print("bundle audit:", warnings or "clean")


if __name__ == "__main__":
    main(sys.argv[1])
