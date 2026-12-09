#!/usr/bin/env bash
#SBATCH --job-name=ge2-earlier
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --gpus-per-node=1
#SBATCH --time=00:45:00
#SBATCH --output=Temp/runs/20261107/geneval2-earlier-%j.out
#SBATCH --error=Temp/runs/20261107/geneval2-earlier-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GE2_EARLIER_STAGE:?frozen execution stage required}"
: "${GE2_TOKENIZER_GATE:?completed cluster tokenizer gate required}"
: "${GE2_EARLIER_PHASE:?canary or full required}"
test "$GE2_EARLIER_PHASE" = canary || test "$GE2_EARLIER_PHASE" = full
export GE2_EARLIER_RUN="$PWD/Temp/runs/20261107/geneval2-earlier-$GE2_EARLIER_PHASE-$SLURM_JOB_ID"
mkdir "$GE2_EARLIER_RUN"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH TMPDIR
export ENROOT_TEMP_PATH=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/earlier-$SLURM_JOB_ID
mkdir -p "$(dirname "$ENROOT_TEMP_PATH")"
mkdir -m 0700 "$ENROOT_TEMP_PATH"
export ENROOT_MAX_PROCESSORS=8
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GE2_EARLIER_RUN/tmp" TMP="$GE2_EARLIER_RUN/tmp" TMPDIR="$GE2_EARLIER_RUN/tmp"
export HF_HOME="$PWD/Temp/cache/geneval2-earlier-judge" XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda"
export HF_HUB_DISABLE_XET=1 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH" "$HF_HOME"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
export PYTHONPATH="$PWD/Temp/runs/20261019/geneval2-cluster-smoke-692211/score-deps"
args=(--stage "$GE2_EARLIER_STAGE" --phase "$GE2_EARLIER_PHASE" --output "$GE2_EARLIER_RUN/scoring" --tokenizer-gate "$GE2_TOKENIZER_GATE")
if test "$GE2_EARLIER_PHASE" = full; then
 : "${GE2_CANARY_GATE:?independent canary validation required}"
 args+=(--canary-gate "$GE2_CANARY_GATE")
 export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
fi
worker="$GE2_EARLIER_STAGE/scripts"
python -u "$worker/run_geneval2_earlier_judge.py" "${args[@]}"
python "$worker/verify_geneval2_earlier_judge.py" --run "$GE2_EARLIER_RUN/scoring" --stage "$GE2_EARLIER_STAGE" --output "$GE2_EARLIER_RUN/technical-verification.json"
python "$worker/run_geneval2_earlier_judge.py" "${args[@]}" --resume > "$GE2_EARLIER_RUN/completed-resume.txt"
RUN
