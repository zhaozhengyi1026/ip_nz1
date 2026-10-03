# Fixed-pipeline follow-up: verified results

Status: primary numerical results, production cost totals and missingness slices verified 2026-10-03; integrated into manuscript§5.13. Final consistency and reproducibility audit remain pending. This is a post-original-reveal, metadata-unused follow-up, not a new never-seen-label test and not a repair or replacement of the original split.

## Lineage and execution

The frozen lexical-component protocol sampled 2600 images (2500 seen-generator images plus 100 Dreamina images), spanning 363 prompt groups and 362 lexical components. Local and remote complete image/report size, CRC32, SHA256, structure and pixel-decode checks passed.

Job637651 generated all three complete score artifacts (2600 results each, no visual runtime failures) but terminated at the bundle gate because the frozen holistic commands did not enable repeat/batch checks. Job637713 completed measured first-sample repeat and first-two-sample batch checks using the original frozen functions/models/templates. Derived holistic artifacts preserve every original result and failure field. Both repeats differed by0; maximum batch differences were Qwen1.9386448002478573e-08 and Gemma0. These are small runtime checks, not full-dataset repeatability evidence. Original failed-job evidence is retained; no whole-dataset scoring rerun occurred.

The unchanged bundle validator subsequently passed with zero errors. Original development calibration was applied without refitting. The945 selection groups were frozen and independently reconstructed before follow-up label export; Git commit e1cdf40 precedes that export. Raw labels remain in ignored Temp files.

Atomic unavailability affects258 images:230 from32 question-generation failure groups, plus28 from four successful claim records with no valid frozen questions (01711,01852,01613,00973; seven images each). All remain in the fixed missingness policy; no selective deletion, extra question retry, or fabricated atomic score was used.

## Overall 10% budget

At the fixed error threshold >0.25, the pool contains765 error events. The audit budget is260 images. Common-error analysis uses the original agreement threshold ≤0.10 and contains511 same-direction common-error events.

| Method | Captured errors | Error recall | Precision | Captured error mass fraction | Common-error recall |
|---|---:|---:|---:|---:|---:|
| Disagreement |80|10.4575%|30.7692%|10.2651%|1.7613%|
| Complexity |56|7.3203%|21.5385%|8.4827%|6.4579%|
| Atomic only |101|13.2026%|38.8462%|11.0031%|13.8943%|
| Discrepancy |103|13.4641%|39.6154%|11.5482%|15.8513%|
| Combined (original alpha0.25) |102|13.3333%|39.2308%|11.6661%|12.3288%|

Random selection's mean recall across the100 frozen seeds is10.1190%; between-seed variability is not a bootstrap confidence interval. Randomness varies the atomic-available stratum only; failure-stratum allocation and selected IDs are fixed and shared with every method. Thus this mean/variation is conditional on those missingness selections, not unrestricted whole-pool uniform sampling.

Predeclared paired lexical-component bootstrap,2000 replicates, seed6910; differences below are percentage points, not relative percent:

| Contrast | Recall difference (95% interval) | Captured mass fraction difference (95% interval) |
|---|---:|---:|
| Combined − discrepancy |−0.1307 [−2.5886,2.1714]|+0.1179 [−1.7997,2.0740]|
| Discrepancy − disagreement |+3.0065 [−1.0601,7.4228]|+1.2831 [−1.8247,4.5270]|

The primary comparison does not establish combined superiority. Intervals crossing zero do not establish equivalence or absence of any effect. The secondary recall/mass differences also cross zero. Secondary precision for discrepancy−disagreement is+8.8462pp [0.8568,17.5892], but this is not the predeclared primary endpoint and does not override the recall/mass uncertainty. Pointwise intervals have no multiplicity correction.

## Generator-pool boundary

The primary all-pool10% budget leaves mean absolute error among unselected
images of0.1841 (disagreement),0.1814 (discrepancy),0.1812 (combined), directly
from the committed `unselected_mean_error` values. This continuous descriptive
endpoint depends on error mass and can rank methods differently from thresholded
event recall. It is not whole-pool error after replacing reviewed scores or a
new significance/superiority claim; primary paired contrasts above remain unchanged.

The seen pool has728 errors among2500 images. At10% budget, discrepancy captures98 errors (13.4615% recall), combined93 (12.7747%), and disagreement71 (9.7527%).

The Dreamina pool has37 errors among100 images; its10-image audit captures3/5/5 errors for discrepancy/combined/disagreement, respectively. These small counts are descriptive, not evidence of cross-generator superiority or equivalence.

## Verification scope

Production cost totals were independently recomputed from original result records: two holistic judges require5200 calls/904.1498518676963 measured inference seconds; atomic scoring adds10296 calls/814.6590505996719 seconds. Successful prompt generation comprises1324 measured calls/4109.933037708746 seconds, a lower bound because failed-group timing is absent. These are not total job walltime, billing, or exact matched compute; loading, preprocessing, checks and scheduling are additional. Check-completion receipts retain separate model loading and measured repeat/batch costs; original production timings were not replaced.

Descriptive missingness slices:2342 available atomic rows contain660 errors (mean absolute error0.1817433472);258 unavailable rows contain105 errors (mean0.2107159429). Seen available/missing rows are2254/246 with627/101 errors; held-out available/missing are88/12 with33/4 errors. These post-reveal slices do not change acquisition or establish a causal missingness effect.

Independent arithmetic verification checked8505 metric rows (127575 values) and18 paired bootstrap comparisons (378 values), including same-seed component draws, intervals, pool membership and frozen selection IDs. It does not reproduce model inference or certify semantic isolation. Original near-prompt isolation limitations remain disclosed.

Implementation: `scripts/verify_followup_analysis.py`. Local analysis: `Temp/followup-analysis-20261003/`; label-free features/check receipts: `Temp/followup-holistic-checks-637713/`; original inference: `Temp/followup-visual-pipeline-637651/`. Durable aggregate artifacts use the `fixed_pipeline_followup_` prefix under `research/artifacts`.
