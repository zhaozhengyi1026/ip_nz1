# E1 complexity and human-disagreement slices v1

2026-10-02, post-reveal exploratory. Formal target, error definition and original
sample identities remain unchanged. This adds planned descriptive slices, not a
new selection method or a preregistered confirmatory test.

## Available evidence

Local `data/raw/evalmuse/train_list.json` retains individual `total_score` arrays;
the hidden-label CSV retains only their mean and rater count. Human disagreement
must use the actual individual scores, not rater count as a proxy. Join raw rows
by exact normalized image path and verify the prompt, mean and rater count
against the frozen manifest/labels before including any slice.

Use individual scores normalized as (score-1)/4, finite in[0,1]. Compute population
standard deviation and score range for each image. Rater count is reported
separately; it does not measure agreement or inter-rater reliability.

## Fixed descriptive slices

- Original atomic-question-count bins: 0,1–3,4–6,7+; unavailable generation may
  correlate with complexity, so zero questions must not be called easy prompts.
- Normalized human-score standard deviation: exactly0, (0,0.125], (0.125,0.25],
  >0.25. These are fixed numeric thresholds, not chosen by observed error yield.
- Human rater count as separate categorical slices.
- Original generator identities, plus all/seen/heldout pools.

For every nonempty slice report sample count, prompt-cluster count, mean absolute
target/reference error, number/rate of errors >0.25, agreement-region count at
original judge difference<=0.10 and common-error counts/rates. Common error keeps
both individual original judge errors>0.25 and the same sign. Zero denominators
are null, not zero. Small slices are explicitly descriptive; no per-slice
superiority claim or multiple-comparison search. Preserve all bins in protocol
even if empty, with zero sample count and null rates.

Per-image joins and individual scores remain private in Temp. Only aggregate
tables and source-hash provenance are committed. Human-disagreement slices
describe reference variability and cannot prove which evaluator/rater is right.
No claim-category population estimate is made from the stratified64-case review.
