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
