# Exploratory compute and backend supplement — first analysis

Status: post-reveal exploratory, not a new blinded confirmatory experiment. Original formal results and audited target are unchanged. Calibration/common-available sensitivities, their pointwise bootstrap intervals, independent freeze verification, and identical-image cost accounting are complete. Closer-resource controls, cost–effect curves, atomic-template robustness and manuscript integration remain open.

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

## Identical-image incremental cost accounting

The call-control eligibility stratum contains 2344 images. On precisely those images, the extra holistic pair uses 4688 visual calls, 456.97 measured inference seconds, and 3,125,010 input tokens. Qwen atomic uses 10415 calls, 874.11 seconds, and 9,612,263 tokens: approximately 1.91 times the measured inference time. This is a fewer-calls holistic control, not equal calls and not matched GPU time. Both signals fall back outside this stratum; the actual production run nevertheless scored the entire pool, whose full costs must also be disclosed.

On 2222 images available to both backends, Qwen/Gemma atomic each uses 9466 calls, taking 799.99/1524.45 seconds respectively. The Gemma replacement is therefore approximately 1.91 times slower on this exact common image/question set. Token totals are processor/model specific and not interchangeable compute units. These costs exclude shared original holistic scoring, model loading, failed generation attempts not logged as visual results, and question-generation preprocessing; they are incremental measured inference sums, not end-to-end GPU billing or matched-resource causal comparisons.

The 27-row aggregate cost table is `exploratory_measured_compute_cost.csv`. This accounting is not a cost-budget selection experiment and does not establish a matched-time advantage.

## Calibration and common-available sensitivity results

Supplemental sensitivity selections are independently persisted before this script reads test labels, retaining the post-reveal designation. We reuse the primary development-only isotonic maps without refitting at alternative availability thresholds. The identity comparison applies no mapping; neither variant is selected as a new winner after inspecting labels. All cases retain the original formal audited target.

At threshold 0.5, full-pool 10% review recall is 13.95% for raw Qwen versus 14.07% for raw Gemma; after isotonic calibration the corresponding values are 15.69% versus 13.20%. On the 2222 common-available images, with review budgets recomputed as 10% of that subset, raw Qwen/Gemma recall is 13.75%/14.04%; calibrated Qwen/Gemma recall is 14.90%/13.32%. These subset rates have different denominators from full-pool rates and are not direct cross-population performance improvements.

Common-available pool sizes at mass thresholds 0.1/0.5/0.9 are 2230/2222/2129. At full-pool 10% review, calibrated Qwen/Gemma recall is 15.69%/13.20%, 15.69%/13.20%, and 16.06%/13.57%, respectively. The modest threshold change does not remove the calibrated ranking difference; switching to identity calibration does. This implicates the score calibration/scale interaction as a material sensitivity, not proof that the underlying Gemma visual backend is intrinsically worse. Raw probabilities also do not share a calibrated scale with the audited target, so identity results are diagnostic rather than a preferred analysis. These sensitivities currently have point estimates, not new uncertainty intervals.

The complete 216 aggregate rows cover all/seen/heldout pools, three budgets, three thresholds, two calibration rules, two eligibility scopes, and two backends in `exploratory_backend_sensitivity_metrics.csv`.

## Reproduction and outstanding work

### Sensitivity uncertainty supplement

All 108 frozen sensitivity pairs now have 2000 paired prompt-cluster bootstrap replicates, seed 6910, in `exploratory_backend_sensitivity_bootstrap.json`. This supersedes the earlier point-estimate-only status. Intervals remain exploratory and unadjusted for multiple comparisons. A sufficient-statistic implementation reuses exactly the same Python random cluster draws as the original implementation; a reference-equivalence test verifies its metrics and intervals to 12 decimal places on a multi-image-per-prompt fixture.

At mass threshold 0.5 and full-pool 10% review, Gemma-minus-Qwen recall under identity calibration is +0.12 percentage points, 95% CI [−2.34, 2.67]. On the common-available subset it is +0.29 [−2.31, 2.91]. Both are inconclusive. Under isotonic calibration the full-pool difference is −2.49 [−4.62, −0.38], reproducing the original supplemental interval; the common-available-subset difference is −1.58 [−3.75, 0.57], again inconclusive. Thus the apparent full-pool calibrated disadvantage does not establish an intrinsic backend ranking and does not persist as clear evidence when fallback images are removed. Different subset denominators and budgets still prohibit direct cross-population improvement claims.

Build: `python scripts/build_exploratory_selection_freeze.py`; evaluate: `python scripts/evaluate_exploratory_freeze.py`. Both create outputs exclusively to avoid overwriting a freeze. Private full outputs and calibration receipts reside under `Temp/exploratory-production-627809`; public aggregate metrics and bootstrap results reside under `research/artifacts/exploratory_compute_robustness_*`.

The independent verifier checks hashes of all six frozen source CSVs, all 10400 calibrated channel rows against raw test outputs and development-map provenance/model identity, independently reconstructs all 2600 derived feature rows, and checks exact rankings of 72 selection groups without reading labels. It passed. A separate sensitivity verifier independently rebuilds common-available memberships, missingness counts, scores and selected IDs for all 108 sensitivity pairs, including source hashes; it also passed without reading labels.

Outstanding: closer-resource extra-holistic control and cost–effect curves required by original plan §5.3; atomic question-template robustness required by E3; manuscript integration. Existing fewer-call control and alternative holistic wording do not substitute for those missing experiments. No claim of project completion.
