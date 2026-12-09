#!/usr/bin/env bash
#SBATCH --job-name=geneval2-model-download
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --qos=cpu_qos
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --output=Temp/runs/20261019/geneval2-download-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-download-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$PWD/Temp/runs/20261019/geneval2-download-tmp-$SLURM_JOB_ID"
export TMP="$TEMP" TMPDIR="$TEMP" PYTHONDONTWRITEBYTECODE=1
mkdir "$TEMP"
python3 -u scripts/download_geneval2_models.py \
 --freeze Temp/runs/20261019/geneval2-generator-freeze-1715/generators.json \
 --cache Temp/cache/geneval2-models \
 --output "Temp/runs/20261019/geneval2-model-download-$SLURM_JOB_ID"
