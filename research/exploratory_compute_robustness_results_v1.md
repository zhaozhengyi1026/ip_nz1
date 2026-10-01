# Exploratory compute and backend supplement — first analysis

Status: post-reveal exploratory, not a new blinded confirmatory experiment. Original formal results and audited target are unchanged. Calibration and common-available-subset point sensitivities are complete; independent freeze verification, sensitivity uncertainty, and per-image costs remain open.

## Design and integrity

Job 627809 completed all six development/test inference routes. All 2600 test images have validated outputs and no runtime failures. New holistic maps and two backend atomic maps use development labels only. Selection builder reads no test labels and freezes 72 selection groups before this supplemental evaluation. That chronology does not undo the earlier formal label reveal.

The audited score is the original calibrated Qwen/Gemma mean. Compute control compares a four-holistic-score range with original calibrated Qwen atomic discrepancy; both fall back to original disagreement when fewer than two questions or Qwen atomic is unavailable. Backend comparison uses separately development-calibrated Qwen/Gemma atomics, with common union-unavailable fallback on 378/2600 images. The unchanged formal discrepancy comparator retains its original failure-stratum selector.

## Full-pool large-error recall

Large error means absolute target–reference difference >0.25. There are 803 such images. Intervals are paired prompt-cluster percentile bootstrap, 2000 replicates, seed 6910; they are unadjusted for multiple comparisons.

| Review budget | Atomic call-control | Extra holistic call-control | Difference, percentage points (95% CI) |
|---|---:|---:|---:|
| 5% | 8.59% | 6.10% | +2.49 [0.00, 5.07] |
| 10% | 15.57% | 11.21% | +4.36 [1.04, 7.93] |
| 20% | 27.15% | 21.67% | +5.48 [1.23, 9.95] |

These are encouraging exploratory full-pool differences, not evidence of matched GPU-time superiority. Seen-generator intervals cross zero at every budget. Heldout-generator difference is positive with an interval excluding zero only at 20% (+10.13 points [1.93, 18.07]). Do not generalize the pooled result to every subgroup or budget.

## Backend replacement

Gemma minus Qwen backend recall differences in the full pool are −1.12 [−2.87, 0.50], −2.49 [−4.62, −0.38], and −4.23 [−7.30, −1.42] percentage points at 5/10/20%. The replacement backend therefore does not demonstrate interchangeable acquisition quality. Heldout-generator backend intervals all cross zero. Identity calibration and common-available-subset analyses remain necessary to interpret the difference.

## Measured cost, not matched GPU time

Test extra holistic passes: Qwen 233.10 seconds and Gemma 273.68 seconds, totaling 506.78 inference seconds and 5200 visual calls. Original Qwen atomic: 877.85 seconds and 10462 visual calls. Gemma atomic: 1687.32 seconds and 10462 visual calls. These whole-pass totals include images outside the paired call-control eligibility stratum, exclude loading and atomic question generation, and come from separate executions; they do not establish end-to-end matched-cost efficiency. Additional per-image accounting remains open.

## Calibration and common-available sensitivity

Supplemental sensitivity selections are independently persisted before this script reads test labels, retaining the post-reveal designation. We reuse the primary development-only isotonic maps without refitting at alternative availability thresholds. The identity comparison applies no mapping; neither variant is selected as a new winner after inspecting labels. All cases retain the original formal audited target.

At threshold 0.5, full-pool 10% review recall is 13.95% for raw Qwen versus 14.07% for raw Gemma; after isotonic calibration the corresponding values are 15.69% versus 13.20%. On the 2222 common-available images, with review budgets recomputed as 10% of that subset, raw Qwen/Gemma recall is 13.75%/14.04%; calibrated Qwen/Gemma recall is 14.90%/13.32%. These subset rates have different denominators from full-pool rates and are not direct cross-population performance improvements.

Common-available pool sizes at mass thresholds 0.1/0.5/0.9 are 2230/2222/2129. At full-pool 10% review, calibrated Qwen/Gemma recall is 15.69%/13.20%, 15.69%/13.20%, and 16.06%/13.57%, respectively. The modest threshold change does not remove the calibrated ranking difference; switching to identity calibration does. This implicates the score calibration/scale interaction as a material sensitivity, not proof that the underlying Gemma visual backend is intrinsically worse. Raw probabilities also do not share a calibrated scale with the audited target, so identity results are diagnostic rather than a preferred analysis. These sensitivities currently have point estimates, not new uncertainty intervals.

The complete 216 aggregate rows cover all/seen/heldout pools, three budgets, three thresholds, two calibration rules, two eligibility scopes, and two backends in `exploratory_backend_sensitivity_metrics.csv`.

## Reproduction and outstanding work

Build: `python scripts/build_exploratory_selection_freeze.py`; evaluate: `python scripts/evaluate_exploratory_freeze.py`. Both create outputs exclusively to avoid overwriting a freeze. Private full outputs and calibration receipts reside under `Temp/exploratory-production-627809`; public aggregate metrics and bootstrap results reside under `research/artifacts/exploratory_compute_robustness_*`.

Outstanding: independently validate supplemental selection IDs and calibration/channel provenance; sensitivity uncertainty; eligible-image and cumulative GPU/token cost accounting; manuscript integration. Five targeted sensitivity tests passed in addition to the earlier 123-test regression run. No claim of project completion.
