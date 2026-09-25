#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: $0 ARTIFACT_DIRECTORY" >&2
  exit 2
fi

artifact_dir=$1
mkdir -p "$artifact_dir"

date -Is > "$artifact_dir/timestamp.txt"
hostname > "$artifact_dir/hostname.txt"
uname -a > "$artifact_dir/uname.txt"

if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi -L > "$artifact_dir/nvidia-smi-list.txt"
  nvidia-smi --query-gpu=index,name,uuid,memory.total,driver_version \
    --format=csv,noheader > "$artifact_dir/nvidia-smi-query.csv"
else
  echo "nvidia-smi not found" > "$artifact_dir/nvidia-smi-error.txt"
  exit 3
fi

python --version > "$artifact_dir/python-version.txt" 2>&1
python - <<'PY' > "$artifact_dir/python-gpu.json"
import json

try:
    import torch
except Exception as exc:
    print(json.dumps({"torch_import_error": repr(exc)}, indent=2))
    raise SystemExit(4)

result = {
    "torch_version": torch.__version__,
    "cuda_available": torch.cuda.is_available(),
    "torch_cuda_version": torch.version.cuda,
    "cudnn_version": torch.backends.cudnn.version(),
    "device_count": torch.cuda.device_count(),
    "devices": [],
}
for index in range(torch.cuda.device_count()):
    properties = torch.cuda.get_device_properties(index)
    result["devices"].append(
        {
            "index": index,
            "name": properties.name,
            "total_memory_bytes": properties.total_memory,
            "bf16_supported": torch.cuda.is_bf16_supported(),
            "compute_capability": list(torch.cuda.get_device_capability(index)),
        }
    )
print(json.dumps(result, indent=2))
if not result["cuda_available"]:
    raise SystemExit(5)
PY

df -Pk "$artifact_dir" > "$artifact_dir/storage-df.txt"
python - <<'PY' > "$artifact_dir/environment-safe.json"
import json
import os

safe_names = (
    "CUDA_VISIBLE_DEVICES",
    "CONDA_DEFAULT_ENV",
    "SLURM_JOB_ID",
    "SLURM_JOB_NAME",
    "SLURM_JOB_PARTITION",
    "SLURM_JOB_GPUS",
    "SLURM_CPUS_PER_TASK",
    "SLURM_MEM_PER_NODE",
)
print(json.dumps({name: os.environ.get(name) for name in safe_names}, indent=2))
PY

echo "preflight artifacts written to $artifact_dir"
