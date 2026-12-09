#!/usr/bin/env bash
#SBATCH --job-name=geneval2-smoke
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:30:00
#SBATCH --output=Temp/runs/20261019/geneval2-cluster-smoke-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-cluster-smoke-%j.err

set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GE2_RUN="$PWD/Temp/runs/20261019/geneval2-cluster-smoke-$SLURM_JOB_ID"
export GE2_PANEL="$PWD/Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json"
mkdir "$GE2_RUN"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
export TEMP="$GE2_RUN/tmp"
export TMP="$TEMP"
export TMPDIR="$TEMP"
export PIP_CACHE_DIR="$GE2_RUN/pip-cache"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TEMP" "$PIP_CACHE_DIR"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
# Isolated overlay, never upgrade the historical environment in place.
python -m pip install --no-deps --target "$GE2_RUN/score-deps" \
 transformers==4.57.0 tokenizers==0.22.1 huggingface-hub==0.36.0
export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269"
python scripts/generate_geneval2_smoke.py --panel "$GE2_PANEL" --output "$GE2_RUN/generation"
export PYTHONPATH="$GE2_RUN/score-deps"
python -c 'import transformers; assert transformers.__version__ == "4.57.0"'
python scripts/run_geneval2_scores.py --panel "$GE2_PANEL" \
 --manifest "$GE2_RUN/generation/manifest.json" --image-root "$GE2_RUN/generation" \
 --output "$GE2_RUN/scoring" --check-only
python scripts/run_geneval2_scores.py --panel "$GE2_PANEL" \
 --manifest "$GE2_RUN/generation/manifest.json" --image-root "$GE2_RUN/generation" \
 --output "$GE2_RUN/scoring"
# Replaying a completed run must not load a model or make additional inference calls.
python scripts/run_geneval2_scores.py --panel "$GE2_PANEL" \
 --manifest "$GE2_RUN/generation/manifest.json" --image-root "$GE2_RUN/generation" \
 --output "$GE2_RUN/scoring" --resume
RUN
