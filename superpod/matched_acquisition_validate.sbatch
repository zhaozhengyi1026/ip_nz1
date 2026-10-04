#!/usr/bin/env bash
#SBATCH --job-name=matched-validate
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:20:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export MATCHED_CHECK_OUTPUT="$base_dir/ip_nz1/artifacts/matched-validation-$SLURM_JOB_ID.json"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
sha256sum -c research/artifacts/matched_acquisition_source_lock_2026-10-04.sha256
python scripts/check_matched_resource_acquisition.py --run artifacts/matched-acquisition-full-642959 --output "$MATCHED_CHECK_OUTPUT"
RUN
