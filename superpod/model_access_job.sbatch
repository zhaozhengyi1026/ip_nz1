#!/usr/bin/env bash
#SBATCH --job-name=t2i-model-access
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=00:15:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail

base_dir=/scratch/mscbdtspod2026/zzhaodn
work_dir="$base_dir/ip_nz1"
env_dir="$base_dir/envs/pytorch2508"
container_image='nvcr.io#nvidia/pytorch:25.08-py3'
output="$work_dir/artifacts/model-access-$SLURM_JOB_ID.json"

cd "$work_dir"
mkdir -p artifacts "$base_dir/huggingface"

srun \
  --container-image "$container_image" \
  --container-mounts "$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; hf auth whoami; python '$work_dir/superpod/inspect_model_access.py' --output '$output'"
