#!/usr/bin/env bash
#SBATCH --job-name=matched-acquisition
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
: "${MATCHED_SCOPE:?smoke or full required}"
case "$MATCHED_SCOPE" in smoke|full) ;; *) exit 2 ;; esac
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export MATCHED_OUTPUT="$base_dir/ip_nz1/artifacts/matched-acquisition-${MATCHED_SCOPE}-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
if [ "$MATCHED_SCOPE" = smoke ]; then
 python scripts/run_matched_resource_acquisition.py --output "$MATCHED_OUTPUT" --smoke
else
 python scripts/run_matched_resource_acquisition.py --output "$MATCHED_OUTPUT"
fi
RUN
