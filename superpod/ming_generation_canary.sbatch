#!/usr/bin/env bash
#SBATCH --job-name=ming-generation
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=01:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export MING_GENERATION_OUTPUT="$PWD/artifacts/ming-generation-$SLURM_JOB_ID"
test ! -e "$MING_GENERATION_OUTPUT"
mkdir "$MING_GENERATION_OUTPUT"
export TMPDIR="$MING_GENERATION_OUTPUT"
export HF_HOME="$base_dir/huggingface"
source "$PWD/artifacts/ming-dependency-install-642321/venv/bin/activate"
export PYTHONPATH="$PWD/artifacts/ming-custom-import-642335/source"
python - <<'PY'
import hashlib, json, os, time
from pathlib import Path
from types import SimpleNamespace
import torch
import infer
from inference_profile import resolve_model_directory, load_checkpoint_capabilities
out = Path(os.environ['MING_GENERATION_OUTPUT'])
panel_path = Path('research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json')
digest = hashlib.sha256(panel_path.read_bytes()).hexdigest()
assert digest == '6e82362c4da281091f07e498c0e5035e4734931222084df858f0cdb2b3ff0349'
panel = json.loads(panel_path.read_text())
definition = panel['models']['ming']
prompt = panel['prompts'][0]
receipt = dict(**definition,**prompt,seed=6910,panel_sha256=digest,
    code_revision='3515cd7b1e3049fc517eed7d35020251cd06519a',
    width=1024,height=1024,steps=12,cfg=1.,prompt_rewriting=False,human_labels_available=False)
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
started = time.perf_counter()
directory = resolve_model_directory(definition['model'],revision=definition['revision'],cache_dir=os.environ['HF_HOME'])
download_seconds = time.perf_counter()-started
profile = load_checkpoint_capabilities(directory)
profile.validate_task('text-to-image',has_reference_image=False,num_layers=1)
args = SimpleNamespace(processor=None,dtype='bfloat16',attn_implementation='eager',
    device='cuda:0',device_map='balanced',num_gpus=1)
started = time.perf_counter()
model, processor = infer.load_model_and_processor(directory,args)
torch.cuda.synchronize()
load_seconds = time.perf_counter()-started
torch.cuda.reset_peak_memory_stats()
started = time.perf_counter()
images = infer.run_generation(model,processor,profile,task='text-to-image',prompt=prompt['prompt'],
    input_image=None,resolution=1024,sampling=profile.resolve_sampling_parameters(steps=12,cfg=1.),
    seed=6910,num_layers=1,dtype=torch.bfloat16)
torch.cuda.synchronize()
timing = dict(download_seconds=download_seconds,load_seconds=load_seconds,
    inference_seconds=time.perf_counter()-started,peak_memory_bytes=torch.cuda.max_memory_allocated())
assert len(images)==1 and images[0].size==(1024,1024)
images[0].save(out/'image.png')
timing['image_sha256'] = hashlib.sha256((out/'image.png').read_bytes()).hexdigest()
(out/'timing.json').write_text(json.dumps(timing,indent=2))
print(json.dumps(timing),flush=True)
PY
