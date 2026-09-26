#!/bin/bash
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:30:00
#SBATCH --job-name=evalmuse-smoke-fetch
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err

set -euo pipefail

work_dir="/scratch/mscbdtspod2026/zzhaodn/ip_nz1"
cd "$work_dir"
mkdir -p logs artifacts data/evalmuse_smoke/images

python3 scripts/fetch_evalmuse_members.py \
  --manifest research/artifacts/evalmuse_smoke_manifest_10.csv \
  --output-dir data/evalmuse_smoke/images \
  --report "artifacts/evalmuse-smoke-download-${SLURM_JOB_ID}.json"
