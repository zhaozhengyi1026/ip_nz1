#!/usr/bin/env bash
#SBATCH --job-name=geneval-color-det
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --gpus-per-node=1
#SBATCH --time=00:08:00
#SBATCH --output=Temp/runs/20261106/geneval-color-det-%j.out
#SBATCH --error=Temp/runs/20261106/geneval-color-det-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GENEVAL_COLOR_STAGE:?frozen diagnostic stage required}"
export GENEVAL_COLOR_RUN="$PWD/Temp/runs/20261106/geneval-color-det-$SLURM_JOB_ID"
mkdir "$GENEVAL_COLOR_RUN"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH TMPDIR
export ENROOT_TEMP_PATH=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/color-$SLURM_JOB_ID
mkdir -p "$(dirname "$ENROOT_TEMP_PATH")"
mkdir -m 0700 "$ENROOT_TEMP_PATH"
export ENROOT_MAX_PROCESSORS=4
python3 - "$GENEVAL_COLOR_STAGE" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
for path,sha in json.loads((p/'source-hashes.json').read_text()).items():assert hashlib.sha256((p/path).read_bytes()).hexdigest()==sha,path
PY
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='registry-1.docker.io#pytorch/pytorch:sha256:558b78b9a624969d54af2f13bf03fbad27907dbb6f09973ef4415d6ea24c80d9' --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GENEVAL_COLOR_RUN/tmp" TMP="$GENEVAL_COLOR_RUN/tmp" TMPDIR="$GENEVAL_COLOR_RUN/tmp"
export XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda" MPLCONFIGDIR="$TEMP/matplotlib"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH" "$MPLCONFIGDIR"
unset PYTHONPATH
source Temp/envs/original-geneval-probe-758336/bin/activate
export CUBLAS_WORKSPACE_CONFIG=:4096:8
python -u "$GENEVAL_COLOR_STAGE/scripts/diagnose_original_geneval_color_helpers.py" --stage "$GENEVAL_COLOR_STAGE" --output "$GENEVAL_COLOR_RUN/diagnostic" --deterministic
python -m pip check > "$GENEVAL_COLOR_RUN/pip-check.txt" 2>&1
RUN
