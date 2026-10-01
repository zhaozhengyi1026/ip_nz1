# Paper outline v1

Working title: **When T2I Judges Agree and Are Wrong: Budgeted Human Auditing
of Shared Evaluator Errors**

Status: result-grounded outline after the frozen formal test and 2026-09-30
novelty update. All numerical claims below come from tracked aggregate
artifacts. Failure-case taxonomy results are intentionally absent because the
exploratory visual review has not been completed.

## Abstract draft

Automatic vision-language judges make text-to-image evaluation scalable, but
human review is still needed when judge errors affect benchmark conclusions.
Under a limited review budget, a common strategy is to inspect examples on
which judges disagree. We test whether that strategy misses errors shared by
two holistic judges and whether disagreement between holistic and atomic
evaluation provides a better audit signal. We freeze two holistic judges, an
atomic question-answering pipeline, development-only calibration, five
deterministic acquisition rules, three review budgets, and a generator holdout
before revealing formal-test labels. On 2,600 EvalMuse image--prompt pairs,
78.3% of images and 79.2% of significant evaluator errors fall in the
holistic-agreement region; 65.1% of significant errors satisfy a stricter
same-direction common-error definition. At a 10% review budget,
disagreement-only selection recalls 11.0% of significant errors, whereas a
holistic--atomic discrepancy signal recalls 15.4%; the development-selected
combined rule recalls 13.2% and does not outperform discrepancy alone. The
same ordering appears on a 600-image held-out generator, but paired-bootstrap
intervals for the primary recall contrasts include zero. Atomic scoring uses
approximately twice as many visual calls as the two-holistic baseline, and
prompt-only claim generation dominates measured runtime. These results show
that holistic agreement is not a low-risk certificate in this setting, while
also demonstrating that a more elaborate combined selector need not improve
over a simpler discrepancy signal. We release a leakage-controlled audit
pipeline, immutable selection receipts, and aggregate reproducibility
artifacts.

## 1. Introduction

### Motivation

- T2I benchmarks increasingly depend on automatic VLM judges.
- Human labels are expensive, so the operational question is which examples to
  inspect, not merely whether aggregate metric correlation is high.
- Inter-judge disagreement is intuitive but cannot expose errors the judges
  share.

### Research question

Given a fixed human-review budget, which label-free signal best finds
large human-relative errors made by automatic T2I evaluators, and does it
transfer to a held-out generator?

### Contributions — safe wording

1. A preregistered fixed-budget audit of two cross-family holistic T2I judges
   against independent human scores, with all item selections frozen before
   formal-test labels were exported.
2. A measurement of the shared-error blind spot: most significant errors occur
   where the holistic judges agree, across all observed generator slices.
3. A matched-budget comparison of random, disagreement, prompt complexity,
   atomic-only, holistic--atomic discrepancy, and a development-selected
   combined rule, with paired prompt-cluster bootstrap uncertainty and a
   generator holdout.
4. A cost and failure-coverage account showing both the promise and the expense
   of atomic decomposition, plus a documented negative result for the combined
   rule.

Do not use “first” in these contributions. Correlated judge errors, misleading
consensus, trusted-set selection, evaluator drift, and T2I audits all have
direct prior art.

## 2. Related work

### T2I alignment evaluation

- CLIPScore, TIFA, VQAScore, EvalMuse, GenEval, GenEval 2, REVEALER.
- Distinguish metric construction from acquisition for human audit.

### Judge reliability and dependent errors

- Correlated Errors in Large Language Models.
- Agreement Overstates Evidence (closest conceptual neighbor).
- When the Judge Changes, So Does the Measurement.
- VLM Judges Can Rank but Cannot Score.

### Limited-label evaluation and active testing

- Query by Committee as historical disagreement sampling.
- Active Testing, Metric Match, prediction-powered evaluation, PRECISE.
- Distinguish population-statistic estimation from intentionally finding
  high-error items.

### T2I audit landscape

- FailureAtlas audits generator failures through active prompt search.
- DefaultShift audits semantic changes under acceleration.
- Bias at the End of the Score audits demographic behavior of reward models.
- Our scope is evaluator-error triage on a fixed image pool.

## 3. Problem formulation

- Unit: one prompt and one generated image.
- Human target: normalized overall alignment score `y_i`.
- Holistic scores: development-calibrated `s1_i`, `s2_i`.
- Audited automatic score: `(s1_i + s2_i) / 2`.
- Significant error: absolute audited error greater than 0.25.
- Agreement: absolute holistic-score difference at most 0.10.
- Common error: agreement plus both judges individually wrong by more than
  0.25 in the same direction.
- Acquisition objective: maximize Error Recall@B and Captured Error Mass@B,
  with Precision@B secondary.

## 4. Experimental design

### Data and isolation

- EvalMuse formal pool: 2,600 images; 2,000 seen-generator and 600 held-out
  Dreamina v2.0 Pro images.
- Prompt clusters are the bootstrap unit because some prompts have images from
  both seen and held-out generators.
- Describe development replacement and one-way label reveal.

### Judges and atomic pipeline

- Qwen3-VL-8B-Instruct and Gemma-3-12B-IT holistic judges.
- Qwen3-VL prompt-to-claim/question generation and image-level atomic scoring.
- Explicitly disclose that atomic and holistic judge A share a backend.
- Report 149/2,000 prompt groups without valid frozen atomic questions and 209
  image rows with atomic information unavailable.

### Acquisition rules

- Random, disagreement, complexity, atomic only, discrepancy, combined.
- Development-selected combined alpha = 0.25.
- Budgets: 5%, 10%, and 20%; primary budget 10%.

### Statistics

- 2,000 paired prompt-cluster bootstrap replicates, seed 6910.
- Main comparisons: combined minus discrepancy and combined minus disagreement.
- Fixed held-out generator supports transfer to this generator, not arbitrary
  unseen-generator generalization.

## 5. Results

### RQ1: Does holistic agreement certify low risk?

- Overall Pearson/Spearman disagreement--absolute-error association:
  0.032/0.038.
- 79.2% of significant errors are inside the agreement region.
- 65.1% of significant errors are common errors.
- Disagreement@10% captures 0.96% of common errors.
- Held-out: 83.1% of significant errors inside agreement and zero common errors
  captured by disagreement@10%.
- Use `agreement_errors_by_generator.png`.

### RQ2: Which signal finds errors at fixed budget?

- Use `formal_budget_curves.png` and the 10% primary table.
- Overall discrepancy: Recall 0.154, Precision 0.477, Mass 0.126.
- Overall combined: Recall 0.132, Precision 0.408, Mass 0.118.
- Overall disagreement: Recall 0.110, Precision 0.338, Mass 0.107.
- Random mean: Recall 0.101, Precision 0.311, Mass 0.101.
- Combined minus discrepancy Recall: -0.022, 95% CI [-0.045, 0.001].
- Combined minus discrepancy Precision: -0.069, 95% CI [-0.124, -0.014].
- State “inconclusive” for recall/mass intervals crossing zero; do not call
  them equivalent.

### RQ3: Does the result transfer to the held-out generator?

- Held-out discrepancy Recall/Precision/Mass: 0.160/0.633/0.141.
- Held-out combined: 0.135/0.533/0.125.
- Held-out combined minus discrepancy Recall: -0.025,
  95% CI [-0.067, 0.014].
- Same point-estimate ordering, but no claim about arbitrary new generators.

### RQ4: What does atomic information cost?

- Two holistic layers: 5,200 visual calls, 921.11 measured seconds.
- Atomic scoring: 10,462 visual calls, 877.85 measured seconds.
- Prompt-only generation: at least 7,404 successful calls and 26,485.41
  measured seconds; failed groups lack full timing.
- No independently frozen matched-cost extra-holistic baseline; explicitly
  withhold matched-cost superiority claims.

## 6. Discussion

### What the evidence supports

- Agreement sampling is poorly aligned with large-error discovery here.
- Atomic discrepancy can rank risky examples better than disagreement in point
  estimates, including on the held-out generator.
- A tuned linear combination can underperform its strongest component.

### Why combined may fail

- Disagreement receives positive weight even though its error association is
  nearly zero.
- Atomic and holistic Qwen signals are not independent.
- Isotonic calibration creates score plateaus and may affect ranking ties.
- Missing atomic information weakens uniform applicability.

These are hypotheses and limitations, not formally isolated causal findings.

### Relation to error-dependence work

- Our result is an applied T2I case of misleading agreement, not discovery of
  the general phenomenon.
- With only two holistic judges, estimating a rich correlation matrix or
  effective ensemble size is neither possible nor claimed.
- Our action is sending risky items to humans; dependence-aware preference
  filters instead retain trusted automatic consensus.

## 7. Limitations

- One dataset, one human-score construct, two holistic models, and one atomic
  backend.
- Possible public-data exposure of post-EvalMuse judge checkpoints cannot be
  ruled out from release dates.
- One fixed held-out generator, not random-effects generator inference.
- Atomic backend overlap with holistic judge A.
- Prompt-generation failures and lower-bound timing.
- No prereveal matched-cost third-judge baseline.
- Exploratory 64-case review completed by one reviewer: 39/64 visible failures,
  25/64 no clear failure, and 25/64 reference scores judged unreasonable. It
  must not be presented as confirmatory evidence or a replacement gold label.

## 8. Conclusion

In this frozen T2I audit, judge agreement hides rather than resolves many
large evaluator errors. Holistic--atomic discrepancy is a useful but costly
ranking signal, while the preregistered combined rule does not improve on that
signal alone. Limited human review should therefore be allocated using
validated acquisition objectives rather than treating consensus as evidence
of safety, and proposed audit signals should be compared against their
strongest component as well as disagreement and random review.
