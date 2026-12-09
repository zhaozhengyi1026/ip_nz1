#!/usr/bin/env bash
#SBATCH --job-name=geneval-runtime
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gpus-per-node=1
#SBATCH --time=00:45:00
#SBATCH --output=Temp/runs/20261106/geneval-runtime-%j.out
#SBATCH --error=Temp/runs/20261106/geneval-runtime-%j.err
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
: "${GENEVAL_RUNTIME_STAGE:?immutable runtime stage required}"
: "${GENEVAL_ENTRY_GATE:?passed entry receipt required}"
export GENEVAL_PROBE_RUN="$PWD/Temp/runs/20261106/geneval-runtime-$SLURM_JOB_ID"
export GENEVAL_PROBE_ENV="$PWD/Temp/envs/original-geneval-probe-$SLURM_JOB_ID"
mkdir "$GENEVAL_PROBE_RUN"
test ! -e "$GENEVAL_PROBE_ENV"
unset ENROOT_RUNTIME_PATH ENROOT_CACHE_PATH ENROOT_DATA_PATH ENROOT_TEMP_PATH
export GENEVAL_ENGINE_TMP=/raid/local/containers/enroot-runtime/user-$(id -u)/ip_nz1-Temp/runtime-$SLURM_JOB_ID
mkdir -p "$(dirname "$GENEVAL_ENGINE_TMP")"
mkdir -m 0700 "$GENEVAL_ENGINE_TMP"
unset TMPDIR
export ENROOT_TEMP_PATH="$GENEVAL_ENGINE_TMP" ENROOT_MAX_PROCESSORS=8
base=/scratch/mscbdtspod2026/zzhaodn
uri='registry-1.docker.io#pytorch/pytorch:sha256:82e0d379a5dedd6303c89eda57bcc434c40be11f249ddfadfd5673b84351e806'
python3 - "$GENEVAL_RUNTIME_STAGE" "$GENEVAL_ENTRY_GATE" "$uri" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);g=json.loads(Path(sys.argv[2]).read_text())
assert g['passed'] and g['requested_uri']==sys.argv[3] and g['requested_digest_pinned']
for path,sha in json.loads((p/'source-hashes.json').read_text()).items():
 assert hashlib.sha256((p/path).read_bytes()).hexdigest()==sha,path
PY
srun --container-image="$uri" --container-mounts="$base:$base" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GENEVAL_PROBE_RUN/tmp" TMP="$GENEVAL_PROBE_RUN/tmp" TMPDIR="$GENEVAL_PROBE_RUN/tmp"
export PIP_CACHE_DIR="$GENEVAL_PROBE_RUN/pip-cache" XDG_CACHE_HOME="$GENEVAL_PROBE_RUN/cache" PIP_CONFIG_FILE=/dev/null
export MPLCONFIGDIR="$GENEVAL_PROBE_RUN/matplotlib" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
unset PYTHONPATH
mkdir "$TEMP"
test ! -e "$GENEVAL_PROBE_ENV"
python -m venv --system-site-packages "$GENEVAL_PROBE_ENV"
source "$GENEVAL_PROBE_ENV/bin/activate"
python -u "$GENEVAL_RUNTIME_STAGE/scripts/run_original_geneval_runtime_probe.py" \
 --probe "$GENEVAL_RUNTIME_STAGE/protocol/probe.json" \
 --requirements "$GENEVAL_RUNTIME_STAGE/requirements-original-geneval-smoke.txt" \
 --upstream "$GENEVAL_RUNTIME_STAGE/upstream/evaluate_images.py" \
 --output "$GENEVAL_PROBE_RUN/probe" --install
RUN
