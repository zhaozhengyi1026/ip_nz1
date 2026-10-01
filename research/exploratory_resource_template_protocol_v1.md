# Resource and atomic-template supplement v1

Frozen before new inference, 2026-10-02. Post-reveal exploratory only; prior formal test results and prior supplementary outputs are immutable. No renewed blindness is claimed.

## Inputs and new routes

Use the unchanged development 400 and test 2600 manifests, model revisions, frozen atomic claim questions and image pools of job 627809. Run the new holistic `verification` template with both Qwen and Gemma, and the atomic `verification` wrapper with Qwen. Exact text lives in `scripts/exploratory_prompt_templates.py` and must be hashed in runtime provenance. Preserve all question semantics and expected answers: this tests answering-wrapper wording, not question-generation robustness. Do not describe it as the latter.

First run the same deterministic 10-image development/test canary manifests as before. Inspect output format, probability mass, failures and coverage without label metrics. Canary gates: holistic binary first words and mass >=0.5, zero runtime failures; atomic outputs retain the fixed full-question-set availability rule. Document template amendments if quality fails, never tune with test error labels. Production is not authorized by a successful process exit alone.

## Resource control

Each new holistic channel gets a fixed development-only isotonic mapping. Compare original two-score disagreement, four-score range (original plus previous alternative pair), and six-score range (original plus previous alternative pair plus new verification pair). Audited target stays the original two-score mean. Primary extra-visual-call levels are 0, 2, 4. No artificial information withholding from any learned selector is introduced.

For comparison with original Qwen atomic, pair eligibility with the fixed availability rule: at the 2/4-extra-call levels, if fewer than 2/4 valid atomic questions exist or Qwen is unavailable, both corresponding routes fall back to original disagreement. Atomic calibration remains the original formal calibration. Report unrestricted full-pool original discrepancy separately. Also show full-feature range curves without fallback as a separate unequal-information comparison.

Measure actual inference seconds, calls, input/generated tokens, loading, peak memory, question-generation overhead when available, and failures. The four-extra-call holistic route is a closer-resource comparator chosen from prior measured inference costs, not asserted to be matched in time. Report development and test measurements separately and cost–effect points for each fixed route. No label-driven template, channel-count, or curve winner selection. If timing is not close, disclose ratio rather than claiming matched compute. All-pool scoring cost is charged upfront, not only on images later selected for human review.

## Wrapper robustness

New Qwen atomic map uses only development available images, same isotonic procedure. Compare original/new wrapper on identical question sets under union-unavailable fallback; report identity calibration and common-available-subset sensitivity. Keep this separate from backend replacement. A wording-only wrapper comparison does not prove robustness to changing the claim-question-generation prompt.

## Analysis and gates

Freeze label-free derived scores and selected IDs before the new evaluation phase. Use all/seen/heldout pools, 5/10/20% human budgets, error threshold >0.25, agreement threshold <=0.10, 2000 paired prompt-cluster replicates seed 6910. Preserve exact sample-ID tie breaks and report unadjusted exploratory intervals. Independently validate calibration provenance and reconstruct selections. Required outputs: runtime hashes, quality/availability summaries, development calibration receipts, fixed selection freezes, aggregate metrics/bootstrap, actual cost–effect curves, manuscript supplement, task-log update. Do not mark broader plan complete based on these routes alone.
