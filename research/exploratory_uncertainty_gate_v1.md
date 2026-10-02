# Response-entropy development gate v1

2026-10-02, post-reveal exploratory. No renewed formal baseline claim.
Use only the original development400 automatic features and development labels.
Signal is the mean normalized binary entropy of original raw Yes/No response
probabilities: H(p)=-[p log p+(1-p)log(1-p)]/log2, with H(0)=H(1)=0.
It measures uncertainty in the answer distribution, not calibrated probability
of an evaluator error or uncertainty in the human reference.

Rank descending, sample-ID ascending tie break. Fixed primary budget10% (40).
Report5/10/20% descriptively, but never choose a winning budget to pass the gate.
Gate passes only if primary error recall exceeds the uniform-random expected
recall0.10 and its paired prompt-cluster95% interval relative to that expectation
has lower endpoint>0. Bootstrap2000 replicates, seed6910; preserve selected IDs.
No signal formula, threshold or template is tuned to development outcomes.
If it fails, report weak evidence and do not promote it to a validated baseline.
If it passes, freeze the same rule for exploratory test evaluation before reading
test metrics. Do not promote any new result to prereveal formal evidence.
