# Full-pool acquisition implementation and accounting scope

Frozen producer7906ee2c... and cohortf19321bb... implement the prior protocol on both phases in one H800 allocation. Before weighting inference, all selected image hashes are checked. Atomic uses the exact historical instruction without introducing a new thinking flag; the extra Qwen3.8 judge uses the established holistic instruction with thinking disabled. Both use original pinned revisions, BF16, greedy4/8-token limits, native processors and the deduplicated historical Yes/No candidate variants. No model/calibrator/target changes are made to primary artifacts.

Each actual call has measured image/chat preprocessing, inference/probability/decode and complete attempt time. Per-image acquisition_seconds is the sum of those attempt times; all questions are required for a usable atomic block. Runtime failures retain attempt/error records and block failure status. Frozen failures and zero-verifiable-question cases are distinct explicit unavailable blocks, with no fabricated visual inference time. A fatal GPU error records the partial block and aborts the run.

All full first-token vectors are retained as compressed NPZ, allowing independent NumPy float64 probability recomputation rather than trusting stored scalar scores. Copying/saving those diagnostics and writing call JSON occur outside the timed acquisition attempts and have a separate measured diagnostic_seconds field. The primary hot/cold caps therefore compare **accounted cached acquisition components**, not complete billed GPU allocation or fresh production cost. Diagnostic overhead, Slurm startup/imports/teardown, loading and full occupied wall time must also be disclosed. Excluding diagnostic IO is not evidence it was free; it is a reproducibility expense and can differ by number of calls.

The input freeze has10462 planned atomic calls and2600 extra-judge calls;209 images cannot have atomic scores. It retains all2600 images for downstream fallback. Calibrators will be applied only after output integrity/drift checks. Full logits can consume several GB on scratch and locally in D:Temp; no model/data cache belongs on C. Neither inference nor selection reads human labels.

## Preflight evidence

Job642941 completed0:0 in2:04, fixed first-four hash-order images. Atomic16 actual calls/one unavailable image and extra-judge4 calls all succeeded; full-logit, identity-grid, block cost and probability checks passed, with no mass<.9 or nonbinary first word. Loads17.489/41.035 seconds; hot acquisition2.238/1.272; diagnostic IO1.248/.540. These are single-canary measurements, not a speed/quality ranking.

Four source/cohort/protocol/batch SHA locks verified on SuperPOD before unique full submission642959 (one GPU,2-hour maximum). The cap is a limit, not observed billing. The source will remain unchanged during execution. Full results have not been recovered or validated at this writing.

## Prefix simulator

`matched_resource_prefix.py` only admits complete blocks, applies a common symmetric cap derived from the two full measured costs, stops before the first unaffordable block, and never skips it to acquire cheaper later images. Failed blocks charge cost but yield no acquired score; unavailable blocks remain visited/fallback records. Cold loading is charged if affordable; if it is unaffordable, that simulated acquisition is not launched and gets no score. The actual run still measures both whole phases, so the subsequent allocation comparison is retrospective, not a tested live hard-budget controller.

Ten tests cover no-skipping, failure charging, zero-cost missing blocks, cold loading, symmetric caps, duplicate/partial rejection and diagnostic exclusion. Four producer-plan and eight independent validator tests cover expected No, missing questions, full-logit mismatches, call/grid/cost tampering and retained failures/nonbinary outputs. Full suite412 passes in30.845 seconds with D:Temp. Scientific completion still needs full-run checks, rerun drift, fixed calibrated signal/selection freeze, original-target paired endpoints, all secondary cells and the unmeasured fresh question-generation cost boundary.
