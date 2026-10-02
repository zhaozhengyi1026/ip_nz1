# Fixed-pipeline metadata-unused follow-up v1

2026-10-02. Separate post-original-reveal follow-up, fixed before new model
outputs or subset effects. Not original preregistration, a replacement formal
test, or a repair of the original near-duplicate gap. Full raw-label source
was previously audited; manifest non-use does not mean never-seen labels.

## Label-free population and grouping

Use the source-hashed full EvalMuse manifest and the already recorded union of
original3000/replacement400/pilot400/smoke10 manifests. No human/score fields.
Fit char_wb TF-IDF3–5 on all2991unique prompt texts. Form undirected edges for
cosine≥0.8 or symbol-preserving whitespace/case equivalence, and use connected
components. Exclude every component intersecting the known-used union. This
conservative lexical rule follows the observed framing/template neighbors;
it is not semantic-isolation certification or a performance-tuned threshold.
Keep component IDs for bootstrap. No new development set or refit.

Retain every available Dreamina image in eligible components. For each such
prompt, reserve one seen-generator image if available, ordered by SHA256 of
sample_id. Fill a2500-image seen pool using deterministic round-robin over
eligible components (component order and within-component image order by SHA256).
Do not resample based on model failure, human score or observed performance.
If fewer than2000total images or fewer than100eligible components remain,
stop before GPU and report infeasibility rather than lowering the grouping rule.
Report the full eligible population and the sampled generator/prompt counts.

## Fixed pipeline and evaluation

Reuse the original pinned Qwen/Gemma revisions, original single-image holistic
templates and original schema9 prompt-only claim/question pipeline. Reuse the
original frozen development calibration receipt/mappings; no new label fit,
alpha or threshold search. A runtime source-hash freeze and validation must
precede any GPU submission. This sample freeze alone is not runtime readiness.

Audited target remains mean calibrated original-template holistic scores.
Required methods:random100seeds6910–7009, disagreement, complexity, atomic-only,
discrepancy and combined(alpha0.25), unchanged proportional atomic-failure
stratum and missingness rules. Freeze all pool/budget selections before this
follow-up evaluator reads its reference labels. No label-based case repair.

All/seen/Dreamina pools;ceil5/10/20%budgets; error>.25 and agreement≤.10.
Report recall,precision,captured error mass,common-error recall,remaining mean
error,events and lexical-component counts. Primary paired contrasts at10%all:
combined−discrepancy for recall/mass; discrepancy−disagreement is a secondary
fixed contrast.2000 paired component bootstrap replicates,seed6910; random-seed
dispersion separate. Fixed threshold sensitivity retains original .125/.2/.25
errors and .05/.1/.2 agreement, not effect-driven alternatives.

## Resource and interpretation boundaries

Measure actual generation/visual calls,time,input/output tokens when available,
peak memory and failures. No new third-judge/template/backend sweep. Existing
closer-resource supplements remain the cost evidence; this follow-up does not
establish exact matched-compute superiority. Cached full-pool costs are upfront,
not charged only to selected images. Refresh SuperPOD availability/quota and
use batch jobs before any execution; no submission is authorized by this file
alone beyond the user's ongoing project authority and applicable limits.

The small Dreamina population is descriptive and may have few error events.
No arbitrary-generator generalization or equivalence claim from crossing-zero
intervals. Keep original negative result, limitations and all follow-up outcomes,
including failed feasibility/inference. Stop after the single frozen follow-up
rather than searching fresh subsets for a positive result.
