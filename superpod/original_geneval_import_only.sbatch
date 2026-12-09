#!/usr/bin/env bash
#SBATCH --job-name=geneval-import-only
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gpus-per-node=1
#SBATCH --time=00:15:00
#SBATCH --output=Temp/runs/20261106/geneval-registry-entry-%j.out
#SBATCH --error=Temp/runs/20261106/geneval-registry-entry-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
base=/scratch/mscbdtspod2026/zzhaodn
export GENEVAL_ENTRY_RUN="$PWD/Temp/runs/20261106/geneval-registry-entry-$SLURM_JOB_ID"
mkdir "$GENEVAL_ENTRY_RUN"
# Only the container engine's transient unpacking uses the site's node filesystem.
# Project outputs and the Python process temp directory stay in the project Temp.
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH
export GENEVAL_ENTRY_ENGINE_TMP=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/entry-$SLURM_JOB_ID
mkdir -p "$(dirname "$GENEVAL_ENTRY_ENGINE_TMP")"
mkdir -m 0700 "$GENEVAL_ENTRY_ENGINE_TMP"
unset TMPDIR
export ENROOT_TEMP_PATH="$GENEVAL_ENTRY_ENGINE_TMP" ENROOT_MAX_PROCESSORS=8
printf 'project=' > "$GENEVAL_ENTRY_RUN/filesystem-verification.txt"
stat -f -c '%T' "$GENEVAL_ENTRY_RUN" >> "$GENEVAL_ENTRY_RUN/filesystem-verification.txt"
printf 'engine=' >> "$GENEVAL_ENTRY_RUN/filesystem-verification.txt"
stat -f -c '%T' "$GENEVAL_ENTRY_ENGINE_TMP" >> "$GENEVAL_ENTRY_RUN/filesystem-verification.txt"
# The installed Enroot accepts digest as the TAG field (:sha256:...), not @sha256:.
export GENEVAL_ENTRY_URI='registry-1.docker.io#pytorch/pytorch:sha256:82e0d379a5dedd6303c89eda57bcc434c40be11f249ddfadfd5673b84351e806'
srun --container-image="$GENEVAL_ENTRY_URI" --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
export TEMP="$GENEVAL_ENTRY_RUN/tmp" TMP="$GENEVAL_ENTRY_RUN/tmp" TMPDIR="$GENEVAL_ENTRY_RUN/tmp"
export XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH"
python - <<'PY'
import json,os,platform
from pathlib import Path
import torch
assert platform.python_version_tuple()[:2]==('3','10')
assert torch.cuda.is_available()
# CUDA operations are tested only after the separate cu118 migration install.
report={'scope':'container_entry_only_not_original_geneval_scoring','passed':True,
 'requested_uri':os.environ['GENEVAL_ENTRY_URI'],'requested_digest_pinned':True,
 'python':platform.python_version(),'torch':torch.__version__,'cuda':torch.version.cuda,
 'cuda_operations_tested':False,'images_scored':0,'human_labels':0,
 'mmcv_tested':False,'base_cu117_not_migration_cu118':True}
with (Path(os.environ['GENEVAL_ENTRY_RUN'])/'entry-verification.json').open('x') as f:json.dump(report,f,indent=2)
print(json.dumps(report),flush=True)
PY
RUN
