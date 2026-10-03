# Fixed exploratory new-VLM test stage

Recorded2026-10-03 after development analysis and before new-model2600 test
scores are produced. Original test labels/results are already known: this is
post-reveal exploratory evidence, not retrospective preregistration repair.

Use the complete original2600 test manifest,2000 seen and600 held-out generator
images. No test subset selection by old/new error. Models and description-match
prompt unchanged from the400 development runs. Qwen3.8 revision
`1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0`, Gemma4 revision
`4d7ae4984b7db7de8f8457170b3f1a419ee76d52`. Freeze development-only
Qwen logistic and Gemma isotonic model parameters; no test refit.

Primary question for this stage: does calibrated new-pair disagreement identify
errors of the **original** audited score better than original disagreement?
Rank descending absolute calibrated Qwen–Gemma difference, sample-ID ascending
tie break, budgets5/10/20% rounded floor(N*f+.5), all/seen/held-out separately.
Keep original audited score, delta>.25 and original common-error definition.
Compare original disagreement, original discrepancy and whole-pool uniform
random as fixed controls. Do not tune alpha, thresholds or prompt on test.
The10% all-pool recall difference versus original disagreement is the primary
contrast for this exploratory stage; other endpoints/budgets are secondary.

Freeze selections before joining test labels in this stage. Labels historically
known means this is operational separation, not restored blinding. Bootstrap
original prompt groups,2000 replicates, seed6910, preserve paired comparisons.
Report error mass, precision, residual mean error, common-error recall, coverage
and failure counts. New-pair mean is not the original audited target and is not
used for these endpoint definitions.

Require complete files and probability arithmetic validation; report non-binary
answers rather than silently dropping them. If scoring fails, preserve partial
output and declare a separately recorded recovery. Compute on oneGPU through
Slurm with a bounded allocation; each model output directory is separate.
Gemma eager backend/debug timing and Qwen reference-kernel timing are not fair
production cost comparisons. T2I generation is a separate upcoming experiment.
