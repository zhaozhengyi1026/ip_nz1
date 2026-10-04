#!/usr/bin/env bash
#SBATCH --job-name=extract-policy
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:30:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export EXTRACTION_CANARY_OUTPUT="$base_dir/ip_nz1/artifacts/extraction-semantic-policy-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
sha256sum -c research/artifacts/extraction_semantic_policy_source_lock_2026-10-04.sha256
python scripts/run_extraction_robustness_canary.py --freeze research/artifacts/extraction_semantic_policy_2026-10-04.json --output "$EXTRACTION_CANARY_OUTPUT"
RUN
