#!/usr/bin/env bash
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=01:00:00
#SBATCH --job-name=evalmuse-repl-fetch
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err

set -euo pipefail

work_dir=/scratch/mscbdtspod2026/zzhaodn/ip_nz1
cd "$work_dir"
mkdir -p logs artifacts data/evalmuse_replacement_400/images

python3 scripts/fetch_evalmuse_members.py \
  --manifest research/artifacts/evalmuse_replacement_development_400_manifest.csv \
  --output-dir data/evalmuse_replacement_400/images \
  --report "artifacts/evalmuse-replacement-400-download-${SLURM_JOB_ID}.json"
