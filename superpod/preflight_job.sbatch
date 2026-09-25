#!/usr/bin/env bash
#SBATCH --job-name=t2i-preflight
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=00:10:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail

work_dir=/scratch/mscbdtspod2026/zzhaodn/benchmark-drift-audit
artifact_dir="$work_dir/artifacts/preflight-$SLURM_JOB_ID"
container_image='nvcr.io#nvidia/pytorch:25.08-py3'

cd "$work_dir"
mkdir -p artifacts "$artifact_dir"

srun \
  --container-image "$container_image" \
  --container-mounts "$work_dir:$work_dir" \
  bash "$work_dir/superpod/preflight.sh" "$artifact_dir"
