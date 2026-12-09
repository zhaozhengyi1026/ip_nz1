#!/usr/bin/env bash
#SBATCH --job-name=geneval-entry
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:10:00
#SBATCH --output=Temp/runs/20261105/geneval-entry-%j.out
#SBATCH --error=Temp/runs/20261105/geneval-entry-%j.err
# Entry-only probe for the rejected digest URI; NOT the MMCV/scorer validation.
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
base=/scratch/mscbdtspod2026/zzhaodn
export GENEVAL_ENTRY_RUN="$PWD/Temp/runs/20261105/geneval-entry-$SLURM_JOB_ID"
mkdir "$GENEVAL_ENTRY_RUN"
# Documented registry#image:tag syntax. This tag is not an immutable digest pin.
export GENEVAL_ENTRY_URI='docker.io#pytorch/pytorch:2.0.1-cuda11.7-cudnn8-runtime'
srun --container-image="$GENEVAL_ENTRY_URI" --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
export TEMP="$GENEVAL_ENTRY_RUN/tmp" TMP="$GENEVAL_ENTRY_RUN/tmp" TMPDIR="$GENEVAL_ENTRY_RUN/tmp"
export XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH"
python - <<'PY'
import json,os,platform
from pathlib import Path
import torch
assert platform.python_version_tuple()[:2]==('3','10')
assert torch.cuda.is_available()
# Device allocation only; no GenEval model, MMCV or CLIP evaluation is performed.
value=(torch.ones(1,device='cuda')+1).item()
assert value==2
report={'scope':'container_entry_only_not_scoring_or_compatibility','passed':True,
 'requested_uri':os.environ['GENEVAL_ENTRY_URI'],'immutable_digest_verified':False,
 'python':platform.python_version(),'torch':torch.__version__,'cuda':torch.version.cuda,
 'gpu':torch.cuda.get_device_name(0),'images_scored':0,'human_labels':0,
 'mmcv_tested':False,'base_cu117_not_migration_cu118':True}
with (Path(os.environ['GENEVAL_ENTRY_RUN'])/'entry-verification.json').open('x') as f:json.dump(report,f,indent=2)
print(json.dumps(report),flush=True)
PY
RUN
