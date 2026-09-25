# Phase 1: Direct-neighbor and feasibility audit

Updated: 2026-09-25

## Candidate research question

Under a fixed human review budget, can holistic–atomic discrepancy select T2I
samples containing evaluator errors that inter-judge disagreement misses, and
does the selection rule transfer to a held-out image generator at matched
inference cost?

This is an error-discovery/triage objective. It is not an estimator of overall
benchmark performance and does not claim unbiased leaderboard recovery.

## Direct-neighbor findings so far

| Work | Objective and unit | Selection/audit signal | Human-budget objective | Transfer/cost | Consequence for this project |
| --- | --- | --- | --- | --- | --- |
| GenEval 2 (Kamath et al., 2025) | Audit GenEval benchmark drift; build an 800-prompt successor benchmark; improve human alignment | Compares holistic VQAScore with atom-level TIFA/Soft-TIFA; Soft-TIFA aggregates primitive-level probabilities | No top-B sample-selection experiment found so far | Compares VQA backends released at different times and eight T2I generators; argues atomic decomposition is more robust to output distribution shift | Stronger overlap than a generic atomic-metric citation. We cannot claim first holistic-vs-atomic drift analysis or first cross-generator robustness evidence. Remaining candidate novelty is fixed-budget instance triage using discrepancy as an acquisition signal. |
| Active Testing (Kossen et al., ICML 2021) | Estimate test risk accurately with few acquired test labels | Acquisition based on predictive distributions, with bias-corrected estimation | Yes, but targets accurate aggregate risk estimation rather than enrichment for high-error instances | General supervised settings; not T2I-specific | Establishes that actively choosing test labels and correcting selection bias are old. Our primary target must remain error discovery, not aggregate estimation. |
| Metric Match (Unell et al., 2026) | Estimate/classify LLM-judge correlation reliability from limited human annotations | Choose a subset whose synthetic-label reliability statistic matches the population | Yes; correlation estimation and deployment-threshold classification | Reports cost model across 15 text datasets | Very close judge meta-evaluation neighbor, but target differs: representative reliability estimation versus intentionally finding high-error cases. It is not an error-recall baseline unless the paper defines a compatible acquisition objective. |
| EvalMuse (Ding et al., 2024/2025) | Fine-grained T2I alignment dataset and learned evaluators | Overall and element-level human annotations; FGA-BLIP2/PN-VQA | Dataset, not a fixed-budget evaluator-error triage method | Repository advertises 40,000 image-text pairs and >1M annotations | Promising source pool, but fields, splits, image availability, generator IDs, licenses, and independence between overall and element labels still require inspection. Human element annotations must not leak into the selector. |
| FailureAtlas (Chen et al., 2025) | Actively discover systematic failure slices of T2I generators by searching an entity–attribute prompt space | Tree search, rule pruning, and an online predictor prioritize likely generator failures; generated images are checked by a Qwen2-VL-72B multiple-choice evaluator | Uses limited compute/query budgets to accelerate failure-slice discovery, not limited human-label acquisition | Evaluates multiple T2I generators and reports roughly 2× prioritization speed-up; human study checks the automatic evaluator | Important “active error discovery” neighbor, but the audited object differs. It searches for generation capability failures by creating new prompts/images; this project freezes an existing image pool and searches for errors made by automatic evaluators relative to human labels. We cannot broadly claim first budgeted T2I error discovery. |

## Critical overlap with GenEval 2

GenEval 2 already reports all of the following:

- benchmark drift of an automated T2I evaluator as newer generators appear;
- human evaluation over outputs from eight T2I models;
- holistic VQAScore versus atom-decomposed TIFA/Soft-TIFA;
- atom-level and prompt-level human labels;
- robustness comparisons using several VQA backends;
- evidence that Soft-TIFA is less affected than VQAScore by generator-output
  distribution shift.

It does **not yet appear** to report the proposed fixed-budget experiment:

1. freeze an audited holistic score;
2. rank individual prompt-image pairs without human labels;
3. reveal only the top B human labels;
4. optimize/report Error Recall@B or Captured Error Mass@B;
5. compare discrepancy selection against disagreement, atomic-only, complexity,
   and matched-cost extra-judge baselines.

This absence must be verified against the full paper, appendix, released code,
and subsequent/citing work before making a novelty claim.

## Boundary relative to FailureAtlas

FailureAtlas makes broad claims about active exploration and efficient T2I error
discovery. Our language must therefore distinguish three objects:

- **FailureAtlas target:** failure of a T2I generator to render an actively
  constructed entity–attribute prompt.
- **FailureAtlas acquisition cost:** image-generation and automatic-evaluation
  compute over a combinatorial prompt tree.
- **This project target:** error of a frozen automatic evaluator on an already
  existing prompt–image pair, measured against a hidden human score.
- **This project acquisition cost:** the number of human labels revealed from a
  fixed pool, with automatic inference cost reported separately.

FailureAtlas's online prioritizer and error-discovery framing are relevant prior
art. However, it does not provide evidence for holistic–atomic discrepancy as a
human-audit acquisition signal, nor does its automatically judged generation
failure label constitute an independent human reference for evaluator error.

## Data feasibility questions

For EvalMuse, verify directly from the released files:

- Are image files or stable image URLs actually included?
- Is there a per-image overall alignment rating independent of element labels?
- Are raw raters available, or only aggregates?
- Is the generator/model identifier present and trustworthy?
- How many distinct prompts and images per prompt exist?
- Can prompts and near-duplicates be grouped for leakage-safe splitting?
- What licenses govern images, annotations, and redistribution?
- Which portions were used to train released EvalMuse evaluators?

If generator IDs are absent, the held-out-generator claim must be dropped or a
different dataset used. If overall human scores are derived from element labels,
they cannot serve as an independent reference for the central discrepancy test.

### EvalMuse repository audit (initial)

The released dataset currently looks technically suitable for a pilot:

- The Hugging Face repository is approximately 54.6 GB and includes split image
  archives, so a full local download should be deferred until compute/storage is
  confirmed.
- The previewed schema contains `prompt_id`, `prompt`, `img_path`, `total_score`,
  `element_score`, and three-rater arrays. Thus an overall human score appears to
  be collected directly rather than reconstructed by averaging elements.
- Generator identity is encoded in the image path, with examples including
  SDXL-Turbo, Playground v2.5, Kandinsky 3, IF, PixArt-Sigma, PixArt-alpha,
  SSD-1B, SDXL, SD 1.5, and SD 1.2. This is promising for a generator holdout.
- Multiple generator outputs share a `prompt_id`, so prompt-grouped splitting is
  feasible and essential.
- The public dataset viewer currently fails schema generation because
  `element_score` has heterogeneous keys/types. We should parse the released JSON
  directly rather than rely on Hugging Face `datasets` auto-loading.
- The GitHub repository is Apache-2.0, while the Hugging Face dataset card says
  BSD-3-Clause. Image/content redistribution rights still need separate scrutiny;
  these two code/dataset labels should not be treated as resolving upstream image
  rights.
- The card says `test.json` annotations “will be available later”; the usable
  human labels therefore appear to be primarily in `train_list.json`. We must not
  assume a conventional annotated test split exists.

Important methodological caution: the same annotation task contains both
`total_score` and `element_score`. Even if `total_score` is not numerically derived
from elements, the two may not be cognitively independent. The selector must use
only automatically generated atomic scores, never released human element scores.

## Current decision

Status: **continue with caution**.

The project is not identical to GenEval 2, but its defensible contribution is
narrower than the broad framing “addressing benchmark drift.” The working claim
must be restricted to budgeted per-instance error discovery, conditional on a
full neighbor search and a viable independently labeled dataset.

## Immediate next actions

1. Inspect the EvalMuse repository download script, metadata schema, processing
   code, dataset card, and license.
2. Inspect the GenEval 2 paper/code for any top-B selection or human-label
   acquisition experiment not visible in the abstract/main framing.
3. Search citing and concurrent work for combinations of T2I/VLM evaluator
   auditing, agreement failure, active testing, and holistic–atomic discrepancy.
4. Produce a data go/no-go decision before requesting SuperPOD compute.

## Primary sources checked

- GenEval 2 paper: https://arxiv.org/abs/2512.16853
- GenEval 2 repository: https://github.com/facebookresearch/GenEval2
- Active Testing: https://proceedings.mlr.press/v139/kossen21a.html
- Metric Match: https://arxiv.org/abs/2606.15029
- EvalMuse repository: https://github.com/DYEvaLab/EvalMuse
