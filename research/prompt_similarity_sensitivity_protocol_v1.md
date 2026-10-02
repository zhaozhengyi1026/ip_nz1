# Cross-split prompt-similarity sensitivity v1

2026-10-02. Post-reveal exploratory diagnostic, frozen before computing this
subset's effects. This cannot repair the original near-duplicate isolation gap.
Original split, calibration, feature files, methods and formal results remain
immutable. No new GPU inference, development refit or parameter selection.

Two exclusions, fixed from the label-free text audit:

1. Remove every test image belonging to a whitespace/case-equivalent prompt pair
   (symbols retained).
2. Remove every test image belonging to any recorded char_wb TF-IDF3–5 cosine
   similarity≥0.9 candidate pair, including the equivalent pair.

Do not alter exclusions using human labels, scores, model outcomes or effect size.
This diagnostic threshold is a declared post-reveal choice, not preregistration.
It does not certify that remaining prompts are semantically unrelated.

Reuse original calibrated automatic features. On each retained all/seen/heldout
pool, reselect5/10/20% (ceil) using original proportional atomic-failure stratum,
seed6910, fixed combined alpha0.25, and unchanged tie rules. Include disagreement,
complexity, atomic-only, discrepancy and combined; random seeds6910–7009.
Persist all selection IDs and source hashes before opening labels for this
analysis. Removed images are not replaced with hand-picked cases.

Evaluate error>.25, agreement≤.10, recall, precision, captured error mass, common
error recall and remaining mean error. Report denominator/sample/prompt changes.
Use2000 paired prompt-cluster bootstrap seed6910 for combined–discrepancy,
discrepancy–disagreement and discrepancy–atomic-only; treat intervals as unadjusted
exploratory. Report both exclusion rules and every pool/budget, not a winning
subset. Random seed dispersion is separate from data-sampling uncertainty.

Clarify that test exclusion alone does not erase possible calibration influence
or establish a new heldout test. A truly repaired prereveal split would require
a prospectively isolated study, not relabeling this retrospective sensitivity.
