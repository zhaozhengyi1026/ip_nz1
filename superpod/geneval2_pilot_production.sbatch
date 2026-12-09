#!/usr/bin/env bash
#SBATCH --job-name=geneval2-pilot
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=02:00:00
#SBATCH --output=Temp/runs/20261019/geneval2-pilot-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-pilot-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GE2_RUN="$PWD/Temp/runs/20261019/geneval2-pilot-$SLURM_JOB_ID"
mkdir "$GE2_RUN"
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GE2_RUN/tmp" TMP="$GE2_RUN/tmp" TMPDIR="$GE2_RUN/tmp"
export PYTHONDONTWRITEBYTECODE=1
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
mkdir "$TEMP"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
freeze=Temp/runs/20261019/geneval2-generator-freeze-1715/generators.json
panel=Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json
canary=Temp/runs/20261019/geneval2-generator-canary-692266
cache=Temp/cache/geneval2-models
# Technical gate only; never select pictures based on machine/human correctness.
python - "$canary" <<'PY'
import hashlib,json,sys
from pathlib import Path
base=Path(sys.argv[1])
old_hashes=set()
for key in ['sdxl','qwen_image']:
    gate=json.loads((base/(key+'-technical-verification.json')).read_text())
    run=json.loads((base/key/'run.json').read_text())
    old_hashes.add(run['config']['source_sha256'])
    if not gate['canary_ready_for_expansion'] or gate['fingerprint']!=run['fingerprint'] or gate['model_key']!=key:
        raise ValueError('canary technical gate missing or mismatched')
compat=json.loads((base/'generation-math-compatibility.json').read_text())
current=hashlib.sha256(Path('scripts/generate_geneval2_pilot.py').read_bytes()).hexdigest()
if not compat['generation_math_unchanged'] or compat['new_source_sha256']!=current:
    raise ValueError('canary-to-production code comparison missing or mismatched')
if old_hashes!={compat['old_source_sha256']}:
    raise ValueError('code comparison does not refer to the verified canary version')
print('Both canary gates match their immutable run configurations',flush=True)
PY
for key in sdxl qwen_image; do
 export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269"
 python -u scripts/generate_geneval2_pilot.py --freeze "$freeze" --panel "$panel" \
  --cache "$cache" --model-key "$key" --output "$GE2_RUN/generation-$key"
 python scripts/verify_geneval2_generation.py --run "$GE2_RUN/generation-$key" --panel "$panel" \
  --freeze "$freeze" --model-key "$key" --source scripts/generate_geneval2_pilot.py \
  --helper scripts/run_geneval2_scores.py --output "$GE2_RUN/$key-generation-verification.json"
 export PYTHONPATH="$PWD/Temp/runs/20261019/geneval2-cluster-smoke-692211/score-deps"
 python -u scripts/run_geneval2_scores.py --panel "$panel" --manifest "$GE2_RUN/generation-$key/manifest-64.json" \
  --image-root "$GE2_RUN/generation-$key/samples" --output "$GE2_RUN/scoring-$key"
done
RUN
