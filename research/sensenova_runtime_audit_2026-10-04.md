# SenseNova-U1.5 initial runtime audit (not yet runnable approval)

Pinned weights: `sensenova/SenseNova-U1.5-8B-MoT`, revision `9feeeab8a2792514d109cd34589342a2cc1d4ab2`. Official source branch `feat/u1.5` resolved at this audit to commit `48bf8275478f2216d2e846f48bf7627bf56b1301`; do not use a moving branch for an experiment.

Sources: [model repository](https://huggingface.co/sensenova/SenseNova-U1.5-8B-MoT), [pinned dependency manifest](https://github.com/OpenSenseNova/SenseNova-U1/blob/48bf8275478f2216d2e846f48bf7627bf56b1301/pyproject.toml), [installation guide](https://github.com/OpenSenseNova/SenseNova-U1/blob/48bf8275478f2216d2e846f48bf7627bf56b1301/docs/installation.md). These are upstream claims/code, not measured performance in this project.

## Observed metadata and interface

- Model-card license is Apache-2.0. The safetensors index declares 35,065,708,928 tensor bytes (about 32.66 GiB). The 8B name is not total BF16 weight memory; add runtime memory, vision inputs, cache and allocator overhead before estimating H800 fit. No weights were downloaded in this audit.
- Config advertises NEOChatModel/neo_chat and custom AutoConfig/AutoModel mappings, but the pinned HF sibling listing contains no Python source files. A generic `trust_remote_code=True` loader is not sufficient evidence of an available implementation. The official Python package registers native model classes at import.
- Upstream pyproject pins torch2.8.0/torchvision0.23.0, permits Transformers4.57.1–<6, HFHub0.34–<2, Python3.10–<3.14, and pins Pillow12.0.0. The installation guide recommends Python3.11/CUDA12.8 and a locked uv environment. FlashAttention is optional; do not install into or replace existing production environments without a separate compatibility stage.
- Targeted source reading: `package_init.py`, `modeling_neo_chat.py` import path and chat/generate methods, and `modeling_qwen3.py` imports/backend dispatch/understanding attention. This is a partial import/interface audit, not a complete security certification. Further transitive modules still need review.
- `chat` constructs image placeholders using grid dimensions, then decodes generation output as a tensor. It is not a drop-in probability API. Lower-level `generate` forwards keyword arguments to the language model and may permit return_dict_in_generate/output_scores, but this must be tested rather than asserted. Reproduce the native conversation and preprocessing; do not substitute an unrelated AutoProcessor.
- Understanding attention in `forward_und` explicitly asserts the eager implementation. The configurable flash/SDPA dispatcher is used elsewhere; the presence of SDPA fallback does not establish that understanding supports a generic SDPA model flag. Avoid treating the two paths as interchangeable.
- The Qwen module uses Transformers internal cache/mask/model APIs and a hub-kernel decorator. Bounded dependency ranges are not evidence that all versions work. Verify import/config construction without weights, explicit backend choices and absence of optional kernel downloads before a real GPU canary.

## Current artifacts and limitations

Small official files downloaded to `Temp/SenseNova-audit-20261004`; config SHA `6497591f64cb0dd6917fbb10c0cd13024e5817179a9aa3700998eb137a553d6b`, tensor index SHA `14bd9eda56dc3d520fe6127bf158b2eed292d3a7ac73667586390eb8e03491b9`, pyproject SHA `88fd29a0f70a9b26fff424abdc2452d42cae00f2e46ed35c68f60faf14c84152`.

The official Git clone is still an observed live local process, not assumed complete. Public GitHub tree API returned rate-limit exceeded; pinned raw-file downloads provided the specific interface/dependency evidence above. No authenticated API token was requested, and no custom code was executed or weights instantiated. Do not call this a working third VLM or a successful GPU test.

Next gate: complete a pinned source snapshot and targeted transitive import review, isolated dependency/import check, native preprocessing/token-format smoke, then bounded image Yes/No generation with full first-token scores and failures retained. Only afterwards consider a development cohort. Its Qwen-derived text backbone must also be disclosed: a different vendor/architecture is not proof of statistically independent judge errors.
