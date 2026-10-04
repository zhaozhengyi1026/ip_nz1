#!/usr/bin/env bash
#SBATCH --job-name=matched-select
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:15:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
# CPU-only analysis; normal QoS requires at least one GPU allocation.
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export MATCHED_SELECTION_OUTPUT="$base_dir/ip_nz1/artifacts/matched-selections-$SLURM_JOB_ID.json"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/freeze_matched_resource_selections.py \
 --run artifacts/matched-acquisition-full-642959 \
 --validation artifacts/matched-validation-643676.json \
 --drift research/artifacts/matched_acquisition_drift_2026-10-04.json \
 --output "$MATCHED_SELECTION_OUTPUT"
RUN
