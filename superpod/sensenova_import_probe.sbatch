#!/usr/bin/env bash
#SBATCH --job-name=sensenova-import
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:10:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export SENSENOVA_PROBE_OUTPUT="$base_dir/ip_nz1/artifacts/sensenova-import-$SLURM_JOB_ID"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
python scripts/probe_sensenova_import.py --source artifacts/sensenova-source-48bf827/src --config artifacts/sensenova-source-48bf827/config.json --output "$SENSENOVA_PROBE_OUTPUT"
RUN
