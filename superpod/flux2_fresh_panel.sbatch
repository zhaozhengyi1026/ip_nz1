#!/usr/bin/env bash
#SBATCH --job-name=flux2-fresh-panel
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
export PANEL_OUTPUT="$base_dir/ip_nz1/artifacts/flux2-fresh-panel-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269${PYTHONPATH:+:$PYTHONPATH}"
python -c 'import diffusers, safetensors; assert diffusers.__version__ == "0.40.0"; assert safetensors.__version__ == "0.8.0"'
python scripts/run_flux2_fresh_panel.py --panel research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json --output "$PANEL_OUTPUT"
RUN
