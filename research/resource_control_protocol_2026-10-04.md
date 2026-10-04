# Incremental inference resource-control pilot

This is a post-reveal, development-only timing experiment, not a completed matched-cost audit performance test. Freeze the first 64 sorted replacement development sample IDs without reading scores/labels. Image hashes and the historical question artifact are fixed. All 64 prompts are distinct; six images have unavailable frozen atomic questions and remain in the cohort. Available atomic questions total244 calls.

Three measured additions to the pre-existing holistic acquisition layer:

1. Legacy atomic acquisition: Qwen3-VL8B with its pinned historical revision and exact original question template, max_new_tokens4.
2. An additional Qwen3.8-27B holistic call for every image, fixed recent-study template, max_new_tokens8 and thinking off.
3. An additional Gemma4-26B-A4B-it holistic call for every image, same holistic template/token cap, verified eager expert backend.

Each phase uses one model load and the native default image processing used by its pipeline. These processors are not resolution-identical; log actual input tokens and separate image/chat preprocessing. Count actual visual calls, first-token Yes/No probabilities, raw answers, output tokens, successful and failed end-to-end attempt time, inference+decode time, peak memory and load time. Missing atomic questions are explicit unavailable records, not six silently deleted images or six fabricated zero-time model failures. Load failures retain measured load time before abort.

First run the frozen first four images as a canary, without choosing based on success. Full64 execution is gated on canary integrity and fatal-error checks. Report all phases, not whichever appears cheaper. Treat loading/setup and hot per-call cost separately; do not project to a whole pool without stating the extrapolation.

The cached question-generation cost is not measured by this pilot and cannot be assumed zero in a production comparison. Historical semantic shortcomings remain; the separately running policy experiment is not retroactively substituted into these questions. This timing-only reference is not permission to claim certified atomic semantics or successful new-policy extraction.

Do not read human labels, fit calibrators, rank selectors or report Recall@B here. Native raw binary probabilities are not calibrated quality scores. Matching a fixed number of images is not matching GPU time. Later matched-budget comparisons must explicitly choose the resource boundary, include acquisition overhead/missingness, freeze selection rules and measure error discovery against the unchanged audited target. Current primary-study results remain unchanged.
