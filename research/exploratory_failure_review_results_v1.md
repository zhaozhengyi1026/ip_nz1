# Exploratory 64-case failure review

Date: 2026-10-01
Status: post-reveal exploratory analysis; not part of the frozen formal ranking test

## Validation and scope

One reviewer (`zzy`) completed all 64 frozen cases. The annotation validator
confirmed exact sample coverage, frozen stratum/pool metadata, English taxonomy
values, and the `no_clear_failure` / `not_applicable` consistency rule. The
aggregate summary contains no sample IDs or free-text notes. Because there is
one reviewer, no inter-reviewer agreement or adjudicated gold taxonomy is
available.

## Overall findings

| Finding | Count | Share |
|---|---:|---:|
| Clear visible failure | 39 / 64 | 60.9% |
| No clear visible failure | 25 / 64 | 39.1% |
| Reference score judged reasonable | 34 / 64 | 53.1% |
| Reference score judged uncertain | 5 / 64 | 7.8% |
| Reference score judged unreasonable | 25 / 64 | 39.1% |

Among the 39 cases with a visible failure, 22 (56.4%) were marked
catastrophic, 13 (33.3%) material, and 4 (10.3%) minor. Thirty-seven of the 39
failures (94.9%) were judged directly pixel-verifiable. The most frequent
primary categories were `global_scene` (14), `fine_grained_entity` (6),
`text_or_symbol` (5), and `action_or_interaction` (4).

## Findings by frozen stratum

| Frozen stratum | Cases | Visible failure | No clear failure | Reference unreasonable |
|---|---:|---:|---:|---:|
| Common error missed by disagreement | 20 | 12 (60.0%) | 8 (40.0%) | 11 (55.0%) |
| Disagreement true positive | 20 | 11 (55.0%) | 9 (45.0%) | 4 (20.0%) |
| Discrepancy unique true positive | 4 | 3 (75.0%) | 1 (25.0%) | 3 (75.0%) |
| Discrepancy false positive | 20 | 13 (65.0%) | 7 (35.0%) | 7 (35.0%) |

The common-error stratum contains visible failures in 12/20 cases and has the
highest reference-score concern among the two 20-case true-positive strata.
This is qualitatively consistent with the formal diagnosis that similar judge
scores can conceal obvious shared failures.

The nominal discrepancy-false-positive stratum still contains visible prompt--
image failures in 13/20 cases. This does not retroactively change the frozen
formal labels or precision metric: formal error events are defined by the
existing continuous EvalMuse human score and the preregistered absolute-error
threshold. It instead indicates that some apparent false positives may reflect
construct mismatch, aggregation noise, or reviewer disagreement about the
benchmark reference score. Seven of these 20 reference scores were marked
unreasonable and four uncertain.

## Seen and held-out pools

The visible-failure rate was nearly identical in the held-out generator pool
(11/18, 61.1%) and seen-generator pool (28/46, 60.9%). Reference-score concern
was higher descriptively in the held-out sample (9/18, 50.0%) than in the seen
sample (16/46, 34.8%). These are small, deliberately stratified samples and are
not population estimates or hypothesis tests.

## Interpretation limits

- This review is exploratory, post-reveal, and based on one reviewer.
- The 64 cases were deliberately selected from four diagnostic strata, not
  sampled to estimate dataset-wide category prevalence.
- The reviewer saw machine and reference scores only after locking the initial
  visual judgment, but reference reasonableness is necessarily post-reveal.
- `no_clear_failure` does not prove the image is correct, and “reference score
  unreasonable” does not establish a replacement gold label.
- Free-text comments support interpretation but remain private row-level data.

## Reproducible artifacts

- Private annotations: `research/artifacts/evalmuse_test_2600_failure_review_annotations_zzy.csv`
- Aggregate summary: `research/artifacts/evalmuse_test_2600_failure_review_summary.json`
- Aggregate figure: `research/figures/failure_review_by_stratum.png`
- Validator/summarizer: `scripts/summarize_failure_review.py`
- Figure generator: `scripts/plot_failure_review_summary.py`
