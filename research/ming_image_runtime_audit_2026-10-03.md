# Ming-Image first runtime audit

Official checkpoint revision: `208087ada1486931692c1896f38d4cd16ff3df82`.
Official companion repository inspected at
`3515cd7b1e3049fc517eed7d35020251cd06519a`:
[Ming-Image](https://github.com/inclusionAI/Ming-Image/tree/3515cd7b1e3049fc517eed7d35020251cd06519a).
This is a partial source review, not approval to execute every dependency.

The [pinned model card](https://huggingface.co/inclusionAI/Ming-Image-0.1-Design/blob/208087ada1486931692c1896f38d4cd16ff3df82/README.md)
documents one80GiB CUDA GPU, BF16,12steps, CFG1.0, recommended2048 square
or1024 for faster generation. A first canary should use1024, fixedseed6910,
one literal compositional prompt, and no optional prompt rewriting. Prompt
rewriting with a VLM would introduce a separate intervention/confounder.

`infer.py` supports `--revision`, `--validate-only`, and explicit output directory.
It imports local custom Bailing model/processor code, not a standard Diffusers
pipeline. CLI outputs overwrite image filenames within the supplied directory;
the project wrapper must create a new job-specific directory and reject reuse.
Generation returns images; no existing human reference score is available.

The companion requirements pin Torch2.4.0, Transformers4.57.1,
Diffusers0.36.0, NumPy1.23.1, transformer-engine1.11.0 and other exact versions.
Our inspected VLM runtime instead uses Python3.12/Torch2.8/Transformers5.17.
Do not install this requirements file into that shared environment. NumPy1.23.1
is a particular Python3.12 compatibility concern that needs a package metadata
check or a separate compatible Python runtime, not an assumption that upgrading
NumPy preserves the authors' validated configuration.

Next: inspect imported custom modules and package Python requirements, then
build an isolated environment/container receipt. Validate profile/task arguments
before committing GPU time. No Ming weights downloaded or generation submitted
at this audit stage. Model API parameter count alone excludes possible auxiliary
MLLM/storage costs; inspect the full snapshot file sizes before download.

## Direct package and checkpoint observations (23:05)

Official HF revision API with `blobs=true` reports16 weight files totaling
52,867,635,344 bytes (approximately49.24GiB), including a seven-shard MLLM
and connector weights. This is checkpoint storage, not an inference VRAM bound.
The6B headline is therefore not a complete download-size estimate.
PyPI NumPy1.23.1 metadata reports Python>=3.8 but no CPython3.12 wheels.
That alone does not prove every source build impossible; it does rule out
assuming a straightforward compatible binary installation on our Python3.12.

Imported custom modules include modeling_bailing_moe_v2, qwen2_5_vit,
configuration_bailingmm2, bailingmm_utils and inference_profile. A targeted
import/dangerous-call search on three entry modules is not a complete safety
review of these transitively imported files. Prefer a separate compatible
Python3.10/3.11 environment after checking all pinned binary dependencies;
do not force an unverified source build in the existing GPU environment.

## Dependency routing refinement (23:29)

Pinned Bailing MoE and Qwen2.5 vision source both wrap Transformer Engine imports
in `try/except (ImportError, OSError)`. The MoE entry comments say its TE import
is unused; the vision source documents a native RMSNorm fallback. Thus TE
compilation is not established as a mandatory inference prerequisite. Check the
actual fallback implementation and import all modules before running; do not
claim a fully compatible runtime solely from these comments.

Official PyPI file metadata has CPython3.10 Linux wheels for NumPy1.23.1 and
Torch2.4.0. Transformer-engine1.11.0 has no cp310-tagged Linux wheel in its
top-level release listing; it may use platform-independent/meta packages, so
this does not alone prove installation requires a full build.

A separate Python3.10 environment with the pinned non-TE dependencies and eager
attention is now the preferred first import canary. Omitting optional TE is a
declared departure from the supplied full requirements, not a claim to reproduce
the authors' entire validated training stack. Record native fallback usage and
compare numerical outputs if an optimized backend is later introduced.

## Concrete preflight observations (23:55)

SuperPOD exposes `/usr/bin/python3.10` (3.10.12), pip22.0.2 and the venv
module. Environment creation and package installation have not yet been done.
The pinned vision source implements the native RMSNorm fallback: normalization
uses float32 variance, then casts the weighted result back to input dtype.
Both eager and SDPA vision attention implementations exist, but the CLI notes
that the Bailing LLM supports eager or flash attention, not SDPA. Use eager
for the first complete-model import/generation check.

Important: `--validate-only` first calls `resolve_model_directory`, whose Hub
branch downloads an unrestricted snapshot. Thus it is not a lightweight remote
metadata probe. The new project probe retrieves only two pinned config files
(1000 bytes total), without executing custom code or downloading weights.
Their declared capability supports single-frame text-to-image; the missing
legacy root profile (404) is permitted when component capabilities are present.
This is metadata compatibility, not a successful runtime or VRAM test.

Receipt: `artifacts/ming_checkpoint_metadata_2026-10-03.json`.
