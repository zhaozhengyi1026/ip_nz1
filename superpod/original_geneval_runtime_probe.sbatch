#!/usr/bin/env bash
#SBATCH --job-name=geneval-old-runtime
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=00:45:00
#SBATCH --output=Temp/runs/20261019/geneval-old-runtime-%j.out
#SBATCH --error=Temp/runs/20261019/geneval-old-runtime-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export GENEVAL_PROBE_RUN="$PWD/Temp/runs/20261019/geneval-old-runtime-$SLURM_JOB_ID"
export GENEVAL_PROBE_ENV="$PWD/Temp/envs/original-geneval-probe-$SLURM_JOB_ID"
mkdir "$GENEVAL_PROBE_RUN"
# Digest-pinned base has Python3.10; install pinned cu118 wheels ONLY in a new venv.
# The base cu117 Torch is never used for inference.
srun --container-image='docker.io#pytorch/pytorch@sha256:82e0d379a5dedd6303c89eda57bcc434c40be11f249ddfadfd5673b84351e806' \
 --container-mounts="$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
export TEMP="$GENEVAL_PROBE_RUN/tmp" TMP="$GENEVAL_PROBE_RUN/tmp" TMPDIR="$GENEVAL_PROBE_RUN/tmp"
export PIP_CACHE_DIR="$GENEVAL_PROBE_RUN/pip-cache" XDG_CACHE_HOME="$GENEVAL_PROBE_RUN/cache"
export MPLCONFIGDIR="$GENEVAL_PROBE_RUN/matplotlib" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
unset PYTHONPATH
mkdir "$TEMP"
test ! -e "$GENEVAL_PROBE_ENV"
python -m venv --system-site-packages "$GENEVAL_PROBE_ENV"
source "$GENEVAL_PROBE_ENV/bin/activate"
python -u scripts/run_original_geneval_runtime_probe.py \
 --probe Temp/runs/20261019/geneval-environment-source-probe-1834/probe.json \
 --requirements superpod/requirements-original-geneval-smoke.txt \
 --upstream external/GenEval-original-20261019/evaluation/evaluate_images.py \
 --output "$GENEVAL_PROBE_RUN/probe" --install
RUN
