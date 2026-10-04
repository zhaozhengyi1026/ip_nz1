#!/usr/bin/env bash
#SBATCH --job-name=ming-gen-compat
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
export MING_GENERATION_OUTPUT="$PWD/artifacts/ming-generation-compat-$SLURM_JOB_ID"
test ! -e "$MING_GENERATION_OUTPUT"
mkdir "$MING_GENERATION_OUTPUT"
export TMPDIR="$MING_GENERATION_OUTPUT"
export HF_HOME="$base_dir/huggingface"
source "$PWD/artifacts/ming-dependency-install-642321/venv/bin/activate"
export PYTHONPATH="$PWD/scripts:$PWD/artifacts/ming-custom-import-642335/source"
python - <<'PY'
import json, os
from pathlib import Path
import torch
from ming_sdpa_compat import install
original = torch.nn.functional.scaled_dot_product_attention
state = install()
torch.manual_seed(6910)
checks = []
for dtype in (torch.float32,torch.bfloat16):
    q,k,v = [torch.randn(1,4,8,16,device='cuda',dtype=dtype) for _ in range(3)]
    for causal in (False,True):
        expected = original(q,k,v,is_causal=causal)
        actual = torch.nn.functional.scaled_dot_product_attention(q,k,v,is_causal=causal,enable_gqa=False)
        torch.testing.assert_close(actual,expected,rtol=0,atol=0)
        checks.append(dict(dtype=str(dtype),causal=causal,exact_match=True))
out = Path(os.environ['MING_GENERATION_OUTPUT'])
(out/'compatibility.json').write_text(json.dumps(dict(state=state,checks=checks),indent=2))
# Execute the unchanged project canary body after the process-local adapter.
body = Path('superpod/ming_generation_canary.sbatch').read_text().split("python - <<'PY'\n",1)[1].rsplit('\nPY',1)[0]
exec(compile(body,'ming_generation_canary.sbatch/python','exec'))
(out/'compatibility.json').write_text(json.dumps(dict(state=state,checks=checks),indent=2))
PY
