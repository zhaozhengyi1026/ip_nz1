#!/usr/bin/env bash
#SBATCH --job-name=ge2-reserved
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:45:00
#SBATCH --output=Temp/runs/20261105/geneval2-challenge-%j.out
#SBATCH --error=Temp/runs/20261105/geneval2-challenge-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GE2_STAGE:?input snapshot path required}"
kind=reserved_objects
: "${GE2_RESERVED_GATE:?review decision gate required}"
export GE2_KIND="$kind"
export GE2_CHALLENGE_RUN="$PWD/Temp/runs/20261105/geneval2-challenge-$kind-$SLURM_JOB_ID"
mkdir "$GE2_CHALLENGE_RUN"
if [[ "$kind" == development ]]; then
 : "${GE2_CANARY:?verified canary output required}"
 test -f "$GE2_CANARY/stage-technical-complete.json"
fi
base=/scratch/mscbdtspod2026/zzhaodn
srun --container-image='nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GE2_CHALLENGE_RUN/tmp" TMP="$GE2_CHALLENGE_RUN/tmp" TMPDIR="$GE2_CHALLENGE_RUN/tmp"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
export XDG_CACHE_HOME="$TEMP/cache" TORCH_HOME="$TEMP/torch" CUDA_CACHE_PATH="$TEMP/cuda" TRITON_CACHE_DIR="$TEMP/triton"
mkdir -p "$TEMP" "$XDG_CACHE_HOME" "$TORCH_HOME" "$CUDA_CACHE_PATH" "$TRITON_CACHE_DIR"
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
worker="$GE2_STAGE/submitted/scripts"
inputs="$GE2_STAGE/inputs-v2"
panel="$inputs/$GE2_KIND-panel.json"
freeze="$inputs/$GE2_KIND-generators.json"
python - "$GE2_STAGE" <<'PY'
import hashlib,json,os,sys
from pathlib import Path
stage=Path(sys.argv[1]);frozen=json.loads((stage/'submitted/source-hashes.json').read_text())
for rel,sha in frozen.items():
 if hashlib.sha256((stage/'submitted'/rel).read_bytes()).hexdigest()!=sha:raise ValueError('submitted snapshot changed: '+rel)
if os.environ['GE2_KIND']=='development':
 gate=json.loads((Path(os.environ['GE2_CANARY'])/'stage-technical-complete.json').read_text())
 if gate['kind']!='canary' or not gate['passed'] or gate['submitted_hashes']!=frozen:raise ValueError('canary not passed for this snapshot')
decision=json.loads(Path(os.environ['GE2_RESERVED_GATE']).read_text())
assert decision['kind']=='reserved_objects_generation_decision' and decision['passed'] and decision['development_reviewed']
for path,sha in decision['input_hashes'].items():
 if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha:raise ValueError('reserved frozen input changed: '+path)
development=Path('Temp/runs/20261105/geneval2-challenge-development-744481/stage-technical-complete.json')
d=json.loads(development.read_text())
assert d['passed'] and d['kind']=='development' and d['submitted_hashes']==frozen
print('Immutable submitted snapshot validated',flush=True)
PY
for key in sdxl qwen_image; do
 export PYTHONPATH="$PWD/artifacts/flux2-klein-deps-639269"
 python -u "$worker/generate_geneval2_pilot.py" --freeze "$freeze" --panel "$panel" \
  --cache Temp/cache/geneval2-models --model-key "$key" --output "$GE2_CHALLENGE_RUN/generation-$key"
 python "$worker/verify_geneval2_generation.py" --run "$GE2_CHALLENGE_RUN/generation-$key" \
  --panel "$panel" --freeze "$freeze" --model-key "$key" --source "$worker/generate_geneval2_pilot.py" \
  --helper "$worker/run_geneval2_scores.py" --output "$GE2_CHALLENGE_RUN/$key-generation-verification.json"
 python - "$GE2_CHALLENGE_RUN/$key-generation-verification.json" <<'PY'
import json,sys
g=json.load(open(sys.argv[1]))
if not g['complete'] or g['uniform_images_requiring_inspection']:raise ValueError('generation technical gate not passed')
PY
 if [[ "$GE2_KIND" == canary ]]; then count=2; else count=14; fi
 export PYTHONPATH="$PWD/Temp/runs/20261019/geneval2-cluster-smoke-692211/score-deps"
 python -u "$worker/run_geneval2_scores.py" --panel "$panel" \
  --manifest "$GE2_CHALLENGE_RUN/generation-$key/manifest-$count.json" \
  --image-root "$GE2_CHALLENGE_RUN/generation-$key/samples" --output "$GE2_CHALLENGE_RUN/scoring-$key"
 python "$worker/verify_geneval2_run.py" --scoring "$GE2_CHALLENGE_RUN/scoring-$key" \
  --images "$GE2_CHALLENGE_RUN/generation-$key" --manifest "$GE2_CHALLENGE_RUN/generation-$key/manifest-$count.json" \
  --image-root "$GE2_CHALLENGE_RUN/generation-$key/samples" --panel "$panel" \
  --submitted-runner "$worker/run_geneval2_scores.py" --submitted-helper "$worker/audit_geneval2_reproduction.py" \
  --output "$GE2_CHALLENGE_RUN/$key-scoring-verification.json"
done
python - "$GE2_STAGE" <<'PY'
import json,os,sys
from pathlib import Path
r=Path(os.environ['GE2_CHALLENGE_RUN']);stage=Path(sys.argv[1])
gates=[json.loads((r/(k+'-scoring-verification.json')).read_text()) for k in ['sdxl','qwen_image']]
assert all(g['passed'] for g in gates)
out={'scope':'technical_completion_not_human_correctness','kind':os.environ['GE2_KIND'],'passed':True,
 'images':sum(g['images'] for g in gates),'queries':sum(g['completed_queries'] for g in gates),
 'submitted_hashes':json.loads((stage/'submitted/source-hashes.json').read_text()),'human_labels':0}
with (r/'stage-technical-complete.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps(out),flush=True)
PY
RUN
