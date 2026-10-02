#!/usr/bin/env bash
#SBATCH --job-name=question-generation-canary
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
export CANARY_DIR="$base_dir/ip_nz1/artifacts/question-generation-canary-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
  --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
date -u
sha256sum scripts/regenerate_atomic_questions.py scripts/atomic_claims.py \
 scripts/generate_atomic_questions.py scripts/prepare_exploratory_canary.py \
 research/exploratory_question_generation_protocol_v1.md superpod/question_generation_canary.sbatch
for pool in development test; do
  if [[ "$pool" == development ]]; then
    manifest=research/artifacts/evalmuse_replacement_development_400_manifest.csv
    questions=research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json
  else
    manifest=research/artifacts/evalmuse_test_2600_manifest.csv
    questions=research/artifacts/qwen3vl-atomic-claim-questions-test-final.json
  fi
  subset="$CANARY_DIR/$pool"
  python scripts/prepare_exploratory_canary.py --manifest "$manifest" \
    --questions "$questions" --output-dir "$subset"
  python scripts/regenerate_atomic_questions.py --source "$subset/questions.json" \
    --output "$subset/reworded-questions.json"
done
RUN
