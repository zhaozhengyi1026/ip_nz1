#!/usr/bin/env bash
set -euo pipefail

work_dir=/scratch/mscbdtspod2026/zzhaodn/ip_nz1
env_dir=/scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508
cache_dir=/scratch/mscbdtspod2026/zzhaodn/huggingface

mkdir -p "$(dirname "$env_dir")" "$cache_dir"

if [[ ! -x "$env_dir/bin/python" ]]; then
  python -m venv --system-site-packages "$env_dir"
fi

source "$env_dir/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$work_dir/superpod/requirements-smoke.txt"

python - <<'PY'
import json
import torch
import transformers
import huggingface_hub

print(json.dumps({
    "torch": torch.__version__,
    "transformers": transformers.__version__,
    "huggingface_hub": huggingface_hub.__version__,
    "cuda_available": torch.cuda.is_available(),
}, indent=2))
PY

python -m pip freeze > "$work_dir/artifacts/pip-freeze-setup.txt"
