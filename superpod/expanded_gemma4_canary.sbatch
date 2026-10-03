#!/usr/bin/env bash
#SBATCH --job-name=gemma4-canary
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
export EXPANDED_CANARY_OUTPUT="$base_dir/ip_nz1/artifacts/gemma4-canary-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
export CUDA_LAUNCH_BLOCKING=1
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/run_expanded_vlm_canary.py --sample-count "${EXPANDED_SAMPLE_COUNT:-4}" --output "$EXPANDED_CANARY_OUTPUT"
RUN
