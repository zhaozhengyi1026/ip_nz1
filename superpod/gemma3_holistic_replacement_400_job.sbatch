#!/usr/bin/env bash
#SBATCH --job-name=gemma3-holistic-400
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
work_dir="$base_dir/ip_nz1"
env_dir="$base_dir/envs/pytorch2508"
output="$work_dir/artifacts/gemma3-holistic-replacement-400-$SLURM_JOB_ID.json"
cd "$work_dir"
mkdir -p artifacts "$base_dir/huggingface"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' --container-mounts "$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; python '$work_dir/scripts/run_holistic_smoke.py' --manifest '$work_dir/research/artifacts/evalmuse_replacement_development_400_manifest.csv' --image-root '$work_dir/data/evalmuse_replacement_400/images' --output '$output' --model 'google/gemma-3-12b-it' --revision '96b6f1eccf38110c56df3a15bffe176da04bfd80' --repeat-first --batch-check-size 2"
