# Expanded GPU research stage

## Authority and resource observation

On2026-10-03 the user explicitly encouraged more comprehensive GPU experiments
under the160-hour allocation, replacing the earlier choice to avoid new
experiments. Preserve existing negative results; new experiments are a separate
post-reveal study, not retrospective repair of the original protocol.

At22:23 SuperPOD access works and the user queue is empty. Account reporting for
October1–3 shows5.41/160 GPU-hours used. `savail -p normal` reports multiple idle
nodes. Shared scratch reports75GB used of5TB; this is filesystem availability,
not proof of the personal storage quota. Existing container-compatible Python
environment is present. Cached model directories include Qwen3-VL8B, Gemma3-12B
and Qwen2-VL7B; a cache directory alone does not prove a complete usable snapshot.
Qwen2-VL is not a third independent model family.

## First stage: approximately20 GPU-hours, then review

1. **Full extraction robustness:** vary the prompt-to-claims stage as well as
   question wording. Freeze a bounded template set after development-only
   structural/semantic checks, preserve questions and failures, then run the
   same sampled pools. The previous wording supplement held extraction fixed
   and cannot answer this question. Do not simply choose low-coverage successes
   or test failures as a favorable evaluation subset.
2. **Measured resource controls:** use fresh production runs with load time,
   per-call inference, input/output tokens, GPU memory, failure timings and
   upfront whole-pool cost recorded. Compare atomic acquisition with additional
   holistic calls under an explicit resource budget. New timing can characterize
   the new study but cannot fill missing historical measurements.
3. **Independent-family judge, if feasible:** inspect official model metadata,
   license, pinned revision, image processing and Yes/No probability support;
   use a small Slurm smoke test before downloading/running a full dataset.
   Keep the original audited target fixed for acquisition comparisons. If the
   target is changed, analyze it as a distinct question rather than claiming
   selector improvement.
4. **CPU-only controls in parallel:** finish whole-pool uniform-random analysis
   from the1800 saved selections, and consider a separately declared
   development-reference-percentile control without altering the original rule.

Use the existing400-row development and original/follow-up test pools for the
initial controls. Labels are already known: source/sampling isolation and
pre-evaluation freezes remain useful but cannot make these new studies first
confirmatory evidence. Any new independently isolated benchmark requires a
separate sampling/exposure protocol, not renaming an existing pool.

## Operational gates

## Updated model shortlist (22:33, official cards inspected)

The user explicitly requested newer open models, including multiple VLM and
T2I families. Older Qwen3-VL/Gemma3 remain historical controls, not the focus
of the new-model stage. This shortlist is not a claim of runnable certification
or exhaustive coverage of the newest releases. Pin exact revisions and verify
download access, dependency versions, preprocessing and scoring before running.

- VLM priority: [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B),
  official August 2026 citation, native image/video input, Apache-2.0.
  Disable thinking explicitly before testing direct Yes/No likelihoods.
- VLM priority: instruction-tuned Gemma4, starting with the
  [26B-A4B-it repository](https://huggingface.co/google/gemma-4-26B-A4B-it).
  Official family card reports Apache-2.0 and vision support; choose the
  instruction-tuned checkpoint, not the similarly named pretrained model.
  MoE activated size does not equal total weight memory.
- Unified exploratory candidate:
  [SenseNova-U1.5-8B-MoT](https://huggingface.co/sensenova/SenseNova-U1.5-8B-MoT),
  September 2026 technical report, Apache-2.0. HF lists roughly18B total
  parameters despite the8B name. Its custom-code inference needs inspection;
  understanding and generation must be evaluated as separate tasks.
- T2I priority:
  [Ming-Image-0.1-Design](https://huggingface.co/inclusionAI/Ming-Image-0.1-Design),
  recent September release candidate, MIT, roughly6B; design/text rendering
  specialization requires a separate general-composition prompt stratum.
- T2I cross-family control:
  [FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B).
  Inspect its exact license and inference recipe before acceptance; it is not
  presented as a September release merely because the card was recently crawled.
- Large-family reserve:
  [Ling-3.0-flash-VL](https://huggingface.co/inclusionAI/Ling-3.0-flash-VL),
  MIT,124B total/5.5B active. Official80GB-card recipe uses tensor parallel8;
  defer this expensive candidate until smaller-model experiments justify it.

No new-model job has been submitted at this shortlist stage. Fresh T2I outputs
need independent human reference assessment before evaluator-error claims;
agreement between these models alone is not ground truth.

Follow the [official quick start](https://hkust-hpc-docs.readthedocs.io/latest/quick-start/index.html):
heavy computation only through Slurm compute jobs; start small, inspect results
and scale. Request one GPU by default and do not set manual memory requests.
Refresh resource availability before larger jobs. Preserve previous source
freezes, snapshots and output receipts. New scripts/templates/output directories
are separate, and transfers use rsync without deletion or remote Git resets.

Do not stop solely because results are negative, or spend the allocation solely
to consume it. At the first-stage review, report completed jobs, actual charged
GPU-hours, question validity/coverage, reference-label uncertainty, acquisition
intervals and costs. Advance variants using development-only gates, not favorable
test scores. No expanded-stage job has been submitted at this document's creation.
