#!/usr/bin/env bash
#SBATCH --job-name=fresh-t2i-vlm
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
: "${FRESH_MODEL_FAMILY:?model family required}"
case "$FRESH_MODEL_FAMILY" in qwen38|gemma4) ;; *) exit 2 ;; esac
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export FRESH_OUTPUT="$base_dir/ip_nz1/artifacts/fresh-t2i-vlm-${FRESH_MODEL_FAMILY}-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
sha256sum -c research/artifacts/fresh_t2i_vlm_source_lock_2026-10-04.sha256
python scripts/run_fresh_t2i_vlm_scores.py --model-family "$FRESH_MODEL_FAMILY" --output "$FRESH_OUTPUT"
RUN
