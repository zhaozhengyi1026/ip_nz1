#!/usr/bin/env bash
#SBATCH --job-name=geneval-extension-gen
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --gpus-per-node=1
#SBATCH --time=00:45:00
#SBATCH --output=Temp/runs/20261107/geneval-extension-generation-%j.out
#SBATCH --error=Temp/runs/20261107/geneval-extension-generation-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GENEVAL_BRIDGE_STAGE:?frozen bridge stage required}"
: "${GENEVAL_PRETRAINED_GATE:?pretrained validation gate required}"
export GENEVAL_BRIDGE_RUN="$PWD/Temp/runs/20261107/geneval-extension-generation-$SLURM_JOB_ID"
mkdir "$GENEVAL_BRIDGE_RUN"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH TMPDIR
export ENROOT_TEMP_PATH=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/bridge-$SLURM_JOB_ID
mkdir -p "$(dirname "$ENROOT_TEMP_PATH")"
mkdir -m 0700 "$ENROOT_TEMP_PATH"
export ENROOT_MAX_PROCESSORS=8
python3 - "$GENEVAL_BRIDGE_STAGE" "$GENEVAL_PRETRAINED_GATE" <<'PY'
from pathlib import Path
import json,hashlib,sys
p=Path(sys.argv[1]);g=json.loads(Path(sys.argv[2]).read_text());assert g['completed'] and g['images']==24
assert g['comparisons']['legacy_primary_vs_legacy_repeat']['correct_equal']
for name,sha in json.loads((p/'source-hashes.json').read_text()).items():assert hashlib.sha256((p/name).read_bytes()).hexdigest()==sha,name
PY
python3 "$GENEVAL_BRIDGE_STAGE/scripts/generate_geneval2_pilot.py" --help >/dev/null
python3 "$GENEVAL_BRIDGE_STAGE/scripts/verify_geneval2_generation.py" --help >/dev/null
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GENEVAL_BRIDGE_RUN/tmp" TMP="$GENEVAL_BRIDGE_RUN/tmp" TMPDIR="$GENEVAL_BRIDGE_RUN/tmp"
export XDG_CACHE_HOME="$TEMP/cache" TORCH_HOME="$TEMP/torch" CUDA_CACHE_PATH="$TEMP/cuda" TRITON_CACHE_DIR="$TEMP/triton"
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$TORCH_HOME" "$CUDA_CACHE_PATH" "$TRITON_CACHE_DIR"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269"
worker="$GENEVAL_BRIDGE_STAGE/scripts"
panel="$GENEVAL_BRIDGE_STAGE/inputs/bridge-panel.json"
freeze="$GENEVAL_BRIDGE_STAGE/inputs/bridge-generators.json"
for key in sdxl qwen_image; do
 python -u "$worker/generate_geneval2_pilot.py" --panel "$panel" --freeze "$freeze" --cache Temp/cache/geneval2-models --model-key "$key" --output "$GENEVAL_BRIDGE_RUN/generation-$key"
 python "$worker/verify_geneval2_generation.py" --run "$GENEVAL_BRIDGE_RUN/generation-$key" --panel "$panel" --freeze "$freeze" --model-key "$key" --source "$worker/generate_geneval2_pilot.py" --helper "$worker/run_geneval2_scores.py" --output "$GENEVAL_BRIDGE_RUN/$key-verification.json"
done
python - <<'PY'
from pathlib import Path
import json,os
p=Path(os.environ['GENEVAL_BRIDGE_RUN']);g=[json.loads((p/(k+'-verification.json')).read_text()) for k in ['sdxl','qwen_image']]
assert all(r['complete'] and r['completed']==18 and not r['uniform_images_requiring_inspection'] for r in g)
with (p/'generation-complete.json').open('x') as f:json.dump({'passed':True,'images':36,'prompts':18,'human_labels':0,'scope':'technical_generation_not_prompt_correctness'},f,indent=2)
PY
RUN
