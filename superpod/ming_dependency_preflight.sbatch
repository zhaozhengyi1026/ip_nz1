#!/usr/bin/env bash
#SBATCH --job-name=ming-deps-preflight
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
# Dependency resolution only: no Ming weights or custom model execution.
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
preflight_dir="$base_dir/ip_nz1/artifacts/ming-dependency-preflight-$SLURM_JOB_ID"
test ! -e "$preflight_dir"
mkdir "$preflight_dir"
export TMPDIR="$preflight_dir"
export PIP_CACHE_DIR="$base_dir/pip-cache-ming310"
# The host's Python 3.10 was verified on the login node; fail explicitly if
# the allocated compute node differs. Never fall back to the shared VLM env.
test -x /usr/bin/python3.10
/usr/bin/python3.10 -m venv "$preflight_dir/venv"
source "$preflight_dir/venv/bin/activate"
python -m pip install --only-binary=:all: --index-url https://pypi.org/simple 'pip==26.2'
python -m pip install --dry-run --only-binary=:all: \
 --report "$preflight_dir/resolution.json" \
 torch==2.4.0 torchvision==0.19.0 transformers==4.57.1 diffusers==0.36.0 \
 accelerate==1.13.0 safetensors==0.7.0 tokenizers==0.22.2 \
 huggingface-hub==0.34.0 peft==0.17.0 numpy==1.23.1 Pillow==10.4.0 \
 requests==2.32.3 tqdm==4.67.1 typing-extensions==4.15.0
python - <<'PY'
import json, platform, os
from pathlib import Path
work = Path(os.environ['TMPDIR'])
report = json.loads((work/'resolution.json').read_text())
receipt = dict(python=platform.python_version(),
    packages=[dict(name=item['metadata']['name'],version=item['metadata']['version'])
              for item in report['install']],
    optional_transformer_engine_omitted=True,
    dependencies_installed=False, custom_model_code_executed=False,
    model_weights_downloaded=False, runtime_compatibility_certified=False)
(work/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
PY
