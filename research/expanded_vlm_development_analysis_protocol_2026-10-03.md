# New VLM development analysis protocol

Scope: all400 replacement development images, fixed revisions of Qwen3.8-27B
and Gemma4-26B-A4B-it. Scores use the new canary's explicit description-matching
Yes/No prompt. It is not silently interchangeable with the historical prompt.
This protocol is recorded before reading the new400-image score outputs against
development labels. Labels have been used historically; this is exploratory,
not first blinded confirmation.

Require400 unique score observations per model with exact manifest membership,
finite binary probabilities and normalized arithmetic. Record every non-binary
answer and low binary mass; do not retain only easy successes. If a gate fails,
report failure coverage and diagnose before deciding a new prospective run.

Report raw MAE/RMSE, rank association and model agreement on all matched images.
Calibration candidates: identity, logistic and isotonic using fixed five-fold
sample-ID assignment seed6910, following the original development split logic.
Choose calibration by out-of-fold RMSE, not in-sample fit or test results; report
MAE alongside it. Save fitted calibrator parameters and source/output hashes.
If sample-dependent missingness emerges, publish denominators and coverage.

Retain the original audited target for selector comparisons. New-model mean
scores define a different target and must not replace it without a separately
declared analysis. Testing new-pair disagreement against existing target errors
is valid only as a post-reveal acquisition analysis with fixed selectors and
calibration prior to reading their held-out scores.

Runtime comparison is not yet fair: Gemma uses eager MoE and synchronous CUDA
debugging, Qwen uses reference linear-attention kernels. Separate correctness
receipts from production timings; run an explicitly declared comparable timing
configuration before making GPU cost/performance superiority claims.
