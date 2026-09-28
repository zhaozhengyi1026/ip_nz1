#!/usr/bin/env bash
#SBATCH --job-name=qwen3vl-atomic-q-test-retry
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --gpus-per-node=1
#SBATCH --time=04:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err

set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
work_dir="$base_dir/ip_nz1"
env_dir="$base_dir/envs/pytorch2508"
manifest="$work_dir/research/artifacts/evalmuse_test_2600_atomic_retry_manifest.csv"
output="$work_dir/artifacts/qwen3vl-atomic-claim-questions-test-retry-${SLURM_JOB_ID}.json"

cd "$work_dir"
mkdir -p artifacts "$base_dir/huggingface"
test -s "$manifest"
set +e
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' --container-mounts "$base_dir:$base_dir" \
  bash -lc "export HF_HOME='$base_dir/huggingface'; source '$env_dir/bin/activate'; python '$work_dir/scripts/generate_atomic_claim_questions.py' --manifest '$manifest' --output '$output' --repeat-first"
status=$?
set -e
if [[ $status -ne 0 && $status -ne 2 ]]; then
  exit "$status"
fi
python3 scripts/validate_atomic_question_job_output.py \
  --manifest "$manifest" --artifact "$output"
echo "generation exit=$status accepted after exact retry coverage validation"
