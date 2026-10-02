# Exploratory cross-split prompt-similarity sensitivity

Post-reveal analysis, 2026-10-02. Original formal results, calibration and split are unchanged.
Removing test images does not remove possible development-calibration influence or establish a repaired heldout test.
The text audit found ten candidate pairs involving nine test groups; one pair is whitespace/case equivalent.
High text similarity is not proof of semantic equivalence, and the retained pool is not certified duplicate-free.

Fixed original methods, alpha0.25, proportional failure stratum, ceil budgets and seeds are reused.
All1890 selections were independently reconstructed before this analysis read labels.
All1890 metric rows and54 observed comparisons were independently checked; all162 metric intervals were independently recomputed.

## All recall configurations

Recall and random sample-standard-deviation are percentages. Random dispersion across100seeds is not a data-sampling confidence interval.

| Exclusion | Pool | Budget % | N | Errors | Disagreement | Complexity | Atomic-only | Discrepancy | Combined | Random mean ± SD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| equivalent_only | all | 5 | 2599 | 803 | 6.23 | 3.86 | 5.23 | 7.97 | 6.60 | 5.16 ± 0.58 |
| equivalent_only | all | 10 | 2599 | 803 | 10.96 | 8.97 | 8.59 | 15.44 | 13.20 | 10.17 ± 0.82 |
| equivalent_only | all | 20 | 2599 | 803 | 19.55 | 18.80 | 16.69 | 27.52 | 26.03 | 20.02 ± 1.17 |
| equivalent_only | test_seen_generators | 5 | 1999 | 566 | 6.01 | 2.83 | 5.83 | 6.89 | 6.18 | 4.69 ± 0.80 |
| equivalent_only | test_seen_generators | 10 | 1999 | 566 | 10.95 | 8.30 | 9.72 | 14.13 | 12.72 | 9.58 ± 1.07 |
| equivalent_only | test_seen_generators | 20 | 1999 | 566 | 21.20 | 18.55 | 18.55 | 26.15 | 25.80 | 19.77 ± 1.58 |
| equivalent_only | test_heldout_generator | 5 | 600 | 237 | 5.91 | 5.49 | 3.38 | 8.44 | 6.75 | 4.94 ± 1.04 |
| equivalent_only | test_heldout_generator | 10 | 600 | 237 | 8.86 | 10.97 | 6.75 | 16.03 | 13.50 | 9.46 ± 1.46 |
| equivalent_only | test_heldout_generator | 20 | 600 | 237 | 14.77 | 19.83 | 11.39 | 28.69 | 27.43 | 19.68 ± 2.00 |
| all_similarity_candidates | all | 5 | 2590 | 799 | 6.13 | 3.75 | 5.13 | 7.88 | 6.26 | 5.17 ± 0.66 |
| all_similarity_candidates | all | 10 | 2590 | 799 | 11.26 | 9.26 | 8.89 | 15.52 | 13.39 | 10.52 ± 0.87 |
| all_similarity_candidates | all | 20 | 2590 | 799 | 19.65 | 19.02 | 16.77 | 27.53 | 26.03 | 20.23 ± 1.12 |
| all_similarity_candidates | test_seen_generators | 5 | 1991 | 562 | 6.58 | 3.38 | 6.41 | 7.47 | 6.41 | 5.31 ± 0.82 |
| all_similarity_candidates | test_seen_generators | 10 | 1991 | 562 | 11.57 | 8.90 | 10.32 | 14.59 | 13.17 | 10.26 ± 1.12 |
| all_similarity_candidates | test_seen_generators | 20 | 1991 | 562 | 21.71 | 19.04 | 19.04 | 26.33 | 26.16 | 20.48 ± 1.32 |
| all_similarity_candidates | test_heldout_generator | 5 | 599 | 237 | 5.91 | 5.49 | 3.38 | 8.44 | 6.75 | 4.69 ± 1.19 |
| all_similarity_candidates | test_heldout_generator | 10 | 599 | 237 | 8.86 | 10.97 | 6.75 | 16.03 | 13.50 | 9.23 ± 1.74 |
| all_similarity_candidates | test_heldout_generator | 20 | 599 | 237 | 14.77 | 19.83 | 11.39 | 28.69 | 27.43 | 19.48 ± 2.23 |

## All paired recall intervals

Differences and95% intervals are percentage points:2000 paired prompt-group bootstrap replicates, seed6910.
Intervals are exploratory and unadjusted; crossing zero is inconclusive, not evidence of equivalence.

| Exclusion | Pool | Budget % | A − B | Difference | CI low | CI high |
|---|---|---:|---|---:|---:|---:|
| equivalent_only | all | 5 | combined − discrepancy | -1.37 | -3.57 | 0.63 |
| equivalent_only | all | 5 | discrepancy − disagreement | 1.74 | -0.71 | 4.31 |
| equivalent_only | all | 5 | discrepancy − atomic_only | 2.74 | 0.65 | 4.76 |
| equivalent_only | all | 10 | combined − discrepancy | -2.24 | -4.74 | 0.00 |
| equivalent_only | all | 10 | discrepancy − disagreement | 4.48 | 1.20 | 7.67 |
| equivalent_only | all | 10 | discrepancy − atomic_only | 6.85 | 4.01 | 9.69 |
| equivalent_only | all | 20 | combined − discrepancy | -1.49 | -3.50 | 0.49 |
| equivalent_only | all | 20 | discrepancy − disagreement | 7.97 | 3.52 | 12.35 |
| equivalent_only | all | 20 | discrepancy − atomic_only | 10.83 | 6.88 | 14.65 |
| equivalent_only | test_seen_generators | 5 | combined − discrepancy | -0.71 | -2.89 | 1.53 |
| equivalent_only | test_seen_generators | 5 | discrepancy − disagreement | 0.88 | -1.99 | 3.70 |
| equivalent_only | test_seen_generators | 5 | discrepancy − atomic_only | 1.06 | -1.12 | 3.30 |
| equivalent_only | test_seen_generators | 10 | combined − discrepancy | -1.41 | -3.99 | 1.04 |
| equivalent_only | test_seen_generators | 10 | discrepancy − disagreement | 3.18 | -0.71 | 6.86 |
| equivalent_only | test_seen_generators | 10 | discrepancy − atomic_only | 4.42 | 1.15 | 7.64 |
| equivalent_only | test_seen_generators | 20 | combined − discrepancy | -0.35 | -2.65 | 1.86 |
| equivalent_only | test_seen_generators | 20 | discrepancy − disagreement | 4.95 | 0.00 | 9.74 |
| equivalent_only | test_seen_generators | 20 | discrepancy − atomic_only | 7.60 | 3.35 | 11.86 |
| equivalent_only | test_heldout_generator | 5 | combined − discrepancy | -1.69 | -5.93 | 2.36 |
| equivalent_only | test_heldout_generator | 5 | discrepancy − disagreement | 2.53 | -2.16 | 7.11 |
| equivalent_only | test_heldout_generator | 5 | discrepancy − atomic_only | 5.06 | 1.56 | 8.79 |
| equivalent_only | test_heldout_generator | 10 | combined − discrepancy | -2.53 | -6.72 | 1.39 |
| equivalent_only | test_heldout_generator | 10 | discrepancy − disagreement | 7.17 | 1.26 | 13.04 |
| equivalent_only | test_heldout_generator | 10 | discrepancy − atomic_only | 9.28 | 4.17 | 14.85 |
| equivalent_only | test_heldout_generator | 20 | combined − discrepancy | -1.27 | -5.15 | 2.55 |
| equivalent_only | test_heldout_generator | 20 | discrepancy − disagreement | 13.92 | 6.81 | 21.23 |
| equivalent_only | test_heldout_generator | 20 | discrepancy − atomic_only | 17.30 | 10.29 | 23.91 |
| all_similarity_candidates | all | 5 | combined − discrepancy | -1.63 | -3.87 | 0.38 |
| all_similarity_candidates | all | 5 | discrepancy − disagreement | 1.75 | -0.65 | 4.15 |
| all_similarity_candidates | all | 5 | discrepancy − atomic_only | 2.75 | 0.74 | 4.88 |
| all_similarity_candidates | all | 10 | combined − discrepancy | -2.13 | -4.57 | 0.37 |
| all_similarity_candidates | all | 10 | discrepancy − disagreement | 4.26 | 0.89 | 7.42 |
| all_similarity_candidates | all | 10 | discrepancy − atomic_only | 6.63 | 3.87 | 9.34 |
| all_similarity_candidates | all | 20 | combined − discrepancy | -1.50 | -3.46 | 0.49 |
| all_similarity_candidates | all | 20 | discrepancy − disagreement | 7.88 | 3.82 | 11.99 |
| all_similarity_candidates | all | 20 | discrepancy − atomic_only | 10.76 | 6.84 | 14.62 |
| all_similarity_candidates | test_seen_generators | 5 | combined − discrepancy | -1.07 | -3.28 | 1.21 |
| all_similarity_candidates | test_seen_generators | 5 | discrepancy − disagreement | 0.89 | -1.95 | 3.70 |
| all_similarity_candidates | test_seen_generators | 5 | discrepancy − atomic_only | 1.07 | -1.26 | 3.29 |
| all_similarity_candidates | test_seen_generators | 10 | combined − discrepancy | -1.42 | -4.04 | 1.16 |
| all_similarity_candidates | test_seen_generators | 10 | discrepancy − disagreement | 3.02 | -0.72 | 6.67 |
| all_similarity_candidates | test_seen_generators | 10 | discrepancy − atomic_only | 4.27 | 1.05 | 7.58 |
| all_similarity_candidates | test_seen_generators | 20 | combined − discrepancy | -0.18 | -2.41 | 2.05 |
| all_similarity_candidates | test_seen_generators | 20 | discrepancy − disagreement | 4.63 | -0.18 | 9.56 |
| all_similarity_candidates | test_seen_generators | 20 | discrepancy − atomic_only | 7.30 | 3.02 | 11.68 |
| all_similarity_candidates | test_heldout_generator | 5 | combined − discrepancy | -1.69 | -5.74 | 2.61 |
| all_similarity_candidates | test_heldout_generator | 5 | discrepancy − disagreement | 2.53 | -2.27 | 7.18 |
| all_similarity_candidates | test_heldout_generator | 5 | discrepancy − atomic_only | 5.06 | 1.66 | 8.68 |
| all_similarity_candidates | test_heldout_generator | 10 | combined − discrepancy | -2.53 | -6.67 | 1.65 |
| all_similarity_candidates | test_heldout_generator | 10 | discrepancy − disagreement | 7.17 | 1.29 | 12.81 |
| all_similarity_candidates | test_heldout_generator | 10 | discrepancy − atomic_only | 9.28 | 3.98 | 14.56 |
| all_similarity_candidates | test_heldout_generator | 20 | combined − discrepancy | -1.27 | -4.92 | 2.59 |
| all_similarity_candidates | test_heldout_generator | 20 | discrepancy − disagreement | 13.92 | 6.48 | 21.13 |
| all_similarity_candidates | test_heldout_generator | 20 | discrepancy − atomic_only | 17.30 | 10.48 | 24.03 |

Full precision, captured error mass, common-error recall and remaining mean error are in
`artifacts/exploratory_prompt_similarity_metrics.csv`; all three bootstrap metrics are in
`artifacts/exploratory_prompt_similarity_bootstrap.json`. No configuration was chosen using these effects.
