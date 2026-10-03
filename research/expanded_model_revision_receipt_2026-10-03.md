# Expanded model metadata receipt

Observed directly through the official Hugging Face model API and revision-pinned
configuration files on2026-10-03 around22:36 (Asia/Shanghai). No weights downloaded
or remote custom code executed during this inspection. All four API responses
reported `gated=false`. Repository creation is not necessarily release date.

| Official repository | Pinned revision | License reported |
| --- | --- | --- |
| [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) | `1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0` | Apache-2.0 |
| [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | `4d7ae4984b7db7de8f8457170b3f1a419ee76d52` | Apache-2.0 |
| [sensenova/SenseNova-U1.5-8B-MoT](https://huggingface.co/sensenova/SenseNova-U1.5-8B-MoT) | `9feeeab8a2792514d109cd34589342a2cc1d4ab2` | Apache-2.0 |
| [inclusionAI/Ming-Image-0.1-Design](https://huggingface.co/inclusionAI/Ming-Image-0.1-Design) | `208087ada1486931692c1896f38d4cd16ff3df82` | MIT |

Pinned Qwen configuration names `Qwen3_5ForConditionalGeneration`, model type
`qwen3_5`, and records Transformers `5.8.0.dev0`. Gemma names
`Gemma4ForConditionalGeneration`, model type `gemma4`, and records
`5.5.0.dev0`. These version strings are producer metadata, not a proven minimum
compatible package requirement. Both have no `auto_map` in the inspected config.
SenseNova names `NEOChatModel`, type `neo_chat`, with custom configuration/model
mapping and producer version `4.37.2`; inspect pinned source before execution.

SSH succeeded and current Slurm queue was empty. Host-side `pip show` did not
find Transformers/Hugging Face Hub in the existing environment. This does not
prove they are absent inside the Pyxis container: existing jobs rely on container
system packages. Next preflight must inspect the actual compute-container runtime,
then create an isolated expanded environment rather than upgrading the frozen
original-study environment in place. No new GPU experiment submitted yet.
