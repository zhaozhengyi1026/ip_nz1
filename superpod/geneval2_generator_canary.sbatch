#!/usr/bin/env bash
#SBATCH --job-name=geneval2-generator-canary
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:30:00
#SBATCH --output=Temp/runs/20261019/geneval2-generator-canary-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-generator-canary-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GE2_RUN="$PWD/Temp/runs/20261019/geneval2-generator-canary-$SLURM_JOB_ID"
mkdir "$GE2_RUN"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GE2_RUN/tmp" TMP="$GE2_RUN/tmp" TMPDIR="$GE2_RUN/tmp"
export PYTHONDONTWRITEBYTECODE=1
mkdir "$TEMP"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269"
freeze=Temp/runs/20261019/geneval2-generator-freeze-1715/generators.json
panel=Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json
cache=Temp/cache/geneval2-models
for key in sdxl qwen_image; do
 python -u scripts/download_geneval2_models.py --freeze "$freeze" --cache "$cache" \
  --model-key "$key" --output "$GE2_RUN/download-$key"
 python -u scripts/generate_geneval2_pilot.py --freeze "$freeze" --panel "$panel" \
  --cache "$cache" --model-key "$key" --output "$GE2_RUN/$key" --canary
done
RUN
