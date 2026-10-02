#!/usr/bin/env bash
#SBATCH --job-name=followup-question-smoke
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:30:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export FOLLOWUP_RUN_DIR="$base_dir/ip_nz1/artifacts/followup-question-smoke-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/freeze_followup_inference_sources.py --verify Temp/followup-inference-source-freeze.json
python - <<'PY'
import hashlib, json, os, platform, subprocess, sys
from pathlib import Path
import torch, transformers
run = Path(os.environ['FOLLOWUP_RUN_DIR'])
run.mkdir(exist_ok=False)
freeze_path = Path('Temp/followup-inference-source-freeze.json')
freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
command = [value.replace('{output}', str(run)) for value in freeze['commands']['question_smoke']]
command[0] = sys.executable
receipt = dict(python=platform.python_version(),torch=torch.__version__,transformers=transformers.__version__,
    cuda=torch.version.cuda,gpu=torch.cuda.get_device_name(0),command=command,
    source_freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
    batch_script_sha256=hashlib.sha256(Path('superpod/followup_question_smoke.sbatch').read_bytes()).hexdigest(),
    human_labels_read=False,image_inputs_read=False)
with (run/'runtime.json').open('x',encoding='utf-8') as handle:
    json.dump(receipt,handle,indent=2)
print(json.dumps(receipt),flush=True)
subprocess.run(command,check=True)
PY
RUN
