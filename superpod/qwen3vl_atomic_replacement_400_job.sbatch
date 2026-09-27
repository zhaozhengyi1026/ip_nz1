#!/usr/bin/env bash
#SBATCH --job-name=qwen3vl-atomic-400
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=03:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
work_dir="$base_dir/ip_nz1"
env_dir="$base_dir/envs/pytorch2508"
output="$work_dir/artifacts/qwen3vl-atomic-replacement-400-$SLURM_JOB_ID.json"
cd "$work_dir"
mkdir -p artifacts "$base_dir/huggingface"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' --container-mounts "$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; python '$work_dir/scripts/run_atomic_smoke.py' --manifest '$work_dir/research/artifacts/evalmuse_replacement_development_400_manifest.csv' --image-root '$work_dir/data/evalmuse_replacement_400/images' --questions '$work_dir/research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json' --allow-question-generation-failures --output '$output'"
