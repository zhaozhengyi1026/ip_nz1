#!/usr/bin/env bash
#SBATCH --job-name=geneval-extension-score
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gpus-per-node=1
#SBATCH --time=00:15:00
#SBATCH --output=Temp/runs/20261107/geneval-extension-score-%j.out
#SBATCH --error=Temp/runs/20261107/geneval-extension-score-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GENEVAL_BRIDGE_SCORE_STAGE:?frozen diagnostic stage required}"
export GENEVAL_BRIDGE_SCORE_RUN="$PWD/Temp/runs/20261107/geneval-extension-score-$SLURM_JOB_ID"
mkdir "$GENEVAL_BRIDGE_SCORE_RUN"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH TMPDIR
export ENROOT_TEMP_PATH=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/color-$SLURM_JOB_ID
mkdir -p "$(dirname "$ENROOT_TEMP_PATH")"
mkdir -m 0700 "$ENROOT_TEMP_PATH"
export ENROOT_MAX_PROCESSORS=4
python3 - "$GENEVAL_BRIDGE_SCORE_STAGE" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
for path,sha in json.loads((p/'source-hashes.json').read_text()).items():assert hashlib.sha256((p/path).read_bytes()).hexdigest()==sha,path
PY
python3 - <<'PY'
from pathlib import Path
import json,os
stage=Path(os.environ['GENEVAL_BRIDGE_SCORE_STAGE']);gen=Path(os.environ['GENEVAL_BRIDGE_GENERATION_RUN'])
assert json.loads((gen/'generation-complete.json').read_text())['passed']
panel={p['prompt_id']:p for p in json.loads((stage/'bridge-panel.json').read_text())}
rows=json.loads((stage/'historical-manifest.json').read_text())
for key in ['sdxl','qwen_image']:
 manifest=json.loads((gen/('generation-'+key)/'manifest-18.json').read_text())
 assert len(manifest)==18 and {r['prompt_id'] for r in manifest}==set(panel)
 for r in manifest:
  rows.append({'sample_id':r['sample_id'],'source':key,'prompt_id':r['prompt_id'],
   'image_path':str(gen/('generation-'+key)/'samples'/r['image_path']),'image_sha256':r['image_sha256'],
   'metadata':panel[r['prompt_id']]['metadata']})
assert len(rows)==72 and len({r['sample_id'] for r in rows})==72
with (Path(os.environ['GENEVAL_BRIDGE_SCORE_RUN'])/'full-manifest.json').open('x') as f:json.dump(rows,f,indent=2)
PY
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='registry-1.docker.io#pytorch/pytorch:sha256:558b78b9a624969d54af2f13bf03fbad27907dbb6f09973ef4415d6ea24c80d9' --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$PWD/Temp/runs/20261107/ipc-$SLURM_JOB_ID" TMP="$PWD/Temp/runs/20261107/ipc-$SLURM_JOB_ID" TMPDIR="$PWD/Temp/runs/20261107/ipc-$SLURM_JOB_ID"
export XDG_CACHE_HOME="$TEMP/cache" CUDA_CACHE_PATH="$TEMP/cuda" MPLCONFIGDIR="$TEMP/matplotlib"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH" "$MPLCONFIGDIR"
unset PYTHONPATH
source Temp/envs/original-geneval-probe-758336/bin/activate
export CUBLAS_WORKSPACE_CONFIG=:4096:8 PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -u "$GENEVAL_BRIDGE_SCORE_STAGE/scripts/validate_original_geneval_pretrained.py" --stage "$GENEVAL_BRIDGE_SCORE_STAGE" --output "$GENEVAL_BRIDGE_SCORE_RUN/validation" --manifest "$GENEVAL_BRIDGE_SCORE_RUN/full-manifest.json" --expected-images 72
python -m pip check > "$GENEVAL_BRIDGE_SCORE_RUN/pip-check.txt" 2>&1
RUN
