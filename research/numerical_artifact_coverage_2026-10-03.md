# Numerical and artifact coverage inventory — 2026-10-03

This is a coverage inventory, not certification that every manuscript number has been independently recalculated. Existing verification is retained at its actual scope. Paths below are relative to `research/artifacts/`, unless noted otherwise. The local presence of an artifact does not prove its arithmetic or public redistribution eligibility.

| Manuscript section | Evidence files | Current verification boundary |
|---|---|---|
| 4.1–4.4 original design | original manifests/calibration/selection receipts; `../plan_delivery_matrix_2026-10-02.md` | Historical input/freeze gates and split audits; no complete sentence-by-sentence numerical checker. Original near-prompt isolation is contradicted. |
| 4.5 follow-up design | `fixed_pipeline_followup_manifest.csv`, `fixed_pipeline_followup_sample_freeze.json`, `fixed_pipeline_followup_selection_freeze.json`, `fixed_pipeline_followup_calibration_application.json` | Input hashes and all945 selection IDs independently verified. Not every descriptive method number is covered by the manuscript snippet checker. |
| 5.1 agreement/error structure | `evalmuse_test_2600_error_structure.json`, `evalmuse_test_2600_generator_error_structure.csv`, `evalmuse_test_2600_threshold_sensitivity.csv` | Selected event/mass/correlation/agreement/common-error/generator-range/threshold prose checked by `scripts/check_manuscript_structure_numbers.py`; saved-aggregate consistency, not raw-data recomputation. Threshold literals are not independently inferred from prose. |
| 5.2–5.4 primary results/holdout/cost | `evalmuse_test_2600_threshold_sensitivity.csv`, `evalmuse_test_2600_inference_costs.json`; original formal metrics/bootstrap outputs | `scripts/check_manuscript_primary_numbers.py`:58 values, scoped primary contrasts/holdout/cost. Additional threshold prose is not automatically certified by that count. |
| 5.5 oracle ceiling | `evalmuse_test_2600_exploratory_oracle_ceiling.json` | Oracle recall/mass and discrepancy-to-oracle ratios now checked from aggregates by the structure checker; exploratory and non-deployable. |
| 5.6 case review | `evalmuse_test_2600_failure_review_summary.json` | Selected reviewer/count/severity/category/stratum/reference-judgment prose now checked by `scripts/check_manuscript_review_entropy_numbers.py`; saved aggregate consistency, not independent reannotation or prevalence. |
| 5.7 compute/backend | `exploratory_compute_robustness_metrics.csv`, `exploratory_backend_sensitivity_metrics.csv`, `exploratory_backend_sensitivity_bootstrap.json`, `exploratory_measured_compute_cost.csv` | Previously independently verified supplemental calculations; no current exhaustive manuscript-snippet checker. Obsolete pending-work sentence corrected on this date. |
| 5.8 resource/wrapper | `exploratory_resource_template_metrics.csv`, `exploratory_resource_template_bootstrap.json`, `exploratory_resource_template_cost.csv`, `exploratory_resource_template_cost_effect.csv`, `exploratory_wrapper_sensitivity_metrics.csv`, `exploratory_wrapper_sensitivity_bootstrap.json` | Previously verified controls and byte-identical cost-effect PNG rebuild; approximate/post-reveal resource matching only. |
| 5.9 descriptive slices | `exploratory_error_slices.csv`, `exploratory_error_slices_provenance.json` |93 slices previously checked; image/slice counts, both four-bin counts/rates and zero-spread event count now checked against prose. Descriptive stratification, no causal inference. |
| 5.10 entropy gate | `exploratory_response_entropy_development_gate.json` | Primary recall/random expectation/interval checked by the review/entropy checker; decision and no-test-label flags enforced. Bootstrap2000 iteration prose not certified from this receipt; no inference that all uncertainty methods fail. |
| 5.11 wording | `exploratory_reworded_metrics.csv`, `exploratory_reworded_bootstrap.json`, `exploratory_reworded_test_cost.json`, `exploratory_reworded_development_cost.json` | Previously verified frozen wording comparison; not extraction robustness. Dedicated prose checker not yet implemented. |
| 5.12 retrospective exclusions | `cross_split_prompt_similarity_audit.json`, `exploratory_prompt_similarity_metrics.csv`, `exploratory_prompt_similarity_bootstrap.json` |1890 metrics,54 comparisons and162 intervals previously verified; does not repair original exposure. |
| 5.13 follow-up outcomes | `fixed_pipeline_followup_metrics.csv`, `fixed_pipeline_followup_bootstrap.json`, `fixed_pipeline_followup_independent_verification.json`, `fixed_pipeline_followup_production_costs.json`, `fixed_pipeline_followup_check_completion_receipt.json` |8505 rows/127575 values and18 comparisons/378 bootstrap values independently reproduced with private labels. Manuscript checker covers23 result/cost snippets, not every missingness/pool/method number. |
| Abstract/discussion/limitations | manuscript and underlying section evidence | Qualitative boundaries reviewed; no independent exhaustive numerical checker for repeated claims. |

## Rendering and execution boundary

Four published PNGs were freshly rebuilt byte-identically. This verifies deterministic artifact reconstruction, not every figure's visual meaning. Local224 tests pass; clean public checkout221 pass/3 private-data skips. A clean-source private-label verification was separately declared. None of these is independent GPU replay. Raw images/labels and some inference evidence remain private prerequisites; the public repository is not a self-contained redistributable dataset.

## Artifact availability check

At18:33 local time, a PowerShell literal-path check of all35 distinct CSV/JSON filenames explicitly listed above found zero missing local artifacts. This checks existence only, not file content or complete coverage of unnamed historical receipts.

## Remaining work

Extend numerical checking where actual saved evidence allows it, without rerunning models or changing frozen selections. Synchronize final public documentation/artifacts to SuperPOD without resetting its dirty Git worktree. Historical missing timing/token measurements, semantic isolation and exact matched-compute superiority cannot be recovered by a documentation pass.
