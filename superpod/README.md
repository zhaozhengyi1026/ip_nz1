# SuperPOD smoke-test bundle

This directory contains the reproducible preflight steps for the 10-image
evaluator smoke test. Do not start the 400-image pilot until every preflight gate
has a saved artifact.

## Required user/environment information

- SSH host, port and user, or the institution's login command.
- Scheduler type and partition/queue.
- GPU model, memory, GPU count and job wall-time limit.
- Project scratch/storage directory with at least 150 GB available.
- Whether compute nodes have outbound Hugging Face access.
- A Hugging Face account/token with accepted Gemma 3 terms.

Never commit an SSH key, password, token, or generated shell environment file.

## Preflight sequence

1. Copy the repository to project storage.
2. Run `bash superpod/preflight.sh <artifact-directory>` on the actual compute
   node, not only the login node.
3. Create a clean Python environment and install `superpod/requirements-smoke.txt`.
4. Authenticate to Hugging Face using the cluster's approved secret mechanism.
5. Run `python superpod/inspect_model_access.py --output <artifact.json>`.
6. Review exact revisions and tokenizer results before downloading all model
   shards or starting image inference.
7. Download/mount EvalMuse images and verify the 10 paths in
   `research/artifacts/evalmuse_smoke_manifest_10.csv`.

For the current HKUST allocation, `superpod/preflight_job.sbatch` is the first
scheduled gate. It requests one GPU for ten minutes on `normal`, follows the
cluster's 1-GPU-to-28-CPU allocation ratio, and runs the check inside NVIDIA's
PyTorch 25.08 container. Submit it only from the synchronized scratch worktree.

After that gate succeeds, `superpod/setup_env_job.sbatch` creates a persistent
virtual environment under project scratch. It inherits the container's tested
PyTorch build, installs only the remaining smoke-test dependencies, and freezes
the resolved package set to `artifacts/pip-freeze-setup.txt`.

Once the user has logged in with a read-only Hugging Face token under the
project `HF_HOME`, submit `superpod/model_access_job.sbatch`. It runs on the CPU
partition, records exact model revisions and tokenizer variants, and never
writes the token to an artifact.

## Hard gates

- `nvidia-smi` must succeed in the scheduled job.
- PyTorch must report CUDA available and bfloat16 support must be recorded.
- At least 150 GB of project storage must be available before extracting images.
- `Qwen/Qwen3-VL-8B-Instruct` must be accessible.
- `google/gemma-3-12b-it` must be accessible after license acceptance.
- Exact Hugging Face commit revisions must be written to an artifact.
- Yes/No token variants must be inspected per tokenizer; do not assume that the
  same strings are single tokens for both models.

## Proposed resource request

The minimum practical first request is one GPU with at least 40 GB memory for
sequential bfloat16 smoke testing. An 80 GB A100/H100/H800 class GPU provides
more margin for Gemma 3 12B, image inputs and unquantized logits. This is a
request candidate, not a verified requirement; the preflight run determines the
actual peak usage and whether quantization or multi-GPU placement is needed.
