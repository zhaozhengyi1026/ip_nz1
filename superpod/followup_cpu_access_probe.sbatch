#!/usr/bin/env bash
#SBATCH --job-name=followup-cpu-access-probe
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --qos=cpu_qos
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:02:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
# Native standard-library Python only: no GPU/container, tokens, labels or images.
python3 -u - <<'PY'
import json
import platform
import socket
import urllib.request
print(json.dumps(dict(stage='python_started',host=socket.gethostname(),python=platform.python_version())),flush=True)
url='https://huggingface.co/api/datasets/DY-Evalab/EvalMuse/revision/fd2087b4bde6486ee1358a4ee546e3ee6c1860a6'
with urllib.request.urlopen(url,timeout=30) as response:
    payload=response.read(1048577)
    if len(payload)>1048576:
        raise ValueError('unexpectedly large metadata response')
    metadata=json.loads(payload)
    if metadata.get('sha')!='fd2087b4bde6486ee1358a4ee546e3ee6c1860a6':
        raise ValueError('dataset revision mismatch')
    print(json.dumps(dict(stage='metadata_access_ok',revision=metadata['sha'],response_bytes=len(payload),
        human_labels_read=False,image_bytes_downloaded=0)),flush=True)
PY
