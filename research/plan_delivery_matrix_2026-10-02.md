# Current plan-to-deliverable matrix

Inspected against plan.md§§1–9 on2026-10-02. This is not a completion certificate.
Historical logs remain historical; current results take precedence over old
“running/pending” observations. No requirement is removed to make this pass.

Follow-up status refreshed2026-10-03: separate sample/source/protocol freezes and
question generation, full image validation/scoring, original calibration and945
pre-label-export selections are verified. Independent verification covers8505
metric rows and18 component-bootstrap comparisons. Manuscript§4.5/§5.13 reports
the design/results separately, not as a repair of the original split.

| Plan requirement | Current evidence inspected | Status / boundary |
|---|---|---|
| §1 fixed-budget evaluator-error discovery | Formal protocol/results and fixed target q=(s1+s2)/2 | Implemented; not a new general T2I metric |
| §2 main/appendix/code neighbor comparison | phase1_direct_neighbors.md, literature updates, direct_neighbor_methods_2026-10-02.md; bounded SQL source inspection | Methods-level comparison; not exhaustive novelty proof or code reproduction |
| §2.6 narrow claims and submission-time search | manuscript§2, October2 literature notes | Current dated search; repeat at actual submission |
| §3 error, disagreement, common-error definitions | formal_test_analysis_protocol_v1.md; evaluate_audit_selection.py; formal results | Verified fixed thresholds .25/.10; sensitivity separate |
| §3 development-only mappings, frozen target | development calibration protocol/receipt; test application receipt; reworded map verifiers | Formal mappings fixed before reveal; supplements post-reveal |
| §4.1 actual data and independent overall references | evalmuse_audit.json:32717rows/20generators; raw overall-score joins and93 slices | Existing multi-rater overall labels, not labels created by this project |
| §4.1 licensing and model training overlap | task log data-card/repository/model-card inspection; manuscript limitations | Image redistribution not established; model exposure unknown, no clean zero-shot claim |
| §4.1 missingness and duplicate images | Generation/atomic failures retained; exact duplicate audit and cross_split_image_dhash_screen_2026-10-03.json, actual400+2600images | Zero byte/RGB duplicates; fixed dHash≤4 screening found2 related-composition candidates in1040000pairs. Agent inspection is not confirmed duplicate adjudication or broad visual independence |
| §4.2 development300–500, formal2000–4000 | Replacement400; test2600,2000unique test groups | Counts verified |
| §4.2 exact/near prompt isolation | cross_split_prompt_similarity_audit.json:10pairs/9testgroups/1equivalent pair | **Not achieved**; group-ID disjointness does not satisfy full requirement |
| Separate fixed-pipeline follow-up, not original gap repair | protocol/sample/selection freezes; followup_results_2026-10-03.md;8505 metrics/18 bootstrap comparisons independently verified | Completed numerical follow-up;258 missing atomic scores retained, original calibration unchanged; no combined superiority established; lexical grouping is not semantic certification |
| §4.2 prospective label separation | Freeze before reveal, commit578e830; reveal receipt | Verified for original selection; later analyses explicitly exploratory |
| §4.2 complete generator holdout | Dreamina absent from400development;600heldout test rows | Fixed generator holdout verified; near-prompt issue still limits combined claim |
| §4.3 budget and review accounting | 5/10/20% pools;400development labels separately;64review annotations | Offline aggregate-label access, not real annotation hours; one reviewer |
| §5.1 two families and fixed revisions | Qwen/Gemma holistic artifacts and runtime protocols; terminal jobs625023/625024 | Verified inference; no new VLM training |
| §5.1 cached prompt-only atom/questions | Frozen claims/questions, membership and probability verifiers | Explicit missing/unknown handling; no label-based question selection |
| §5.2 required acquisition methods | Formal five deterministic methods plus100random seeds | Verified original frozen comparisons |
| §5.2 whole-pool uniform Random and development-reference percentiles | plan literal rules versus select_for_audit.py and failure-stratum verifier | Implementation differs: random varies only available rows with fixed proportional missingness IDs; combined ranks within evaluated available stratum. Disclosed, not silently equivalent to the plan wording; unrestricted random supplement remains to be done |
| §5.2 reliable uncertainty when obtainable | Development-only entropy gate artifact; primary CI[-2.60,10.41]pp | Fixed candidate gate failed; no low-score-as-confidence substitution; not proof all candidates fail |
| §5.2 learned predictor | Explicitly optional; none introduced | Optional omitted; same-capacity learned ablation not asserted |
| §5.2 oracle | Exploratory oracle ceiling JSON and implementation | Post-reveal nondeployable bound, not original prereveal baseline |
| §5.3 closer-compute extra holistic | resource/template report:4calls980.44s vs atomic877.85s;90cost-effect points | Approximate measured resource comparison, **not exact matched-cost superiority** |
| §5.3 time/calls/tokens/memory/failures | Cost artifacts/source receipts and development/test runtime inventory | Historical atomic generated-token counts missing; cannot recover from decoded text; not billing total |
| E1 agreement and requested slices | Formal error structure;93 exploratory complexity/rater-spread slices;64case review | Category evidence only deliberately stratified review, not population taxonomy |
| E2 primary/full/heldout budgets and metrics | Formal aggregate metrics/bootstrap/sensitivity tables | Fixed error counts,recall,precision,mass,common-error,remaining error included |
| E3 backend/template/calibration | Gemma backend, identity/isotonic, answer wrapper, completed question wording | Post-reveal supplements; frozen extraction robustness untested |
| E4 generator transfer |600heldout formal rows and corresponding supplement pools | No arbitrary-generator guarantee; external dataset optional |
| §6.1 paired prompt bootstrap and threshold sensitivity |2000replicates seed6910; formal threshold grid; independent new162intervals | Unadjusted exploratory intervals labelled; crossing zero not equivalence |
| §7 continue/stop gate and negative outcomes | Development decision, formal combined negative result, strong-component comparisons | No forced positive result; narrowing claims does not repair split |
| §8 manuscript/reproducible package | manuscriptv3, README/runbook; followup_reproducibility_audit_2026-10-03.md; clean checkoutd8f53af |221public pass/3private skips;224local pass; separate private8505-row/18-interval arithmetic check; not GPU reproduction |
| §9 manifests/configs/features/cost/cases | Named artifact families above and formal/report figures | Delivered with explicit data/private-input prerequisites |

## Remaining work, not silently waived

1. Original exact/near prompt isolation is contradicted by observed overlap.
   Retrospective exclusions are complete but cannot restore prospective isolation;
   a separate prospectively isolated study is needed for that stronger claim.
2. Historical atomic generated-token counts and full failed-generation timing
   cannot be fabricated. Cost evidence supports approximate controls, not exact
   resource equivalence or dollar/billing superiority.
3. Exact-image audit and one fixed dHash candidate screen are complete and integrated;
   two related compositions are disclosed. Neither certifies absence of perceptual
   overlap, crop/rotation matches or semantic prompt isolation.
4. Four published PNGs rebuild byte-identically;58original and23followup numerical
   snippets pass checks. These do not cover all manuscript/report numbers or all
   visual semantics. Complete a coverage inventory, keeping public tests distinct
   from the separately verified private-input arithmetic.
5. Venue conversion requires a target only if submission formatting is requested;
   no venue is invented. Current repository draft is not submission-ready.

The observed result answers a bounded empirical question: discrepancy finds
errors missed by disagreement, while the frozen combined rule does not beat its
strongest component. It does not establish universal or exact-cost superiority,
and the original near-duplicate isolation requirement remains unmet.
