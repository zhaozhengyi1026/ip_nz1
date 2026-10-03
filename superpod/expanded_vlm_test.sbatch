#!/usr/bin/env bash
#SBATCH --job-name=recent-vlm-test
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
: "${EXPANDED_MODEL_FAMILY:?model family required}"
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export EXPANDED_TEST_OUTPUT="$base_dir/ip_nz1/artifacts/recent-vlm-test-${EXPANDED_MODEL_FAMILY}-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/freeze_expanded_vlm_stage.py --verify research/artifacts/expanded_vlm_stage_freeze_2026-10-03.json
python scripts/run_expanded_vlm_canary.py --pool test --model-family "$EXPANDED_MODEL_FAMILY" --output "$EXPANDED_TEST_OUTPUT"
RUN
