# Recent-model exploratory results

These are post-reveal exploratory extensions, not replacements for the original
frozen experiment. Qwen3.8 and Gemma4 each completed 2600 observations. Their
development-only calibrators and the acquisition protocol were fixed before
these test scores. The target remains the original evaluator's error, not the
new models' mean score. All nine pool/budget cells are retained in
`artifacts/recent_vlm_test_evaluation_2026-10-04.json`.

## Primary comparison

At the full-pool 10% budget (260 of 2600 images), new calibrated-pair disagreement
captures 97 of 803 error events: recall12.0797%, precision37.3077%, captured
error-mass fraction10.9836%. Original disagreement recall is10.9589%.
The paired prompt-group bootstrap difference is+1.1208 percentage points,
95% interval[-1.9281,+4.1983] points (2000 replicates, seed6910).
An improvement is not established; this is not evidence of equivalence.

Against the secondary original discrepancy-only control, recall is lower by
3.3624 points, interval[-6.9886,+0.2567]. Precision is lower by10.3846 points,
interval[-18.3522,-2.0154]. Do not use secondary comparisons to replace the
primary contrast or choose a favorable pool/budget after seeing results.
Original common-error capture is66/523 (12.6195%); no common-error superiority
interval was computed here.

Selection SHA256:
`95d4ba32a6d0d44a5037529a03822e3f0560989a211e6a25389d86bee46bd767`.
Nine selection lists were independently reproduced with SciPy expit and NumPy
interpolation before test labels were read for evaluation. Probability-mass
checks do not certify semantic accuracy; Qwen's low-mass observations were
retained, without changing the frozen acquisition rule.

## FLUX.2-klein-4B runtime canary

Job639269 completed. Fixed prompt asks for exactly three red apples to the left
of one blue ceramic cup on a white table, with no other objects. At seed6910,
1024 square, four steps and CFG1, generation took0.995 seconds after33.718
seconds loading; peak allocated GPU memory was18,625,993,728 bytes.
This timing is a single cached/runtime observation, not a comparative benchmark.

Direct inspection of `Temp/flux2-klein-canary-639269/image.png` shows two red
apples left of one blue cup: the required apple count is not met. This is an
assistant observation, not a blinded human label or an overall quality estimate.
New T2I images need a separate annotation protocol before entering error-rate
evaluation. Source and checkpoint revisions remain fixed in the canary receipt.

## Next gates

Full-extraction two-variant development canary job639596 and isolated Ming
dependency-resolution job639599 were submitted. Neither is established as a
successful completed model experiment at this reporting point. Independently
cross-check the new test endpoint/bootstrap outputs before manuscript adoption;
complete extraction semantic review and Ming import/generation gates next.

Independent endpoint/bootstrap reproduction completed at00:07:17: all nine
cells passed288 numeric comparisons, including the three endpoint contrasts'
observed differences and both95% bounds against two controls. The verifier uses
NumPy grouped sums and the fixed random resampling sequence, without importing
the project's endpoint or bootstrap implementations. Receipt:
`artifacts/recent_vlm_independent_verification_2026-10-04.json`.
This verifies arithmetic, not immunity from the post-reveal design limitations.

## Fresh fixed FLUX panel (13:32)

Job642326 completed the separately frozen twelve-prompt, two-seed panel.
All24 outputs passed full-grid membership, literal-prompt identity, image SHA256,
PNG signature and1024-square IHDR checks after rsync recovery. This checks file
integrity, not full PNG decoding or prompt compliance; panel images have not
been visually rated at this point.

Model loading took14.437 seconds. All24 recorded attempts totaled19.348 seconds,
mean0.806, median0.820, range0.617–1.328; peak allocated memory18,625,993,728 bytes.
Unlike the initial smoke canary's generation-only timing, panel attempt timing
includes PNG saving and hashing. It excludes queue time, downloads outside the
load call and container startup. Do not infer charged GPU-hours from these sums.
Receipt: `artifacts/flux2_fresh_panel_costs_2026-10-04.json`.

Ming custom imports passed in job642335; its first real generation job642350
is downloading the pinned checkpoint. Independent environment/import success
does not establish complete model loading or generation success.
