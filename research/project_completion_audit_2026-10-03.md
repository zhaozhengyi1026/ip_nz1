# Current full-scope delivery audit — 2026-10-03

This audit retains the scope of `plan.md` and the persistent project objective. It does not reinterpret tests passing, a negative result, or a finished follow-up as proof that every original requirement is met. The full requirement matrix is `plan_delivery_matrix_2026-10-02.md`, refreshed below and on2026-10-03. Historical audits are not overwritten.

## Authoritative current execution

SuperPOD queue is empty at this audit. Question632265 is Completed0:0 (1:20:33); visual637651 is Failed1:0 (37:05) **after** all three2600-result artifacts were saved; recovery637713 is Completed0:0 (1:43). The failure was missing optional repeat/batch records required by the bundle gate, not interrupted visual scoring. New measured checks preserved all original results/timings; the original invalid receipt remains evidence. No job is still being waited on, and no duplicate whole-dataset scoring was submitted.

## Delivered and verified work

| Plan area | Inspected evidence | What it establishes |
|---|---|---|
| Problem/definitions (§§1,3) | formal protocol, fixed q=(s1+s2)/2,δ0.25/τ0.10, evaluator scripts | Fixed-budget error discovery, not a new T2I metric or unbiased ranking estimator |
| Literature (§2) | dated direct-neighbor methods/related-work reports,22 cited references | Bounded methods comparison; not exhaustive novelty proof; submission-time refresh remains conditional on actual submission |
| Data/reference audit (§4.1) | actual32717-row/20-generator audit; overall-label joins; exact-image and prompt-similarity audits | Existing multi-rater overall references, known provenance/redistribution/exposure limitations, no fabricated gold labels |
| Development/test/holdout (§4.2) |400development/2600formal manifests,600Dreamina generator holdout; original freeze/reveal receipts | Counts, group-ID and generator separation verified; **not** complete near-prompt isolation |
| Budget/review (§4.3) |5/10/20% pooled analyses,400development labels separately,64review summary | Offline aggregate-label budget, single-reviewer exploratory cases; not real-world labour savings or representative error taxonomy |
| Frozen models/atomic signal (§5.1) | pinned Qwen/Gemma revisions, original templates, question membership/probability and bundle gates | Actual model inference and explicit missingness, not semantic perfection or clean zero-shot exposure |
| Required acquisition (§5.2) | five deterministic methods,100random seeds, development candidate decision and exploratory oracle | Strong component comparisons; entropy candidate did not pass its gate; low score is not renamed uncertainty. Learned predictors remain optional |
| Costs/ablations (§5.3,E3) | original cost tables; extra holistic resource/template controls, backend/maps/wrapper/wording supplements | Approximate measured resource controls and post-reveal robustness; not prereveal exact equal-compute superiority; full claim extraction robustness untested |
| E1/E2/E4 and statistics (§6) | formal full/heldout/threshold metrics, paired bootstrap,93complexity/rater slices,64cases | Error events/recall/precision/mass/common error/residual error and bounded generator evidence; pointwise intervals, no arbitrary-generator claim |
| Independent follow-up | sample/source/protocol/selection freezes,2600-image input gates, unchanged calibration,945ID verification,8505metrics/18paired intervals | Metadata-unused lexical-component follow-up; post-original-reveal, no new unseen-label benchmark, no original split repair |
| Draft/package (§§8,9) | manuscriptv3, README/runbook, named features/aggregate/cost/check artifacts, script/test sources | Current research draft and reproducible arithmetic package, with private data prerequisites explicitly retained |

The formal combined rule does not beat discrepancy alone. The independent follow-up's primary10% contrast is−0.1307pp recall [−2.5886,2.1714] and+0.1179pp mass fraction [−1.7997,2.0740]. This supports reporting a bounded negative result, not forcing more experiments until positive or interpreting crossing-zero intervals as equivalence.

## Verification evidence and its limits

Latest local251tests pass (20.491s); this is not a new public-checkout test claim. Historical clean GitHub d8f53af public checkout221pass/3private skips; full freeze/independent945ID gates pass on committed artifacts. A separately declared private-label arithmetic verifier matches8505rows/127575metric values and18comparisons/378bootstrap values. Four published PNGs rebuild byte-identically.58original primary numeric values,23follow-up result/cost snippets and22citation IDs are checked. Additional saved-aggregate prose checkers now cover18review/entropy,21structure/oracle/slices,7exclusion,12resource/wrapper,19wording and10compute/backend snippets, with explicit grid/decision gates. These counts use different units and must not be summed as a comprehensive numerical certificate. See `numerical_artifact_coverage_2026-10-03.md` for coverage and `followup_reproducibility_audit_2026-10-03.md` for historical reproducibility commands. These checks do not cover every numerical statement, all figures' visual semantics or independent GPU replay.

Later clean public checkout81cea68 passes255 tests/3 private-input skips (13.588s); local258 tests pass (20.227s). Full lexical grouping and sample reconstruction now pass after upstream manifest/inventory byte-preservation repairs. The separately published question-string recount reproduces8129 questions/4662 identical texts (57.35022758%), without semantic-equivalence certification. The older test counts above remain dated evidence; these newer checks are detailed in the reproducibility audit and coverage inventory.

## Requirements not proved complete

### Additional plan/protocol differences found in the22:18 review

`plan.md`§5.2 requests whole-pool uniform random sampling and describes
development-set percentile weights. The frozen implementation instead fixes
proportional atomic-failure selection across all methods/seeds and computes
average-tie percentiles within each evaluated pool's atomic-available stratum.
These implemented rules are explicitly described in manuscript§4.3 and are not
changed after reveal. The requirement matrix's earlier generic "random verified"
entry must not be interpreted as proof of unrestricted whole-pool uniform
sampling. Preserving the stronger original scope requires distinguishing these
rules, not silently treating them as equivalent.

A whole-pool uniform-random descriptive supplement can use existing features
and labels without new model inference. It would be post-reveal supplementary
evidence, not a replacement prereveal baseline. A development-reference-rank
intervention would likewise be exploratory and must not overwrite the original
combined rule or be tuned to its results. Neither can retroactively certify
original protocol compliance.

1. **Original exact/near prompt isolation (§4.2) is contradicted.** Ten similar cross-split pairs involve nine test groups; one is whitespace/case-equivalent. Original group-ID disjointness was insufficient. Retrospective exclusions and the fixed lexical follow-up improve evidence but do not rewrite original calibration exposure, restore prereveal isolation, or certify semantic separation. A new independently isolated study would be a materially different experimental scope; it must not be claimed already done.
2. **Exact matched-compute confirmatory benefit is not established.** Required resource controls were conducted, but are approximate/post-reveal. Historical atomic generated-token counts and full failed-generation timings cannot be reconstructed honestly from existing saved output. Additional jobs cannot recover past unrecorded measurements. No exact-cost or billing-superiority claim is made.
3. **Complete numerical/rendering audit is not yet proved.** A section-level coverage inventory exists; its initial35 specifically listed CSV/JSON artifacts were all present, and a subsequent public question-string recount receipt was added. Expanded automated checks remain limited to their named claims; remaining method/provenance/report numerical statements are not certified by their counts. Existence is not content verification or coverage of every unnamed artifact.
4. One fixed dHash≤4 candidate screen now covers3000 images/1040000cross-split pairs, finding2 related blackboard/landscape compositions (agent-only inspection). This is not confirmed duplicate adjudication or absence-of-perceptual-overlap certification. Full semantic claim extraction robustness remains unverified; structural schema checks must not be expanded into that claim. See `image_similarity_screen_2026-10-03.md`.
5. Submission-specific formatting, target venue choice and submission-time search are conditional future work, not actions authorized by an ordinary research/draft task. No paper was submitted or venue selected on the user's behalf.

## Next safe work

Complete the numerical/artifact coverage inventory and preserve checked versus unchecked boundaries. Synchronize the final research documentation to the remote workspace and inspect receipts. Do not start a new dataset/model/annotation study merely to remove these limitations; if a genuinely new confirmatory study is needed, report the missing authority/resources and obtain user direction. The persistent goal remains active; this audit does not mark full original-scope completion.
