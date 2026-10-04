#!/usr/bin/env bash
#SBATCH --job-name=resource-timing
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
: "${RESOURCE_TIMING_SCOPE:?smoke or full required}"
case "$RESOURCE_TIMING_SCOPE" in smoke|full) ;; *) exit 2 ;; esac
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export RESOURCE_TIMING_OUTPUT="$base_dir/ip_nz1/artifacts/resource-timing-${RESOURCE_TIMING_SCOPE}-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
sha256sum -c research/artifacts/resource_control_source_lock_2026-10-04.sha256
if [ "$RESOURCE_TIMING_SCOPE" = smoke ]; then
 python scripts/run_resource_control_timing.py --smoke --output "$RESOURCE_TIMING_OUTPUT"
else
 python scripts/run_resource_control_timing.py --output "$RESOURCE_TIMING_OUTPUT"
fi
RUN
