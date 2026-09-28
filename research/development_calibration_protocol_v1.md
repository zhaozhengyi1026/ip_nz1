# Replacement-development calibration protocol v1

Status: frozen before opening replacement-development labels. Test labels remain sealed.

## Inputs and isolation

- Input automatic table: `evalmuse_replacement_400_raw_automatic_features.csv`,
  SHA-256 `0c12a1721c338e42c4f7fcba30669c7c6366a56dfc44acd7cada97a34d55eff1`.
- The table has 400 rows. Thirty-seven rows have no available atomic score: 35
  persistent claim/question-generation failures and two records with no
  pixel-verifiable frozen questions.
- Development labels may be joined only by `sample_id`. They may be used for
  calibration, primary-threshold confirmation, and development-only method
  choices. They must never be copied into the selector-visible feature table.
- Test labels remain inaccessible until all calibrated mappings, selection
  methods, budgets, thresholds, tie rules, and analysis commands are frozen.

## Calibration

Calibrate the two holistic scores independently and calibrate the atomic mean on
the 363 atomic-available rows. For each channel:

1. Assign deterministic five-fold splits with
   `SHA256("6910:" + sample_id) mod 5`.
2. Compare two monotone mappings: isotonic regression and non-decreasing
   logistic calibration.
3. Select the mapping with lower out-of-fold RMSE against `human_score_01`;
   break an exact RMSE tie by MAE and then method name.
4. Refit the selected mapping on all eligible replacement-development rows.

The audited score is the mean of the two calibrated holistic scores.
Disagreement is their absolute difference. Atomic risk is `1 - atomic_score`;
discrepancy is the absolute audited/atomic difference. Atomic-unavailable rows
retain empty atomic-derived fields and participate through the frozen common
failure stratum only.

## Error and agreement definitions

- Primary significant-error threshold: `tau = 0.25` on `[0,1]`, corresponding
  to one full point on the source 1--5 human scale.
- Threshold sensitivity analyses: `tau = 0.125` and `tau = 0.20`. They are not
  substitutes for the primary result.
- Primary agreement-region threshold: calibrated holistic disagreement
  `d <= 0.10`; sensitivity values are `0.05` and `0.20`.
- The strict error event remains `abs(audited_score - human_score_01) > tau`.

## Selection methods and budgets

- Required methods: random, disagreement, complexity, atomic-only,
  discrepancy-only, and disagreement+discrepancy.
- Primary budget is 10% of each test pool; 5% and 20% are secondary budgets.
- Random uses 100 prespecified seeds derived from base seed 6910.
- Combined scores use average-tie percentile ranks. Choose `alpha` from
  `{0.25, 0.50, 0.75}` on replacement development by maximizing primary
  Error Recall@10%, then Captured Error Mass@10%, then Precision@10%; exact
  ties choose the value closest to 0.50 and then the smaller value.
- Every method uses the same proportional atomic-unavailable stratum and seed
  6910, as defined in `atomic_failure_policy_v1.md`.

No candidate, threshold, or tie rule may be changed after test-label access.
