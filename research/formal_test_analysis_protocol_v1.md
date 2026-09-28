# Formal-test analysis protocol v1

Status: frozen before any formal-test human label is read or exported.

## Locked inputs and isolation

- Formal manifest: 2,600 prompt-image rows and 2,000 unique prompt groups.
- Seen-generator pool: 2,000 rows.
- Held-out-generator pool: 600 Dreamina v2.0 Pro rows. Each held-out prompt has one
  prompt-matched image in the seen-generator pool.
- Replacement development: 400 disjoint rows used previously for calibration,
  thresholds, missingness policy, and the combined-method weight. Those rows are
  excluded from formal testing.
- Formal selection may read only the manifest, images, automatic inference
  artifacts, calibrated automatic features, and the frozen development
  calibration receipt. Formal human labels remain sealed until the complete
  selection freeze passes exact recomputation.

## Fixed score and selection definitions

- The audited score is the mean of the independently calibrated Qwen and Gemma
  holistic scores.
- Disagreement is their absolute calibrated-score difference.
- Atomic score uses the development-fitted monotone calibration. Atomic risk is
  one minus that score; discrepancy is the absolute audited/atomic difference.
- The required deterministic selection methods are disagreement, prompt
  complexity, atomic-only, discrepancy-only, and combined.
- Combined uses average-tie percentile ranks with development-frozen
  `alpha=0.25` on disagreement and `0.75` on discrepancy.
- Atomic-unavailable rows are never imputed. Every method receives the same
  proportional atomic-failure stratum with seed 6910.
- Random uses the 100 prespecified seeds 6910 through 7009. Every actual random
  selection ID set is frozen before labels are exported.

## Pools and budgets

Selections are frozen separately for:

1. all 2,600 formal rows;
2. the 2,000 seen-generator rows;
3. the 600 held-out-generator rows.

Each pool uses 5%, 10%, and 20% budgets, rounded upward to an integer number of
rows. The overall-pool 10% result is primary. The held-out-generator results are
the prespecified generator-transfer analysis. Other pools and budgets are
supporting results and may not replace an unfavorable primary result.

## Error, agreement, and metrics

- Primary significant-error threshold: strict
  `abs(audited_score - human_score_01) > 0.25`.
- Error-threshold sensitivity values: 0.125 and 0.20.
- Primary agreement threshold: holistic disagreement at most 0.10.
- Agreement-threshold sensitivity values: 0.05 and 0.20.
- Required point estimates: Error Recall, Precision, Captured Error Mass
  fraction, mean residual error among unselected rows, common-error count, and
  common-error Recall. Error-event and pool denominators must be reported. A
  zero denominator is reported as unavailable rather than replaced by zero.
- Point estimates are produced for every prespecified error/agreement threshold
  combination. Sensitivity results remain secondary.

## Uncertainty and comparisons

- The prompt group is the resampling cluster; paired images sharing a prompt are
  never treated as independent bootstrap units.
- Use 2,000 paired percentile-bootstrap replicates with seed 6910 at the primary
  error threshold.
- Prespecified comparisons at every pool and budget are combined minus
  discrepancy, and combined minus disagreement.
- The primary inferential contrast is combined minus discrepancy for overall
  Recall@10% and Captured Error Mass@10%. Combined minus disagreement is the
  core conceptual comparison. Confidence intervals crossing zero are reported
  as inconclusive, not as proof of equality or improvement.
- Random-seed variability is summarized separately from prompt-cluster
  resampling uncertainty.

## Cost reporting

- Report the two holistic passes as the baseline signal layer.
- Report atomic image-question scoring as an incremental layer: visual calls,
  input tokens, measured inference time, model load time, and peak memory.
- Report prompt-only claim/question generation separately because it is
  amortized per unique prompt rather than per image. Failed generation records
  do not retain complete per-call timing, so artifact-derived generation time is
  explicitly a lower bound; Slurm elapsed time supplies an additional job-level
  measure.
- Do not describe combined selection as cheaper than disagreement. No claim of
  matched-cost superiority is permitted unless an independently frozen
  cost-matched baseline is actually run before labels are revealed.

## One-way label reveal and reporting discipline

Before formal labels may be exported:

1. all 2,600 images and three automatic inference routes pass their gates;
2. the raw feature table and frozen-calibration application pass validation;
3. the selection-freeze artifact contains every deterministic and random ID set
   for all pools and budgets;
4. the freeze exactly matches current label-blind inputs, protocol constants,
   and hashes of every selection, reveal, evaluation, and bootstrap
   implementation.

The selection freezer recomputes calibrated-feature schema, range, missingness,
and arithmetic checks. It also requires the frozen-calibration application
receipt to identify the exact feature-table SHA-256, row count, label-free
status, and application type. A standalone `valid` report without matching
lineage is insufficient.

After label reveal, no calibration, threshold, alpha, missingness rule, method,
budget, seed, comparison, or primary outcome may change. Any post-hoc analysis
must be labeled exploratory and cannot replace the frozen results. Formal-test
labels and row-level joined errors remain ignored by Git; only aggregate,
non-identifying results and cryptographic receipts are tracked.
