#!/usr/bin/env bash
#SBATCH --job-name=followup-question-production
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=04:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export FOLLOWUP_OUTPUT="$base_dir/ip_nz1/artifacts/followup-question-production-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/run_followup_question_production.py \
 --source-freeze Temp/followup-inference-source-freeze.json --output-dir "$FOLLOWUP_OUTPUT"
RUN
