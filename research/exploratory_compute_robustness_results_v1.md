# Exploratory compute and backend supplement — first analysis

Status: post-reveal exploratory, not a new blinded confirmatory experiment. Original formal results and audited target are unchanged. This report is preliminary until calibration, common-available-subset, and per-image cost sensitivities are complete.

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

## Reproduction and outstanding work

Build: `python scripts/build_exploratory_selection_freeze.py`; evaluate: `python scripts/evaluate_exploratory_freeze.py`. Both create outputs exclusively to avoid overwriting a freeze. Private full outputs and calibration receipts reside under `Temp/exploratory-production-627809`; public aggregate metrics and bootstrap results reside under `research/artifacts/exploratory_compute_robustness_*`.

Outstanding: independently validate supplemental selection IDs and calibration/channel provenance; identity-vs-isotonic sensitivity; availability thresholds and common-available subset; eligible-image and cumulative GPU/token cost accounting; targeted new tests; manuscript integration. Existing regression suite: 123 tests passed. No claim of project completion.
