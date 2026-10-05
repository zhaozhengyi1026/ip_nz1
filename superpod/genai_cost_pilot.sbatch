#!/usr/bin/env bash
#SBATCH --job-name=genai-cost-pilot
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GENAI_COST_OUTPUT="$base_dir/ip_nz1/artifacts/genai-cost-pilot-$SLURM_JOB_ID"
export GENAI_COST_SMOKE="${GENAI_COST_SMOKE:-0}"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
if [[ "$GENAI_COST_SMOKE" == 1 ]]; then
  python scripts/run_genai_cost_pilot.py --output "$GENAI_COST_OUTPUT" --smoke
else
  python scripts/run_genai_cost_pilot.py --output "$GENAI_COST_OUTPUT"
fi
RUN
