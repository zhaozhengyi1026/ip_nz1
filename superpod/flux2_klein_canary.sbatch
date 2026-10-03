#!/usr/bin/env bash
#SBATCH --job-name=flux2-klein-canary
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export FLUX_CANARY_OUTPUT="$base_dir/ip_nz1/artifacts/flux2-klein-canary-$SLURM_JOB_ID"
export FLUX_CANARY_DEPS="$base_dir/ip_nz1/artifacts/flux2-klein-deps-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
test ! -e "$FLUX_CANARY_DEPS"
python -m pip install --no-deps --target "$FLUX_CANARY_DEPS" diffusers==0.40.0 safetensors==0.8.0
export PYTHONPATH="$FLUX_CANARY_DEPS${PYTHONPATH:+:$PYTHONPATH}"
python - <<'PY'
import json
from importlib.metadata import version
from diffusers import Flux2KleinPipeline
from packaging.version import Version
assert Version(version('huggingface-hub')) >= Version('1.23.0')
assert version('diffusers') == '0.40.0'
assert version('safetensors') == '0.8.0'
print(json.dumps({k: version(k) for k in ['torch','transformers','diffusers','safetensors','huggingface-hub']}),flush=True)
PY
python scripts/run_flux2_klein_canary.py --output "$FLUX_CANARY_OUTPUT"
RUN
