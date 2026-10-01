#!/usr/bin/env bash
#SBATCH --job-name=resource-template-canary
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
export CANARY_DIR="$base_dir/ip_nz1/artifacts/resource-template-canary-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
  --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
date -u
sha256sum scripts/exploratory_prompt_templates.py scripts/run_holistic_smoke.py \
  scripts/run_atomic_smoke.py research/exploratory_resource_template_protocol_v1.md \
  superpod/resource_template_canary.sbatch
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
  subset="$CANARY_DIR/$pool"
  python scripts/prepare_exploratory_canary.py --manifest "$manifest" \
    --questions "$questions" --output-dir "$subset"
  for family in qwen gemma; do
    if [[ "$family" == qwen ]]; then
      model=Qwen/Qwen3-VL-8B-Instruct
      revision=0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
    else
      model=google/gemma-3-12b-it
      revision=96b6f1eccf38110c56df3a15bffe176da04bfd80
    fi
    python scripts/run_holistic_smoke.py --manifest "$subset/manifest.csv" --image-root "$images" \
      --model "$model" --revision "$revision" --question-template verification \
      --repeat-first --batch-check-size 2 --output "$subset/$family-verification-holistic.json"
  done
  python scripts/run_atomic_smoke.py --manifest "$subset/manifest.csv" --image-root "$images" \
    --questions "$subset/questions.json" --question-template verification \
    --allow-question-generation-failures --output "$subset/qwen-verification-atomic.json"
done
RUN
