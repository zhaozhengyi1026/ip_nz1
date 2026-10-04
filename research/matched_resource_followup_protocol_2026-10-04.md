# Matched-resource error-triage follow-up: frozen design

Status: planned post-reveal exploratory follow-up, not completed, not an independent confirmation. Development64 has timing evidence only. The scientific question remains whether atomic acquisition discovers more **original evaluator errors** than an extra holistic judge at the same human-review and accounted compute budget. More compatible models do not answer it.

## Inputs and target

Use all2600 original evaluation images and frozen historical questions, including209 atomic-unavailable images and149 failed prompt groups. Do not substitute semantic_policy_v1, which failed review. Use the original400-development calibrators and original base Qwen3-VL/Gemma3 scores. The additional Qwen3.8 calibrator is already frozen in expanded_vlm_stage_freeze; do not refit after cost/performance inspection. All membership/source/image/model/template hashes must be validated before inference. Acquisition and selection read no human labels. Later evaluation uses the unchanged original target, delta.25 and the original fixed endpoints.

The fresh48 labels, when supplied, answer a different exploratory question; they are not interchangeable with these2600 benchmark labels. Neither can repair the original data-isolation limitations retroactively.

## Acquisition experiment still to implement

Rerun historical atomic and additional Qwen3.8 holistic acquisition on the same2600-image pool, one H800, fixed native processing and the established templates/token caps. Use one deterministic image order: sort SHA256 of `6910|sample_id`, ties by sample ID, frozen before inference. Record loading, complete image-block attempt time (all atomic questions together), preprocessing, generation/decoding, tokens, failed attempts and unavailable records. Full per-image acquisition time must be observed on the evaluation pool;64-image extrapolation is not a substitute. Retain raw score trace and probabilities for independent recomputation.

Report native-resolution differences and the distinct probability token sets. Fixed historical/template scores must remain historical artifacts: new reruns are separate outputs, even if numerical values differ because of library/backend/runtime nondeterminism. Verify rerun drift before using them, and report it rather than silently replacing old primary inputs.

## Symmetric resource accounting

Two explicit **cached-question** boundaries: hot image-block acquisition, and cold load plus image-block acquisition. For each boundary, after timing but before label-based evaluation, choose common cap C=min(full atomic cost, full extra-judge cost), with .25C/.50C/1.00C levels. Caps derive symmetrically from cost, not from which selector performs better. This is a retrospective measured-cost allocation simulation, not proof of an online hard-deadline controller. Complete-prefix allocation respects the frozen order; no cherry-picking cheap/high-risk images or using unknown future cost to skip an expensive image. Report unused budget and the first incomplete block's cost; partial atomic blocks cannot yield usable aggregate scores.

For cold accounting, load cost is charged before any prefix; a cap below load produces no acquired images. Cached base-layer costs are shared and separately disclosed. The above excludes fresh question generation and is **not** full production-cost matching; report that missing cost explicitly, never as zero. A subsequent fresh-acquisition comparison needs measured group-level generation/repair/failure cost amortized by actual image sharing, not retroactive invented timing.

## Fixed signals and missingness

Base signal D=absolute difference of the two original calibrated holistic judges. Let q be their unchanged mean. For acquired atomic images, L_A=abs(q-calibrated atomic score). For acquired extra-judge images, L_J=abs(q-calibrated Qwen3.8 score). Compare L_A against L_J, and .25D+.75L_A against .25D+.75L_J; also report baseline D. No alpha selection, new training, entropy retuning or new target scores.

For unavailable/unacquired images use D as explicit fallback in each enhanced selector. This differs from the historical missing-stratum allocation and must be a separately named follow-up, not replacement of the primary table. Report acquisition coverage and error discovery in acquired/unacquired/unavailable strata, plus fallback-only controls. Fixed score scales and native calibration differences are limitations, not removed by cost matching.

Rank descending, tie by sample ID; human budgets5/10/20% with round-half-up, same overall/seen/held-out pools as the original. Evaluate Recall, Captured Error Mass, precision and original correction proxy with paired prompt-group bootstrap2000 seed6910. Primary exploratory contrast: overall10% human budget,1.00C hot resource cap, combined atomic minus combined extra-judge Recall. Publish all cost levels/boundaries/pools/budgets and component selectors; remaining contrasts are secondary, not multiple opportunities to redefine success. Do not infer equivalence from nonsignificance.

## Gates / remaining requirements

Before execution, implement and independently test full-pool membership/order/image hashes, timed complete atomic blocks, fallback/prefix/cold accounting, rerun drift, selection freeze and label-independent cost caps. Freeze sources and this protocol in a receipt before submitting jobs. After execution, independently recompute cost prefixes, probability aggregates, selected IDs and paired endpoints. Current resource_control_full_check proves none of these full-pool performance gates; this document records the design, not executed evidence. The fresh-question cost boundary and original prompt-isolation limitation remain explicit project requirements.
