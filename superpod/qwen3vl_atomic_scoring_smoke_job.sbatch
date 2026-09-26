#!/usr/bin/env bash
#SBATCH --job-name=qwen3vl-atomic-scoring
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

base_dir=/scratch/mscbdtspod2026/zzhaodn
work_dir="$base_dir/ip_nz1"
env_dir="$base_dir/envs/pytorch2508"
container_image='nvcr.io#nvidia/pytorch:25.08-py3'
output="$work_dir/artifacts/qwen3vl-atomic-scoring-smoke-$SLURM_JOB_ID.json"

cd "$work_dir"
mkdir -p artifacts "$base_dir/huggingface"

srun \
  --container-image "$container_image" \
  --container-mounts "$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; python '$work_dir/scripts/run_atomic_smoke.py' --manifest '$work_dir/research/artifacts/evalmuse_smoke_manifest_10.csv' --image-root '$work_dir/data/evalmuse_smoke/images' --questions '$work_dir/research/artifacts/qwen3vl-atomic-questions-smoke-614680.json' --question-audit '$work_dir/research/artifacts/atomic_question_audit_smoke_614680.json' --output '$output'"
