#!/usr/bin/env bash
#SBATCH --job-name=followup-visual-pipeline
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
# Invoke: sbatch script QUESTIONS_FINAL DOWNLOAD_REPORT (both repository-relative or absolute).
export FOLLOWUP_QUESTIONS="${1:?final question artifact required}"
export FOLLOWUP_DOWNLOAD_REPORT="${2:?complete download report required}"
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export FOLLOWUP_OUTPUT="$base_dir/ip_nz1/artifacts/followup-visual-pipeline-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/run_followup_visual_pipeline.py \
 --source-freeze Temp/followup-inference-source-freeze.json \
 --questions "$FOLLOWUP_QUESTIONS" --download-report "$FOLLOWUP_DOWNLOAD_REPORT" \
 --output-dir "$FOLLOWUP_OUTPUT"
RUN
