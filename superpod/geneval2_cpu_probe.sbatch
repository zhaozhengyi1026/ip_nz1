#!/usr/bin/env bash
#SBATCH --job-name=geneval2-cpu-probe
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=cpu
#SBATCH --qos=cpu_qos
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:02:00
#SBATCH --output=Temp/runs/20261019/geneval2-cpu-probe-%j.out
#SBATCH --error=Temp/runs/20261019/geneval2-cpu-probe-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python3 -u - <<'PY'
import json, platform, socket, urllib.request
with urllib.request.urlopen('https://huggingface.co/api/models/Qwen/Qwen-Image',timeout=30) as response:
    value=json.load(response)
print(json.dumps({'stage':'cpu_probe_success','host':socket.gethostname(),
                  'python':platform.python_version(),'model':value['id'],'revision':value['sha']}),flush=True)
PY
