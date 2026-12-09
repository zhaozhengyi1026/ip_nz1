#!/usr/bin/env bash
#SBATCH --job-name=geneval-pretrained
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gpus-per-node=1
#SBATCH --time=00:25:00
#SBATCH --output=Temp/runs/20261106/geneval-pretrained-%j.out
#SBATCH --error=Temp/runs/20261106/geneval-pretrained-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GENEVAL_PRETRAINED_STAGE:?frozen diagnostic stage required}"
export GENEVAL_PRETRAINED_RUN="$PWD/Temp/runs/20261106/geneval-pretrained-$SLURM_JOB_ID"
mkdir "$GENEVAL_PRETRAINED_RUN"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH TMPDIR
export ENROOT_TEMP_PATH=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/color-$SLURM_JOB_ID
mkdir -p "$(dirname "$ENROOT_TEMP_PATH")"
mkdir -m 0700 "$ENROOT_TEMP_PATH"
export ENROOT_MAX_PROCESSORS=4
python3 - "$GENEVAL_PRETRAINED_STAGE" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
for path,sha in json.loads((p/'source-hashes.json').read_text()).items():assert hashlib.sha256((p/path).read_bytes()).hexdigest()==sha,path
PY
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='registry-1.docker.io#pytorch/pytorch:sha256:558b78b9a624969d54af2f13bf03fbad27907dbb6f09973ef4415d6ea24c80d9' --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GENEVAL_PRETRAINED_RUN/tmp" TMP="$GENEVAL_PRETRAINED_RUN/tmp" TMPDIR="$GENEVAL_PRETRAINED_RUN/tmp"
export XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda" MPLCONFIGDIR="$TEMP/matplotlib"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH" "$MPLCONFIGDIR"
unset PYTHONPATH
source Temp/envs/original-geneval-probe-758336/bin/activate
export CUBLAS_WORKSPACE_CONFIG=:4096:8 PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -u "$GENEVAL_PRETRAINED_STAGE/scripts/validate_original_geneval_pretrained.py" --stage "$GENEVAL_PRETRAINED_STAGE" --output "$GENEVAL_PRETRAINED_RUN/validation"
python -m pip check > "$GENEVAL_PRETRAINED_RUN/pip-check.txt" 2>&1
RUN
