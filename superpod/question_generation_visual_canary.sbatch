#!/usr/bin/env bash
#SBATCH --job-name=question-visual-canary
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
export VISUAL_DIR="$base_dir/ip_nz1/artifacts/question-visual-canary-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
 --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
sha256sum scripts/run_atomic_smoke.py superpod/question_generation_visual_canary.sbatch
for pool in development test; do
  source_dir=artifacts/question-generation-canary-629061/$pool
  if [[ "$pool" == development ]]; then
    images=data/evalmuse_replacement_400/images
  else
    images=data/evalmuse_test_2600/images
  fi
  python scripts/run_atomic_smoke.py --manifest "$source_dir/manifest.csv" \
   --questions "$source_dir/reworded-questions.json" --image-root "$images" \
   --question-template original --allow-question-generation-failures \
   --output "$VISUAL_DIR/$pool/qwen-reworded-atomic.json"
done
RUN
