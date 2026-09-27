#!/usr/bin/env bash
#SBATCH --job-name=qwen3vl-claims-retry
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail

work_dir="/scratch/mscbdtspod2026/zzhaodn/ip_nz1"
base_dir="/scratch/mscbdtspod2026/zzhaodn"
env_dir="$base_dir/envs/ip_nz1-smoke"
output="$work_dir/artifacts/qwen3vl-atomic-claim-questions-replacement-retry-${SLURM_JOB_ID}.json"

cd "$work_dir"
mkdir -p artifacts

srun --container-image="nvcr.io#nvidia/pytorch:25.08-py3" \
  --container-mounts="$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; python '$work_dir/scripts/generate_atomic_claim_questions.py' --manifest '$work_dir/research/artifacts/evalmuse_replacement_development_400_retry_615470_manifest.csv' --output '$output'"
