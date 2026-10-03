# Follow-up reproducibility audit — 2026-10-03

## Later full-sample reconstruction audit at81cea68

Subsequent public checkout535ad6e:268 tests,265 passed/3 private-input skips
(13.642s); full sample reconstruction and nine reported unselected residual
values pass. Public image-screen receipt tests verify hashes, coverage and
candidate membership, not a replay of3000 private image decodes. The actual
local screen and agent visual inspection are separately documented in
`image_similarity_screen_2026-10-03.md`; local268 tests pass (20.637s).

Clean GitHub checkout258 tests:255 passed/3 private-input skips (13.588s); local258 passed (20.227s). No private labels/images were added to the public checkout. The full independent lexical grouping/sample reconstruction now passes, including362eligible components,363groups,4643images and2500seen+100heldout selections. This is stronger input/sampling evidence, not GPU replay.

The first full upstream reconstruction atf3c2382 failed even though its public tests passed. Five byte-hashed upstream CSVs and the candidate inventory JSON had undergone Git line-ending conversion. Attributes alone did not restage old unchanged index content; explicit renormalization under-text preservation restored the original frozen bytes in690a2e7/edf4900. Frozen hashes, source metadata, selected IDs and model results were not changed. Two new public regression tests check every upstream manifest and inventory/protocol/output-manifest hash. Earlier successful five selection-input checks did not cover these upstream sampling sources; that historical verification must not be misrepresented as having done so.

Latest partial prose and independent question-string checks are inventoried in `numerical_artifact_coverage_2026-10-03.md`.258tests do not certify every manuscript number or semantic claim.

Audited GitHub source revision d8f53af in clean checkout `Temp/followup-clean-clone-20261003`. All temporary/cache locations were on D:. This is not a project-completion certificate or a GPU reproduction.

## Failures detected and repaired

The first clean checkout of88f7226 rejected the follow-up manifest in a public test. Git had normalized CRLF to LF in exact-byte-hashed selection/aggregate/manifest/sample-freeze/calibration artifacts. This was an actual reproducibility failure, not a model or label issue. Exact-byte preservation attributes and original artifact bytes were committed in88f7226/94cc6f8. The preserved selection hash is `d6fe13149af223838a061a0e71a414133e32f1b31948cc9d9bd5c8280190dc0d`; original selections and outcomes did not change. The prereveal selection commit e1cdf40 remains in history.

## Verified current evidence

- Local224 tests passed with private inputs present;19.911 seconds.
- Clean public checkout224 tests:221 passed,3 private-input tests skipped. No images/labels were copied into the public test checkout.
- Clean checkout matches all five selection input hashes and frozen implementation hashes. Full `evaluate_followup_selections.verify` recomputes the entire freeze and independently reconstructs all945 selected-ID lists using committed features/application/manifest.
- Clean-source independent analysis verifier, given the private label file at its original ignored location, matches8505 metric rows/127575 numeric values and18 component-bootstrap comparisons/378 values. Private label SHA and selection SHA match recorded inputs. This separate private-input check is not represented as a public-only reproduction.
- Four published PNGs rebuilt in fresh `Temp/final-figure-audit-20261003` match original bytes. This is aggregate plotting consistency on the local software stack, not raw model-score reproduction.
- Original manuscript primary checker covers58 values in§§5.2–5.4; new follow-up checker covers23 result/contrast/cost snippets in§5.13. All pass. Citation checker covers22 references, all cited with no unknown citation IDs. These are explicitly partial numerical scopes, not all manuscript numbers.

## Preserved production boundary

Question632265 completed its original one-retry policy. Visual637651 produced all three2600-result artifacts but terminated at missing optional runtime checks; recovery637713 measured those checks in new derivative files. Original scores/timings and failure evidence were retained, and the unchanged bundle validator subsequently passed. Raw/derived model artifacts remain private; public metadata, label-free features, aggregates and receipts do not independently reproduce inference.

The source-frozen lexical follow-up is post-original-reveal and metadata-unused. It does not repair original near-prompt overlap, prove semantic isolation, establish exact matched cost, or convert a100-image generator pool into broad transfer evidence. Failed-generation timing and historical atomic generated-token counts remain unavailable rather than fabricated.

Current main outputs: `followup_results_2026-10-03.md`, manuscript§4.5/§5.13, `fixed_pipeline_followup_*` public artifacts, and `followup_execution_runbook.md`. Raw labels remain ignored. Original proposal PDF deletion belongs to the user and was neither restored nor staged.
