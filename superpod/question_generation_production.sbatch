#!/usr/bin/env bash
#SBATCH --job-name=question-generation-production
#SBATCH --account=mscbdtspod2026
#SBATCH --partition=normal
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --time=03:00:00
#SBATCH --output=artifacts/slurm-%x-%j.out
#SBATCH --error=artifacts/slurm-%x-%j.err
set -euo pipefail
base_dir=/scratch/mscbdtspod2026/zzhaodn
cd "$base_dir/ip_nz1"
export PRODUCTION_DIR="$base_dir/ip_nz1/artifacts/question-generation-production-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/freeze_question_generation_runtime.py --output "$PRODUCTION_DIR/runtime-freeze.json"
for pool in development test; do
  if [[ "$pool" == development ]]; then
    manifest=research/artifacts/evalmuse_replacement_development_400_manifest.csv
    questions=research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json
    images=data/evalmuse_replacement_400/images
  else
    manifest=research/artifacts/evalmuse_test_2600_manifest.csv
    questions=research/artifacts/qwen3vl-atomic-claim-questions-test-final.json
    images=data/evalmuse_test_2600/images
  fi
  result_dir="$PRODUCTION_DIR/$pool"
  python scripts/regenerate_atomic_questions.py --source "$questions" \
   --output "$result_dir/reworded-questions.json"
  python scripts/validate_reworded_questions.py --source "$questions" \
   --artifact "$result_dir/reworded-questions.json"
  python scripts/run_atomic_smoke.py --manifest "$manifest" \
   --questions "$result_dir/reworded-questions.json" --image-root "$images" \
   --question-template original --allow-question-generation-failures \
   --output "$result_dir/qwen-reworded-atomic.json"
done
RUN
