# Recent VLM development results

Both fixed revisions scored all400 replacement development images. This is
post-reveal exploration, not held-out model superiority evidence. The identical
new description-match Yes/No prompt differs from the historical holistic prompt.
Original audited target and original results remain unchanged.

| Model | Raw MAE | Raw RMSE | Chosen calibrator | Five-fold OOF MAE | Five-fold OOF RMSE |
| --- | ---: | ---: | --- | ---: | ---: |
| Qwen3.8-27B | .297318 | .359203 | logistic | .178514 | .215518 |
| Gemma4-26B-A4B-it | .369904 | .430563 | isotonic | .172618 | .210319 |

Identity/logistic/isotonic candidates used fixed sample-ID hash five-fold
assignment seed6910; fit selection used OOF RMSE, MAE and name tie breaks.
Independent SciPy constrained optimization and sklearn isotonic recomputed all
six candidate error metrics per model within1e-5 absolute tolerance. Final
development-fitted parameters and exact revisions are saved in
[stage freeze](artifacts/expanded_vlm_stage_freeze_2026-10-03.json).
These OOF estimates are also used for calibrator selection; they are not an
independent estimate of a chosen model's future performance.

Both400 outputs passed completeness, probability arithmetic and strict binary
answer checks. Qwen minimum observed Yes/No mass was.679400, so the four-image
canary's near-unit mass did not justify assuming all-pool near-unit quality.
No unsupported inference about semantic accuracy follows from arithmetic checks.

Pair diagnostics: raw-score Spearman correlation.839508; raw-score correlation
with human development scores.521345 Qwen and.531630 Gemma; binary answer
agreement83%; raw mean absolute pair difference.210488. Pair diagnostic script
still awaits its own independent rank-correlation check; calibration has separate
independent evidence. Do not interpret agreement as human correctness.

Operational receipts: Qwen full development job639201 completed3:27; Gemma
job639202 completed8:25. These are allocation elapsed times including startup
and loading, not direct fair latency comparison. Gemma used eager MoE plus
synchronous CUDA debugging; Qwen used reference linear-attention kernels because
optional optimized packages were absent. Gemma grouped-GEMM path failed earlier
with an alignment assertion; preserving those failures is part of provenance.

Next: complete original2600 test-pool new-model scoring, apply the frozen
calibrators, save new disagreement selections without reading labels in that
step, then compare to original disagreement/discrepancy against the original
audited target. Existing test labels are historically known: freezes do not
restore blinding or fix the original near-text exposure issue.
