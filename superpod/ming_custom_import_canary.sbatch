#!/usr/bin/env bash
#SBATCH --job-name=ming-custom-import
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:20:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export MING_IMPORT_OUTPUT="$PWD/artifacts/ming-custom-import-$SLURM_JOB_ID"
test ! -e "$MING_IMPORT_OUTPUT"
mkdir "$MING_IMPORT_OUTPUT"
export TMPDIR="$MING_IMPORT_OUTPUT"
source "$PWD/artifacts/ming-dependency-install-642321/venv/bin/activate"
git clone --no-checkout https://github.com/inclusionAI/Ming-Image.git "$MING_IMPORT_OUTPUT/source"
git -C "$MING_IMPORT_OUTPUT/source" checkout --detach 3515cd7b1e3049fc517eed7d35020251cd06519a
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$MING_IMPORT_OUTPUT/source"
python - <<'PY'
import hashlib, json, os, time
from pathlib import Path
started = time.perf_counter()
import torch
import modeling_bailingmm2, processing_bailingmm2, qwen2_5_vit
from modeling_bailingmm2 import BailingMM2NativeForConditionalGeneration
from processing_bailingmm2 import load_bailingmm2_processor
from diffusion.generator import ImageGenerator
out = Path(os.environ['MING_IMPORT_OUTPUT'])
receipt = dict(import_seconds=time.perf_counter()-started,
    code_revision='3515cd7b1e3049fc517eed7d35020251cd06519a',
    model_weights_downloaded=False,model_instantiated=False,
    native_vision_rmsnorm=qwen2_5_vit.te is None,cuda_available=torch.cuda.is_available(),
    source_sha256={str(p.relative_to(out/'source')):hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (out/'source').rglob('*.py')})
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
PY
