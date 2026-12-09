#!/usr/bin/env bash
#SBATCH --job-name=geneval2-parity
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:15:00
#SBATCH --output=Temp/runs/20261019/geneval2-parity-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-parity-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GE2_RUN="$PWD/Temp/runs/20261019/geneval2-parity-$SLURM_JOB_ID"
mkdir "$GE2_RUN"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
export TEMP="$GE2_RUN/tmp" TMP="$GE2_RUN/tmp" TMPDIR="$GE2_RUN/tmp"
export PYTHONDONTWRITEBYTECODE=1
mkdir "$TEMP"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
export PYTHONPATH="$PWD/Temp/runs/20261019/geneval2-cluster-smoke-692211/score-deps"
panel=Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json
images=Temp/runs/20261019/geneval2-cluster-smoke-692211/generation
python scripts/run_geneval2_scores.py --panel "$panel" --manifest "$images/manifest.json" \
 --image-root "$images" --output "$GE2_RUN/scoring"
python scripts/run_geneval2_scores.py --panel "$panel" --manifest "$images/manifest.json" \
 --image-root "$images" --output "$GE2_RUN/scoring" --resume
python scripts/check_geneval2_upstream_parity.py --panel "$panel" --manifest "$images/manifest.json" \
 --image-root "$images" --scoring "$GE2_RUN/scoring" \
 --upstream Temp/runs/20261019/geneval2-reproduction-audit-1650/evaluation.py \
 --output "$GE2_RUN/upstream-parity.json"
RUN
