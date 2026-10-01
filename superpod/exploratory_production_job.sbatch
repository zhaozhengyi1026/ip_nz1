#!/usr/bin/env bash
#SBATCH --job-name=exploratory-production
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
export PRODUCTION_DIR="$base_dir/ip_nz1/artifacts/exploratory-production-$SLURM_JOB_ID"
srun --container-image 'nvcr.io#nvidia/pytorch:25.08-py3' \
  --container-mounts "$base_dir:$base_dir" bash -s <<'RUN'
set -euo pipefail
export HF_HOME=/scratch/mscbdtspod2026/zzhaodn/huggingface
source /scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508/bin/activate
cd /scratch/mscbdtspod2026/zzhaodn/ip_nz1
python scripts/freeze_exploratory_runtime.py --output "$PRODUCTION_DIR/runtime-freeze.json"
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
  for family in qwen gemma; do
    if [[ "$family" == qwen ]]; then
      model=Qwen/Qwen3-VL-8B-Instruct
      revision=0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
    else
      model=google/gemma-3-12b-it
      revision=96b6f1eccf38110c56df3a15bffe176da04bfd80
    fi
    python scripts/run_holistic_smoke.py --manifest "$manifest" --image-root "$images" \
      --model "$model" --revision "$revision" --question-template alternative \
      --output "$PRODUCTION_DIR/$pool/$family-alternative-holistic.json"
  done
  python scripts/run_atomic_smoke.py --manifest "$manifest" --image-root "$images" \
    --questions "$questions" --model google/gemma-3-12b-it \
    --revision 96b6f1eccf38110c56df3a15bffe176da04bfd80 \
    --allow-question-generation-failures --output "$PRODUCTION_DIR/$pool/gemma-atomic.json"
done
RUN
