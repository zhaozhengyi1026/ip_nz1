#!/usr/bin/env bash
#SBATCH --job-name=t2i-env-setup
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=00:15:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail

work_dir=/scratch/mscbdtspod2026/zzhaodn/ip_nz1
container_image='nvcr.io#nvidia/pytorch:25.08-py3'

cd "$work_dir"
mkdir -p artifacts

srun \
  --container-image "$container_image" \
  --container-mounts "/scratch/mscbdtspod2026/zzhaodn:/scratch/mscbdtspod2026/zzhaodn" \
  bash "$work_dir/superpod/setup_env.sh"
