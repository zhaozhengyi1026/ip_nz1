#!/usr/bin/env bash
#SBATCH --job-name=ming-fresh-panel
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
export HF_HOME="$base_dir/huggingface"
export MING_PANEL_OUTPUT="$PWD/artifacts/ming-fresh-panel-$SLURM_JOB_ID"
source "$PWD/artifacts/ming-dependency-install-642321/venv/bin/activate"
export PYTHONPATH="$PWD/scripts:$PWD/artifacts/ming-custom-import-642335/source"
python scripts/run_ming_fresh_panel.py \
 --panel research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json \
 --canary artifacts/ming-generation-compat-642353 --output "$MING_PANEL_OUTPUT"
