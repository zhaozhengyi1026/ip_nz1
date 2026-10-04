#!/usr/bin/env bash
#SBATCH --job-name=ming-deps-install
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
export MING_INSTALL_DIR="$base_dir/ip_nz1/artifacts/ming-dependency-install-$SLURM_JOB_ID"
test ! -e "$MING_INSTALL_DIR"
mkdir "$MING_INSTALL_DIR"
export TMPDIR="$MING_INSTALL_DIR"
export PIP_CACHE_DIR="$base_dir/pip-cache-ming310"
/usr/bin/python3.10 -m venv "$MING_INSTALL_DIR/venv"
source "$MING_INSTALL_DIR/venv/bin/activate"
python -m pip install --only-binary=:all: --index-url https://pypi.org/simple pip==26.2
python - <<'PY'
import json, os
from pathlib import Path
from urllib.parse import urlparse
report = Path('artifacts/ming-dependency-preflight-639599/resolution.json')
items = json.loads(report.read_text())['install']
requirements = []
for item in items:
    info = item['download_info']
    url = info['url']
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'files.pythonhosted.org':
        raise ValueError('unexpected package origin')
    if not urlparse(url).path.endswith('.whl'): raise ValueError('binary wheels required')
    digest = info['archive_info']['hashes']['sha256']
    requirements.append(f'{url} --hash=sha256:{digest}')
(Path(os.environ['MING_INSTALL_DIR'])/'resolved-requirements.txt').write_text('\n'.join(requirements)+'\n')
PY
python -m pip install --only-binary=:all: --require-hashes -r "$MING_INSTALL_DIR/resolved-requirements.txt"
python -m pip check
python - <<'PY'
import json, os, platform
from pathlib import Path
import torch, transformers, diffusers
from transformers import AutoProcessor
from diffusers import AutoencoderKLQwenImage
receipt = dict(python=platform.python_version(),torch=torch.__version__,
    transformers=transformers.__version__,diffusers=diffusers.__version__,
    cuda_available=torch.cuda.is_available(),
    gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    custom_ming_model_imported=False,model_weights_downloaded=False)
if not receipt['cuda_available']: raise RuntimeError('CUDA import canary failed')
(Path(os.environ['MING_INSTALL_DIR'])/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
PY
